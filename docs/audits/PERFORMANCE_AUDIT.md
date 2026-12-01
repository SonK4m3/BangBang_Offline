# Phase 3E.1 performance audit

Local diagnosis and before-optimization evidence. The requested follow-up code is in the worktree. Railway incident attribution requires deployment telemetry and a matched staging replay.

## Ranked findings

### 1. Server — durability is on the shared worker's critical path

`server/multiplayer_battle.py` (`BattleService._run`, `_tick`, `_persist_many`, `_publish_committed`) puts simulation and ordered input dispatch ahead of synchronous durability and fanout. Every active tick marks the room dirty, including ticks without human input or outgoing packets. One worker batches dirty rooms into one SQLite transaction, so checkpoint construction, writer acquisition or commit delays every room in that batch. The 20 ms cadence is a target. The loop reanchors after falling behind.

`server/battle_persistence.py:dump_arena` builds a versioned arena graph every time. `_persist_many` also JSON-encodes the canonical match with its member states and serializes each non-left world's state for comparison. The comparison suppresses unchanged world UPDATEs. The canonical room row still updates on every dirty tick. The SQLite commit timer measures the API call and can include WAL checkpoint work. It cannot partition fsync, lock wait and checkpoint work.

The Linux idle run spent 8.17 ms median in persistence with 0.83 ms median in the room tick. The full-probe burst observed all ten first-wave cooldown responses and spent 23.84 ms median in persistence and 2.68 ms in the room tick. SQLite commit and checkpoint encoding both contributed. Local storage variance was high. The storage failure later in the series limits inference about the reported Railway incident. The [baseline](SCALABILITY_BASELINE.md) contains the measurements and [backlog](PERFORMANCE_OPTIMIZATION_BACKLOG.md) contains the remaining candidates.

### 2. Server — bursts concentrate work in one serialized lane

`BattleService.submit_input` is nonblocking and reports queue-full to GATE. The shared worker has 2,048 command slots, executes the first command, then checks a batch deadline of 4 ms before each of up to 31 additional commands. It appends validated inputs to a separate 256-entry per-room queue. The tick advances arena timers and actors once, then drains eligible inputs before commit. Queue residence, the next input frame, durability, socket delivery, and rendering all contribute separate delays.

`server/battle_runtime.py` (`BattleArena.tick`, `TankActions._flight`, `_aquaman_absorbs`) keeps scheduled combat in a due-time heap. Flights can reschedule at 20 ms steps. Non-homing flights scan enemy candidates, run swept actor tests, choose minimum contact with actor-ID tie breaking, and check map-wall contact. Some special skills scan actors again or filter and reheapify pending flights. Homing can use one candidate. The Gundam benchmark isolates one real kit and measures its shared base flight code. A broad phase belongs behind evidence for a collision-dominant composition. See P3 for parity and replay risk.

### 3. Network — fanout amplification is measurable, socket backpressure remains open

`BattleService._fanout`, `_queue_for` and `_present` traverse and filter packets per initialized recipient after commit and store raw and presented forms in a bounded mailbox. The 4 MiB accounting guard uses the larger encoded size across the two forms. Overflow requests a snapshot via the worker. `server/multiplayer_gate.py:poll` drains presented packets, and `_send` encodes and joins Sixcube frames before `sendall`. Active GATE uses a 20 ms receive timeout. The actual drain cadence also depends on input and socket scheduling. `server/html5_bridge.py:handle_websocket` reads up to 16,384 bytes per receive and writes a WS message under a connection lock. Sixcube frames, WS messages, and TCP packets measure different boundaries.

The worker series provides pre-fanout frames and recipient mailbox totals. Use an actual ten-socket test to quantify kernel queues, bridge and edge writes, slow receivers, and public RTT. If presentation or encoding is material, prioritize byte-preserving reuse of stable packet groups with role, cosmetic, and reconnect parity checks. See P2.

### 4. Client — renderer and packet paths share the main thread

`www/html5/net.js:NativeChannel.open` invokes `SixcubeStream.push`, synchronous decode and the packet callback. `www/html5/sixcube.js:SixcubeStream.push` allocates a concatenated receive buffer and slices frame, body and remainder. `www/html5/m4.js` routes the decoded packet to `combat_state.js:applyCombatPacket`. Packet application competes with `BattleView.frame` for main-thread time.

`www/html5/battle_view.js:BattleView.frame` consumes effects, samples audio, iterates actor/buff data, allocates sets and lists, sorts active actors, and draws layered projectiles and effects. `www/html5/sprite_surface.js:drawTransformed` immediately updates vertices and submits one GL draw per ordinary quad. Color filters add passes. Canvas2D issues `drawImage` with transform and compositing changes. `www/html5/m6_audio.js:NativeBattleAudio.play` manages buffers and creates source, gain and pan nodes for new sounds. Use the browser evidence and a target-device 5v5 capture to distinguish draw submission, GC, audio, and texture upload. See P2 for effort, layer-order and audio timing risks.

### 5. Infrastructure — deployed constraints and backend remain unverified

The checkout has a generic Linux Docker path and historical local Phase 3D evidence. The reported Railway service is outside this workspace's configured access. Region, image, replicas, CPU quota/throttling, memory, volume behavior, and public RTT remain unknown. The local image loads Linux x86-64 native geometry and checkpoint backends. `server/cpp_backend.py:initialize` verifies artifacts and supports automatic Python fallback. The native code covers rectangle/walking queries and checkpoint graph construction. Python still runs the worker, actor logic, much of collision, JSON, SQLite control, and fanout.

Platform limitations may amplify the local hot paths. The shared worker is single-threaded and room ownership is in memory. A replica design would require explicit routing and durable ownership, and Railway currently disallows replicas for a service with a volume. [Railway volume constraints](https://docs.railway.com/volumes/reference)

## Nominal cadence

| Stage | Source behavior |
| --- | --- |
| Shared simulation | 20 ms (50 Hz), one worker across shared rooms, real elapsed arena clock. |
| Input | GATE enqueues on accepted input. The worker transfers commands in bounded batches and the room tick drains eligible inputs after advancing arena events. |
| Projectiles | Scheduled events. Base flight reschedules at up to 20 ms or the remaining flight endpoint. |
| Checkpoint and replication | Active tick marks dirty, then one transaction per dirty batch. Event-driven emission follows commit. Setup, leave, and reconnect carry additional barriers or snapshots. |
| Network | Active GATE 20 ms receive timeout. The bridge forwards native receive chunks as WS messages. Browser sends C61 every 15 s and times the S1003 response. |
| Rendering | Browser `requestAnimationFrame`. Part of legacy effect playback uses a 24 Hz timeline. Explicit resource timings retain their own cadence. |
| Persistence maintenance | Local benchmark uses WAL/FULL. Record actual connection settings, page size, and WAL autocheckpoint in Railway. |

## Evidence still needed

1. Identify the Railway project, service, environment, deployment/commit, region, plan, replicas, and incident time window in UTC. In the service Metrics tab capture CPU, memory, disk, and network. With CLI access, run `railway deployment list --service <service> --environment <environment> --json` and `railway metrics --service <service> --environment <environment> --since <UTC-start> --until <UTC-end> --raw --json`. Record graph resolution and deployment instance. [Railway service metrics](https://docs.railway.com/observability/metrics) · [Railway metrics CLI](https://docs.railway.com/cli/metrics)
2. Through `railway ssh --service <stage-service> --environment <isolated-env> --deployment-instance <instance>` on the authorized private test service, record `uname -m`, `python --version`, `/sys/fs/cgroup/{cpu.max,cpu.stat,memory.current,memory.peak,memory.max,io.stat}`, `/proc/<pid>/{io,status}`, and `df -T <volume-mount>`. Sample start/end deltas and one-second intervals. Obtain CPU migration and on-core attribution through authorized scheduler tracing where available. Capture accelerator status from the startup log or known health response. Record SQLite `journal_mode`, `synchronous` and `wal_autocheckpoint` through the service's connection configuration on isolated data. Use `ss -tinp` where available for kernel queues and TCP RTT. Omit environment dumps, credentials, and payload bodies. [Railway SSH](https://docs.railway.com/cli/ssh)
3. Use the same deployment image with isolated accounts and a disposable volume. Replay the incident's map, tanks, positions, and skill cadence. For the wire lane, drive ten authenticated GATE sessions through the normal join/select/enter flow from a separate host. Record accepted casts and frames/bytes per recipient. Collect correlated ingress, dequeue, commit, GATE send, bridge write, client decode and state-observation markers in private logs. Compare normal readers with one bounded slow reader in staging. Record warm and cold runs separately.
4. For the target-device trace, use one foreground hardware-accelerated Chromium window as a participant, with the other nine on other processes/hosts. Capture DevTools Performance with Memory over the same 20–30 s interval including the cast burst. Save a clean and a profiled run. Record GPU/driver/backend, viewport, display refresh, enabled audio, FPS/frame intervals, long tasks, GC, texture memory, and the first frame showing the committed effect. Repeat with Canvas2D. Keep DevTools and inspectors private.

## Follow-up

The worktree includes the follow-up that prepares state JSON before acquiring SQLite's writer lock and skips empty fanout work. It retains the same state representation and commit gate. The follow-up was code-only at the developer's request. The [baseline](SCALABILITY_BASELINE.md) records the comparison procedure, and the [optimization backlog](PERFORMANCE_OPTIMIZATION_BACKLOG.md) records the remaining scope.
