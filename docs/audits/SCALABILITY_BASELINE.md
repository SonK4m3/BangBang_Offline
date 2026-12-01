# Phase 3E.1 before-optimization scalability baseline

Date: 2026-12-01 (Asia/Saigon). Local worker and browser measurements. See the [audit](PERFORMANCE_AUDIT.md) for the Railway evidence gap.

## Reproduction

From the repository root on Windows, run these scenarios serially. Each uses a new UUID under `.artifacts/runs/`. The normal `playtest` suite is unchanged.

```powershell
npm run scenario:list
npm run scenario:run -- perf-idle-1
npm run scenario:run -- perf-skill-1
npm run scenario:run -- perf-combat-2
npm run scenario:run -- perf-combat-5
npm run scenario:run -- perf-combat-10
npm run scenario:run -- perf-burst-10
npm run scenario:run -- perf-overhead-10
npm run scenario:run -- perf-sustained-10
npm run scenario:run -- perf-browser-2
$env:BB_PERF_RENDERER = 'canvas'
npm run scenario:run -- perf-browser-2
Remove-Item Env:BB_PERF_RENDERER
npm run verify
```

The worker lane opens a SQLite backup in an owned temporary directory beside the report. It provisions synthetic profiles, starts a real shared room through BattleService, completes its loading barrier, positions each human pair in clear opposing locations on map 19, and runs the real scheduler, input, arena, transactions, and presentation. It never opens a socket. One-player cases use the ordinary one-human/one-bot configuration. The position override only sets the benchmark's starting state. Cooldowns, damage, projectiles, bot AI and other rules remain active. Driver requests may legitimately be refused by game rules after enqueue. The five burst waves use E, Space, basic, R and basic, at three-second spacing. Staggered combat uses a repeated mix of basic, E and Space. The controlled roster is Gundam and the position fixture bypasses UI map entry for placement purposes.

For Linux use the Phase 3D image or rebuild it from the same change. Run the probe against the image's native Linux files. Bind the script and the artifact destination only, so the Linux process does not read the code or seed DB through a Windows filesystem mount.

```powershell
$out = Join-Path $PWD.Path '.artifacts/phase-3e-linux-replay'
New-Item -ItemType Directory -Force $out | Out-Null
$probe = Join-Path $PWD.Path 'dev/bench_battle.py'
docker run --rm --network none --cpus 2 --memory 2g `
  --mount "type=bind,source=$probe,target=/app/dev/bench_battle.py,readonly" `
  --mount "type=bind,source=$out,target=/out" `
  --env BB_ACCELERATION=auto --entrypoint python bangbang-preview:local `
  -I -B -X utf8 /app/dev/bench_battle.py --players 10 --pattern burst --seconds 15 `
  --probes full --output /out/burst-10.json
```

Use the sizes and windows in the [plan](../plans/PHASE_3E_PLAN.md). Run full/light/light/full in fresh processes with distinct output filenames to estimate instrumentation variance. Use `--env BB_ACCELERATION=python` for a control. Browser capture uses two actual browser clients with one renderer sampled. The browser lane runs separately from the Docker load lane. Its performance sample uses DevTools inputs and private process-local collection; the original H1 flow continues to use its existing assertions.

## Metric definitions

| Metric | Recorded boundary |
| --- | --- |
| Cycle and overruns | Worker scheduler tick start through completion of committed fanout. Overrun is elapsed cycle above 20 ms. Excludes command processing before tick start and later housekeeping. Actual frequency is completed measured cycles divided by the driver window. Raw start-to-start intervals include scheduling gaps. |
| Room tick and skill | `_tick` includes arena events and shared-input dispatch. `handle_for` includes slot validation, cast and packet construction. Flight timer includes base contact, collision outcome, damage and lifecycle. Native rectangle and actor timings are per query. Wrappers overlap. |
| Durability | `_persist_many` inclusive; `dump_arena` inclusive; native/Python graph attempt and SQLite `commit()` separately. DML counts row statements. On a healthy active room, checkpoint commit count and completed cycle count should closely agree, with possible edge-window differences. |
| Worker backpressure | Depth observed as commands dequeue, including the dequeued command. Queue wait ends at dequeue. The fast in-process mailbox consumers poll roughly every 2 ms. Ingress acceptance and confirmed server responses are counted separately. |
| Fanout | Pre-fanout Sixcube packet counts/bytes compared with presented mailbox deliveries, using 8 bytes of Sixcube framing per packet. Excludes WS/TLS/IP framing and kernel queues. |
| Latency | Worker mailbox timing observes an authoritative own-slot response. The initial matrix's owner/slot-only heuristic can pair stale requests with later cooldowns. Treat its long tails as unverified. Browser debug evidence times WS send through matching packet callback, with a bounded window. It does not include the first visible frame. |
| CPU, RSS, I/O | Process CPU in core equivalents, sample of worker tick thread CPU, process RSS, Linux process/cgroup I/O, quota and throttling. Whole physical-core attribution requires scheduler tracing. |
| Browser | RAF intervals and FPS, long task entries, decoded frame dispatch and receive chunk times, current projectile/effect counts, sprite submissions, audio sample time, heap snapshots, CPU sampling profile and filtered V8 GC events. Frame timing includes the browser/host and driver overhead. |

## Evidence layout

- Main Linux series under `.artifacts/phase-3e-native-linux/` with raw samples, logs, exit codes, and SHA-256 fingerprints of the image's worker, battle runtime, persistence, backend and seed database. These file hashes match the audited checkout. The image uses Linux x86-64, Python 3.13.18, a two-vCPU quota, 2 GiB memory, and isolated container storage. This is a Docker Desktop comparison environment on a shared Windows host. The image bypasses the deployment entrypoint for this worker-only lane.
- Earlier Windows portable one-human profile `.artifacts/runs/9ef6eaef-3092-498c-8b12-801720d3d190/`, recorded before the workload refinements.
- Preliminary Linux worktree-bind runs are under `.artifacts/phase-3e-linux/`. The rejected three-second formation/latency trial is under `.artifacts/phase-3e-final/`. They document harness corrections and use a different file access path. Use the main series for cross-size comparison.
## Observed Linux baseline

Timing columns are p50/p95/p99 in milliseconds. Checkpoint commits and match-row writes per second matched the observed cadence in these single-room runs. No world UPDATE was needed within those windows.

| Workload | Actual Hz | >20 ms / cycles | Cycle through fanout | Room tick | Persistence | SQLite commit |
| --- | ---: | ---: | --- | --- | --- | --- |
| 1 human idle | 43.8 | 95 / 526 | 9.39 / 34.31 / 61.06 | 0.83 / 5.03 / 8.49 | 8.17 / 33.55 / 56.44 | 3.87 / 15.54 / 36.61 |
| 1 human skill | 27.7 | 115 / 418 | 12.95 / 123.23 / 245.08 | 1.87 / 19.51 / 77.17 | 11.05 / 92.87 / 235.84 | 4.03 / 61.15 / 222.37 |
| 2 human combat | 33.2 | 132 / 498 | 12.85 / 80.89 / 246.38 | 1.12 / 3.62 / 17.70 | 11.72 / 63.86 / 222.29 | 4.08 / 53.80 / 206.29 |
| 5 human combat | 44.5 | 126 / 668 | 11.91 / 30.28 / 42.03 | 1.43 / 6.43 / 14.14 | 10.26 / 24.37 / 35.81 | 3.79 / 7.19 / 11.87 |
| 10 human combat | 36.6 | 159 / 550 | 14.41 / 42.77 / 67.11 | 2.22 / 8.98 / 17.65 | 11.82 / 33.15 / 50.53 | 2.83 / 8.22 / 16.56 |
| 10 human burst | 18.3 | 197 / 275 | 26.68 / 173.92 / 312.16 | 2.68 / 37.61 / 142.10 | 23.84 / 126.72 / 294.68 | 6.00 / 98.83 / 263.02 |
| 10 human burst, light probes | 46.4 | 145 / 697 | 14.91 / 27.42 / 35.02 | 1.61 / 5.18 / 9.21 | — | — |
| 10 human sustained | — | — | — | — | — | — |

The burst run enqueued 50 commands without ingress rejection. First-wave cooldown responses were observed for all ten actors. Shared command queue wait was 38.07 / 100.98 / 100.99 ms at observed depth up to 10. Skill handling was 0.23 / 1.56 / 11.74 ms per dispatch, and the base flight step was 0.48 / 2.19 / 11.20 ms per invocation, including collision and other flight work. Actor contact was 0.002 / 0.011 / 0.026 ms per query. Peak sampled scheduled flights was 11. Full arena serialization took 12.71 / 22.23 / 43.56 ms and the native graph portion took 2.62 / 12.34 / 27.71 ms. Timers are nested.

Burst fanout delivered 5,454 presented packets and 238,981 framed bytes from 591 packets and 26,396 bytes before per-viewer expansion, or 9.23× by packet and 9.05× by byte. Worker publish time was 0.06 / 1.40 / 2.42 ms. The process used 0.57 average core equivalents, RSS rose from 62.2 to 67.7 MiB, and Linux process write I/O increased by 22.3 MiB. RSS from a 15-second window does not establish a leak.

The full/light pair differed by 146.5 ms at cycle p95, but the eight-second full-probe trial measured 59.61 ms p95 and 32.6 Hz. Docker Desktop then reported a read-only containerd filesystem as the Windows system drive ran out of space. The failed repeat, Python-only control and sustained result are recorded in `exit-codes.jsonl`. The available pair cannot isolate probe overhead from host and storage variance. The rows also do not establish a monotonic scaling curve.

Browser profiles, physical per-core attribution, public RTT, and ten-connection socket evidence are pending. The browser benchmark is implemented for the local two-client harness. The [audit](PERFORMANCE_AUDIT.md) describes how to collect staging and hardware-rendering evidence.

## Follow-up code and comparison

The follow-up prepares ordinary state JSON outside SQLite's writer lock, keeps settlement-dependent serialization inside the settlement transaction, skips the recipient loop for empty fanout, and streamlines actor snapshot filtering when no defaults exist. The same checkpoint and commit cadence applies. The change is aimed at reducing writer lock occupancy and allocations. An uncontended one-room benchmark may show little change when storage service time dominates.

For a matched comparison, use the same `dev/bench_battle.py` in an isolated checkout of the pre-change revision and in the current checkout. Use the same Python/backend, storage device, probe level, and map/workload. Run `perf-burst-10` and `perf-sustained-10` serially for both revisions, with fresh databases. The current harness correlates the exact cooldown body produced by input dispatch with its committed delivery to the originating actor, improving on the initial baseline's slot heuristic. Compare matched reports for cycle tails, persistence/commit time, observation latency and tick Hz. The follow-up has no measured after result.
