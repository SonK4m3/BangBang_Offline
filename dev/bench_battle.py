"""Isolated BattleService benchmark. No listener, HTTP inspector, or live DB."""
import argparse
from collections import defaultdict, deque
from contextlib import closing, contextmanager
import ctypes
import json
import math
import os
from pathlib import Path
import platform
import queue
import random
import sqlite3
import struct
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'server'))


def percentiles(values):
    ordered = sorted(values)
    return {f'p{p}': round(ordered[math.ceil(len(ordered) * p / 100) - 1], 4)
            for p in (50, 95, 99)} if ordered else None


def resources():
    data = {'wall': time.monotonic(), 'processCpu': time.process_time()}
    if sys.platform == 'linux':
        for key, path in [('processIo', '/proc/self/io'), ('cpuStat', '/sys/fs/cgroup/cpu.stat'),
                          ('cpuLimit', '/sys/fs/cgroup/cpu.max'), ('ioStat', '/sys/fs/cgroup/io.stat'),
                          ('memoryLimit', '/sys/fs/cgroup/memory.max')]:
            try:
                data[key] = Path(path).read_text().strip()
            except OSError:
                data[key] = None
        status = Path('/proc/self/status').read_text().splitlines()
        data['rssBytes'] = int(next(s for s in status if s.startswith('VmRSS:')).split()[1]) * 1024
    elif sys.platform == 'win32':
        class Memory(ctypes.Structure):
            _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
                (name, ctypes.c_size_t) for name in
                ('peak', 'rss', 'quotaPeakPaged', 'quotaPaged', 'quotaPeakNonPaged',
                 'quotaNonPaged', 'pagefile', 'peakPagefile')]

        memory = Memory()
        memory.size = ctypes.sizeof(memory)
        io = (ctypes.c_ulonglong * 6)()
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        process = ctypes.c_void_p(kernel.GetCurrentProcess())
        if ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(memory), memory.size):
            data['rssBytes'] = memory.rss
        if kernel.GetProcessIoCounters(process, ctypes.byref(io)):
            data['processIo'] = dict(zip(('readOps', 'writeOps', 'otherOps', 'readBytes',
                                         'writeBytes', 'otherBytes'), io))
    return data


def benchmark(options, database):
    os.environ['BB_DATABASE'] = str(database)
    import auth_store
    import battle_persistence
    import bot_setup
    import battle_runtime
    import characters
    import cpp_backend
    import multiplayer_battle as battle
    import storage
    from battle_runtime import BattleArena, TankActions

    random.seed(314159)
    cpp_backend.initialize()
    with closing(sqlite3.connect((ROOT / 'data/bangbang.sqlite3').as_uri() + '?mode=ro', uri=True)) as seed:
        with closing(sqlite3.connect(database)) as copy:
            seed.backup(copy)
            copy.execute('PRAGMA journal_mode=WAL')
    characters.initialize()
    accounts = {}
    for index in range(1, options.players + 1):
        username = 'perf_' + uuid.uuid4().hex[:14]
        assert auth_store.Store().login(username, uuid.uuid4().hex, allow_create=True)['success']
        ident = characters.for_username(username)
        with storage.for_profile(ident):
            state, _ = storage.load_world()
        state.update(tank_id=10000019, tank_level=5, tank_ext=0, tank_strength=0,
                     multiplayer_object_id=index, room={'camp': 1 + (index + 1) % 2})
        accounts[ident] = state
    profiles = list(accounts)
    actors = {profile: index for index, profile in enumerate(profiles, 1)}
    bots = bot_setup.make_roster(dict(bot_setup.default_setup(), allies=[], enemies=[5]),
                                 random.Random(314159)) if options.players == 1 else []
    samples = defaultdict(list)
    detailed = options.probes == 'full'
    start = stop = math.inf
    clock = time.monotonic
    service = battle.BattleService()
    cycle = None
    output = defaultdict(lambda: [0, 0, 0])
    digest = []
    host = profiles[0]
    submitted = defaultdict(deque)
    cast_responses = {}
    original_handle = BattleArena.handle_for

    def handle(arena, actor, mid, payload):
        before = clock()
        packets = original_handle(arena, actor, mid, payload)
        if detailed:
            mark('skillDispatchMs', clock() - before)
        if mid == 503:
            slot = payload[8]
            waiting = submitted.get((actor, slot))
            if waiting:
                request = waiting.popleft()
                for packet_mid, body in packets:
                    if packet_mid == 1572 and len(body) >= 26 and body[4] == slot \
                            and struct.unpack_from('<I', body, 22)[0] == actor:
                        cast_responses[body, actor] = request
                        break
        return packets

    BattleArena.handle_for = handle

    def mark(name, seconds):
        if cycle is not None:
            samples[name].append(seconds * 1000)

    def wrapped(owner, name, label):
        original = getattr(owner, name)

        def measure(*args, **kwargs):
            before = clock()
            try:
                return original(*args, **kwargs)
            finally:
                mark(label, clock() - before)

        setattr(owner, name, measure)

    original_tick = service._tick

    def tick(match, now):
        nonlocal cycle
        cycle = (now, time.thread_time()) if start <= now < stop else None
        before = clock()
        result = original_tick(match, now)
        mark('roomTickMs', clock() - before)
        return result

    original_publish = service._publish_committed

    def publish(match):
        before = clock()
        original_publish(match)
        if cycle is not None:
            mark('commitThenFanoutMs', clock() - cycle[0])
            mark('publishMs', clock() - before)
            samples['workerCpuMs'].append((time.thread_time() - cycle[1]) * 1000)
            samples['tickStartMs'].append((cycle[0] - start) * 1000)
            samples['pendingEvents'].append(len(match.arena.pending))
            samples['activeFlights'].append(sum(len(e[3]) > 1 and e[3][0] == 'flight'
                                                for e in match.arena.pending))

    service._tick = tick
    service._publish_committed = publish

    if detailed:
        wrapped(service, '_persist_many', 'persistMs')
        wrapped(battle_persistence, 'dump_arena', 'checkpointMs')
        wrapped(TankActions, '_flight', 'flightStepMs')
        wrapped(battle_runtime, 'actor_contact', 'actorContactMs')
        wrapped(cpp_backend.RectangleIndex, 'contact', 'nativeRectContactMs')
        wrapped(battle_persistence, 'encode_checkpoint_graph', 'checkpointGraphMs')
        wrapped(service, '_present', 'presentRecipientMs')
        original_fanout = service._fanout

        def fanout(match, packets, **kwargs):
            if cycle is not None:
                samples['preFanoutPackets'].append(len(packets))
                samples['preFanoutBytes'].append(sum(8 + len(packet[1]) for packet in packets))
            return original_fanout(match, packets, **kwargs)

        service._fanout = fanout

        class TimedQueue(queue.Queue):
            def _put(self, item):
                super()._put((clock(), item))

            def _get(self):
                enqueued, item = super()._get()
                if item[0] == 'handle' and start <= enqueued < stop:
                    samples['commandWaitMs'].append((clock() - enqueued) * 1000)
                    samples['queueDepthAtDequeue'].append(self._qsize() + 1)
                return item

        service._commands = TimedQueue(maxsize=service._commands.maxsize)
        original_connection = storage.connection

        class WorkerConnection:
            def __init__(self, connection):
                self.connection = connection

            def execute(self, sql, *args):
                if cycle is not None and sql.startswith(('INSERT INTO multiplayer_matches', 'UPDATE worlds')):
                    samples['dmlRows'].append(1)
                return self.connection.execute(sql, *args)

            def commit(self):
                before = clock()
                self.connection.commit()
                mark('sqliteCommitMs', clock() - before)

            def __getattr__(self, name):
                return getattr(self.connection, name)

        @contextmanager
        def connection(*args, **kwargs):
            import threading
            with original_connection(*args, **kwargs) as db:
                yield WorkerConnection(db) if threading.current_thread() is service._thread else db

        storage.connection = connection

    def setup_state():
        match = service.matches[1_000_089]
        return {
            'phase': match.phase, 'error': bool(match.error), 'ticks': match.ticks,
            'actorPositions': [match.arena.actors[actors[p]].position for p in profiles],
            'journal': service._db.execute('PRAGMA journal_mode').fetchone()[0],
            'sync': service._db.execute('PRAGMA synchronous').fetchone()[0],
            'pageSize': service._db.execute('PRAGMA page_size').fetchone()[0],
        }

    def arrange():
        # Benchmark-only starting positions. Native spawns are far enough apart
        # to reject the targeted E and exercise mostly missed projectiles.
        match = service.matches[1_000_089]
        geometry = match.arena.geometry
        points = []
        for y in range(240, geometry.height - 240, 96):
            for x in range(240, geometry.width - 272, 96):
                pair = [(x, y), (x + 160, y)]
                if not all(geometry.can_walk_to(point) and
                           all(math.dist(point, previous) >= 80 for previous in points)
                           for point in pair):
                    continue
                if geometry.wall_contact(*pair, bullets=True) is not None:
                    continue
                points.extend(pair)
                if len(points) >= options.players + options.players % 2:
                    for profile in profiles:
                        actor = match.arena.actors[actors[profile]]
                        actor.position = points[actor.id - 1]
                    return
        raise RuntimeError('No clear opposing pairs on benchmark map')

    service._bench_state = setup_state
    service._bench_arrange = arrange
    try:
        service.start(1_000_089, {'owner_id': host, 'map_id': 19}, accounts, bots)
        for profile in profiles:
            service.entry(profile)
        if options.players > 1:
            service._call('bench_arrange')
        time.sleep(3.5)
        initial = service._call('bench_state')
        pos = initial['actorPositions']
        center = tuple(round(sum(point[i] for point in pos) / len(pos)) for i in range(2))
        if len(pos) == 1:
            center = (pos[0][0] + 260, pos[0][1])
        for profile in profiles:
            service.drain_presented(profile)
        before = resources()
        start = clock()
        stop = start + options.seconds
        cadence = 3 if options.pattern == 'burst' else 0.8
        slots = ((1, 2, 0, 10, 0) if options.pattern == 'burst' else (1, 0, 2, 0)) if options.players > 1 else (2, 0, 10, 0)
        schedule = sorted((offset, profile, slots[wave % len(slots)], wave)
                          for wave in range(math.ceil(options.seconds / cadence))
                          for index, profile in enumerate(profiles)
                          if (offset := 0.16 + cadence * wave +
                              (0 if options.pattern == 'burst' else .55 * index / len(profiles))) < options.seconds)
        cursor = 0
        observed_waves = defaultdict(list)
        accepted = rejected = 0
        os_samples = [before]
        while (now := clock()) < stop:
            while options.pattern != 'idle' and cursor < len(schedule) and now >= start + schedule[cursor][0]:
                offset, profile, slot, wave = schedule[cursor]
                cursor += 1
                sent = clock()
                actor = actors[profile]
                target = (actor + 1 if actor % 2 else actor - 1) if options.players > 1 else 0
                if target > options.players:
                    target = 2
                aim = pos[target - 1] if target else center
                waiting = submitted[actor, slot]
                waiting.append((sent, wave))
                result = service.submit_input(profile, 503, struct.pack('<IIBhh', 1_000_089, target, slot, *aim))
                accepted += result
                rejected += not result
                if not result:
                    waiting.pop()
                samples['sendLatenessMs'].append((sent - start - offset) * 1000)
            for profile in profiles:
                packets = service.drain_presented(profile)
                observed = clock()
                row = output[actors[profile]]
                row[0] += len(packets)
                row[2] += bool(packets)
                for mid, body in packets:
                    row[1] += len(body) + 8
                    if mid == 1572 and len(body) >= 26:
                        actor, = struct.unpack_from('<I', body, 22)
                        if actor == actors[profile]:
                            request = cast_responses.pop((body, actor), None)
                            if request is not None:
                                sent, wave = request
                                samples['inputToOwnMailboxMs'].append((observed - sent) * 1000)
                                observed_waves[wave].append(actor)
                    if profile == host:
                        digest.append([round((observed - start) * 1000, 3), mid, len(body)])
            if now - os_samples[-1]['wall'] >= 1:
                os_samples.append(resources())
            time.sleep(.002)
        after = resources()
        final = service._call('bench_state')
    finally:
        service.close(require_clean=True)

    frames = samples['commitThenFanoutMs']
    starts = samples['tickStartMs']
    duration = after['wall'] - before['wall']
    return {
        'configuration': vars(options) | {'output': None},
        'status': 'PASS' if frames and final['phase'] == 'battle' and not final['error']
        and (options.pattern == 'idle' or accepted and samples['inputToOwnMailboxMs'])
        and (options.pattern != 'burst' or len(observed_waves[0]) == options.players) else 'FAIL',
        'environment': {'platform': platform.platform(), 'python': sys.version, 'sqlite': sqlite3.sqlite_version,
                        'logicalCpus': os.cpu_count(), 'affinityCpus': len(os.sched_getaffinity(0))
                        if hasattr(os, 'sched_getaffinity') else None, 'accelerators': cpp_backend.status()},
        'setup': initial, 'final': final, 'durationSeconds': duration,
        'tickCount': len(starts), 'tickHz': len(starts) / duration,
        'over20Ms': sum(value > 20 for value in frames),
        'tickIntervalsMs': percentiles([b - a for a, b in zip(starts, starts[1:])]),
        'acceptedInputs': accepted, 'rejectedInputs': rejected,
        'observedActorSlotsByWave': observed_waves,
        'cpuCoreEquivalent': (after['processCpu'] - before['processCpu']) / duration,
        'commitsPerSecond': len(samples['sqliteCommitMs']) / duration if detailed else None,
        'dmlRowsPerSecond': len(samples['dmlRows']) / duration if detailed else None,
        'timingMs': {key: percentiles(value) for key, value in samples.items() if key.endswith('Ms')},
        'maxQueueDepth': max(samples['queueDepthAtDequeue'], default=None),
        'maxFlights': max(samples['activeFlights'], default=None),
        'mailboxByActor': output, 'hostPacketMetadata': digest, 'samples': samples,
        'resources': os_samples + [after],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--players', type=int, choices=(1, 2, 5, 10), required=True)
    parser.add_argument('--pattern', choices=('idle', 'normal', 'burst'), required=True)
    parser.add_argument('--seconds', type=int, choices=range(1, 301), required=True, metavar='1..300')
    parser.add_argument('--probes', choices=('full', 'light'), default='full')
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='bb-battle-perf-', dir=options.output.resolve().parent) as directory:
        report = benchmark(options, Path(directory) / 'isolated.sqlite3')
    with options.output.open('x', encoding='utf-8') as output:
        json.dump(report, output, indent=2)
    return report['status'] != 'PASS'


if __name__ == '__main__':
    sys.exit(main())
