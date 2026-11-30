# Phase 3A performance baseline — BangBang_Offline

Audit-only document. No production source was modified, no remediation implemented, no Phase 3B started. Phase 2C has no
implementation artifacts (missing implementation and documentation; no uncommitted 2C work found), so no 2C tooling, gates or
claims are used here. All numbers below come from runs executed on 2026-11-29 in this
worktree, or are explicitly marked [Estimated from code]. The bundled save `data/bangbang.sqlite3` was never opened for writes.
## Scope and method

Commands were run sequentially (never in parallel), isolated with `BB_HTTP_START` / `BB_NATIVE_START`, each through the existing
`dev/bootstrap.mjs` harness. The harness copies the bundled SQLite save into an owned `.artifacts/runs/<uuid>/` directory and
deletes transient copies for scenario runs (`dev/bootstrap.mjs:82-84`, `:287-293`). Ports were R2 24617/52052, R3 24717/52152,
R4 24627/52062, R5 24637/52072, R6 24737/52252 (HTTP/native); R1 `doctor` starts no server.

Wall time was measured externally with `System.Diagnostics.Stopwatch` around `npm`; `duration` below is the harness-reported
`durationMs` from `report.json` (written at `dev/bootstrap.mjs:295-297`). Each `build:web`/`verify`/`inspect-match` run also
re-runs the doctor check internally.
### Environment and host-load context

- Windows host, 13th Gen Intel Core i7-1365U, 12 logical processors, 32,433 MB RAM, 17,898–18,470 MB free before each run. Node
  v24.22.1; harness Python is bundled `runtime/python/python.exe` (3.13.15 — the system `python` on PATH is 3.14.5 and is not
  used). C++ combat acceleration active (`cpp`, ABI 1, startup self-check passed, per `doctor.log`).
- The machine was not idle: 61–63 pre-existing `chrome`/`node`/`msedgewebview2` processes totalled ~3.9–4.1 GB working set before
  each run; no other game server or harness browser was live (`active.json` absent, planned ports free), and the other Phase 3A
  auditors were told not to run browser scenarios — these six runs are the only runtime measurements this session.
## 1. Baseline results

`duration` is report `durationMs`; wall time (includes npm/node startup) is in parentheses. Peak RSS is `runnerPeakRssKiB` (Node
runner maxRSS reported by the harness), not server or browser RSS.

| # | Command | Run ID | Duration | Peak RSS | Result |
| --- | --- | --- | --- | --- | --- |
| R1 | `doctor` | `1003fcea-bcf1-40c4-bdf3-b643aebea863` | 431 ms (wall 1,213 ms) | 67,884 KiB | PASS, exit 0 — 2 artifacts, 1,202 B |
| R2 | `build:web` | `7fd24f33-b95e-46d1-b40d-aa618fd0c2c6` | 4,474 ms (wall 5,127 ms) | 95,220 KiB | PASS, exit 0 — 6 checks incl. `web package`, shutdown 518 ms |
| R3 | `build:web` repeat | `762b90e3-41b1-4ffb-924e-8b468c1e8669` | 5,388 ms (wall 6,593 ms) | 95,512 KiB | PASS, exit 0 — shutdown 535 ms |
| R4 | `verify` | `43fe16ca-efd5-4664-89b8-6e31ea650dcf` | 80,460 ms (wall 81,425 ms) | 95,176 KiB | PASS, exit 0 — 15 checks incl. `same-save recovery`; shutdown 12 / 521 ms |
| R5 | `movement-replication` | `94028fd7-69c9-41d5-b5b2-217092d26a12` | 88,841 ms (wall 89,598 ms) | 95,512 KiB | PASS, exit 0 — 14 checks incl. `movement trace`; shutdown 2,454 ms |
| R6 | `movement-replication` repeat | `ce72cda8-fcc4-423c-bc09-8596faedc184` | 63,927 ms (wall 64,826 ms) | 95,392 KiB | PASS, exit 0 — 14 checks; shutdown 6 ms |

Variance and repeat notes:

- `build:web` (R2 vs R3): report duration 4,474 → 5,388 ms (+20.4%), wall 5,127 → 6,593 ms (+28.6%), same checks and same 8-file /
  13,417,204 B footprint — run-to-run host noise, not a code change.
- `movement-replication` (R5 vs R6): 88,841 vs 63,927 ms — a 1.39× spread (−28% / +39% about the mean of 76.4 s) with comparable
  pre-run load (61 vs 61 processes, ~4.0 GB WS). Both PASS; one repeat cannot separate load from flow-path change.
- `verify` has one sample this session (80.5 s). Phase 2B documented 76.7–102.5 s for the same flow and 71–262 s for movement
  runs, so current numbers are inside that historical envelope (`docs/PHASE_2B_REPORT.md`, "Resource measurements").
- All six runs PASSed on first attempt; no retry was needed and none was classified as flaky. Browser-flow peak RSS was stable at
  95,176–95,512 KiB (0.35% spread) across `build:web`, `verify` and both movement runs — runner process only.
## 2. Resource usage and anomalies

| Run | Artifact files | Artifact bytes | Notes |
| --- | --- | --- | --- |
| R1 doctor | 2 | 1,202 | `doctor.log` 766 B, `report.json` 431 B |
| R2/R3 build:web | 8 each | 13,417,204 each | dominated by the 13,381,632 B isolated DB copy (equals bundled `data/bangbang.sqlite3`); logs 1,124 B |
| R4 verify | 13 | 3,063,661 | 3,069 B of logs plus 2 client PNGs and snapshots |
| R5 movement | 21 | 3,640,828 | 4 screenshots = 2,903,334 B (~80%); protocol traces 538,354 B |
| R6 movement | 21 | 3,369,507 | protocol traces 211,934 B |

- R5 protocol capture: `browser.jsonl` 406 events / 115,949 B (~3.4 s window), `server.jsonl` 724 events / 203,344 B (11.835 s
  window), merged `events.jsonl` 688 lines / 219,061 B; the inspector is bounded to 512 events / 1 MiB per connection
  (`dev/inspector/protocol-inspector.mjs:3-4`, `:20-29`).
- Console logs stay ~1 KB: the harness runs the server at WARNING (`server/app.py:329-330`), so HTTP request volume is invisible in
  logs; only three `GET /favicon.ico 404` warnings appeared in R5.
- `.artifacts/runs` now holds 70 runs / 12,297 MB, and `.artifacts` overall 105,089 files / ~16.6 GB (including older onboarding
  copies) — runtime evidence is disk-heavy relative to the codebase.
### Observed anomalies

1. **HTTP connection churn (measured).** Immediately after R5, 1,878 sockets were in `TIME_WAIT` across the four HTTP ports used
   during the session (1,469–1,878 on R5's port 24637 in two samples). At the end of R6, its fresh HTTP port 24737 held 1,697
   `TIME_WAIT` sockets while its native TCP port 52252 held 3. Interpreted as one short-lived HTTP connection per static
   module/asset request (estimated cause: `SimpleHTTPRequestHandler` HTTP/1.0 per-request close, `server/app.py:43`); WebSocket
   traffic is long-lived and does not show this.
2. **Ghost LISTEN rows (measured, non-blocking).** For ~2 minutes after R5, `netstat`/`Get-NetTCPConnection` showed `LISTEN` rows
   for port 24637 with `OwningProcess = 0` and a non-zero remote port; a TCP probe was actively refused and no `python.exe`
   remained — stale kernel/API artifacts during `TIME_WAIT` drain, not a leaked listener. Cleanup and graceful-shutdown checks
   passed.
3. **Shutdown-observation outlier (measured).** R5 reported graceful-shutdown exit observation 2,454 ms; all other shutdown
   observations were 6–535 ms (verify 12/521 ms, build:web 518/535 ms). R5 was also the slowest run, so this is attributed to host
   load, but it is an H1-protection signal worth tracking.
4. **Transient post-run peaks.** Immediately after a run, `Get-Process` counted 69–74 matching processes and 5.8 GB WS versus
   61–63 / ~4.0 GB before it; counts fall back after browser teardown. No owned `python.exe` and no `active.json` remained after
   any run; no `dev:stop` was needed (no persistent session).
5. **No failure anomalies.** No timeouts, no browser exceptions, no `BLOCKED` checks, no port collisions.
## 3. Hot-path analysis (measured vs estimated)

Legend: **[M]** directly measured this session; **[E]** estimated from reading code, not profiled.
### A. HTTP static serving and login routes — `server/app.py`

- `Handler(SimpleHTTPRequestHandler)` (`:43`) served by `Server(ThreadingHTTPServer)` (`:241`) — one thread per TCP connection. The
  dev subclass raises `request_queue_size = 64` with an explicit comment that Chromium loads many standalone ES modules
  concurrently (`:376-380`).
- `do_GET` (`:121`) special-cases `/html5/ws` (bridge), `/health`, `/capi`, then static files. `/health` (`:133-139`) opens a
  SQLite connection and runs `SELECT 1 FROM worlds LIMIT 1` plus `cpp_backend.status()` on every request; the harness polls
  `/health` every 250 ms during readiness (`dev/bootstrap.mjs:44-52`, `:85-94`) — [E] low single-digit ms per probe, but a DB
  query per probe.
- Missing-asset fallback proxies to an upstream mirror with `ssl.CERT_NONE`, 5 s timeout, writing fetched bytes under `www/`
  (`:163-189`); the harness sets `BB_LOCAL_ASSETS_ONLY=1` (`dev/bootstrap.mjs:56`), so this path is disabled in measured runs.
- Static payload is very large: `www/html5` has 6,465 files / 2,248,847,762 B (~2.25 GB): 178 JS (2.70 MB), 149 JSON (254.99 MB),
  4,667 PNG (1.64 GB), 719 SWF (103.8 MB), 309 WebP (177.6 MB) [M]. No bundling or minification exists; `build:web` only checks
  serving and MIME types.
### B. WebSocket relay — `server/html5_bridge.py`

- `handle_websocket` (`:590`) validates cookie session, same-origin (`:595`), single A/GATE/CHAT role (`:136-143`) and WebSocket
  v13 headers, then opens one fixed loopback native TCP connection (`:624-627`, `TCP_NODELAY`, 3 s connect timeout). One extra
  thread pumps native→browser (`:675-704`); the handler thread relays browser→native (`:706-747`).
- Per-message cost: after every reassembled client message the handler calls `lease.active()` (`:735`); the pump thread also
  revalidates the session every `SESSION_CHECK_INTERVAL = 5.0` s (`:37`, `:676-685`). `SessionLease._row` (`:157-160`) calls
  `storage.connection(...)`, and `storage.connection` (`server/storage.py:59-77`) opens a **new** `sqlite3.connect` (URI mode),
  sets `PRAGMA foreign_keys=ON`, checks `PRAGMA user_version` and closes — per call. [E] per-message SQLite connect+SELECT+close
  on the bridge path; small at scenario rates (R5 trace window contains only 8 inbound C501 + 1 C503 [M]) but it scales with
  input rate (see F).
- Frame validation is bounded: `MAX_FRAME = 1 MiB` (`:36`), exact-length canonical framing, masked client frames required, role
  allowlists (`ALLOWED_MESSAGES` `:44-49`); `NativeGuard.feed` (`:189-203`) re-frames native bytes and `_validate_m8`
  (`:365-587`) checks reviewed M8 payload shapes.
- Relay writes are serialized by `write_lock` and flushed per native recv batch (`send_ws` `:653-661`; `native.recv(16384)` `:687`);
  writes are not coalesced across recv batches — [E] acceptable for the ~40 B S1564 packets seen in trace samples.
### C. TCP framing and dispatch — `server/sixcube_server.py`

- `_frame` (`:103`) formats `u16 length + u16 id + payload`; `_pop_frames` (`:541-559`) drains a growing `bytearray` with
  `del buf[:length]` per frame. [E] front-deletion is O(n) per frame and O(n²) per burst when a large batch lands in one recv;
  recv is 4,096 B (`:989`), so this is a latent risk, not an observed stall.
- `_client_handler` (`:567`) sets `TCP_NODELAY` + keepalive (`_tune` `:562`), does a 60 ms Flash policy probe (`:964`), then loops
  `tick_actions()` → `_pop_frames` → `recv(4096)` with a 0.5 s socket timeout (`:984-1001`); on battle entry the timeout drops to
  0.02 s (`:1735`) to keep the shared match drained.
- `tick_actions` (`:641-669`) polls `MultiplayerGate.poll()`, world-boss sync, mail/guild queues and (solo battles only) the local
  arena/checkpoint. Combat frames are batched into one `sendall` (`send_actions` `:619-639`). Shared-match C501/C503/C510/C514 are
  intercepted by the gate and enqueued non-blocking (`:1061`, `:1738-1745`).
### D. Shared battle tick, fanout and persistence — `server/multiplayer_battle.py`

- Single worker thread (`BattleService._run` `:243-294`) advances every match at `TICK_SECONDS = .02` (50 Hz, `:25`), drains a
  bounded command queue (max 2,048, `:203`) with a ~4 ms / ≤32-command budget per cycle (`:258-265`), and persists dirty matches as
  a batch (`_persist_many` `:798-842`).
- `_tick` (`:759-793`): disconnect grace (120 s, `:27`), loading barrier (20 s, `:26`), clock advance, `match.arena.tick()`,
  ordered input dispatch (`handle_for`), marks dirty when packets exist. Fanout (`_fanout` `:887-894`) queues immutable native
  payloads per participant; `_queue_for` (`:861-879`) enforces a 4 MiB per-mailbox cap (`QUEUE_BYTES` `:28`) and forces a resync
  snapshot on overflow; `drain_presented` (`:911-918`) is non-blocking for socket threads.
- [M] R5 server trace: 724 events in 11.835 s → 691 S1564 = **58.4 fanout events/s**, plus S1554 ×25 and C501 ×8 (bridge and worker
  records). This is consistent with a 50 Hz tick where most ticks produce a packet batch during the observed bot-filled match.
- [M] Read-only query of 49 isolated artifact DB copies (no production DB touched) found stored `multiplayer_matches` rows with
  `arena` JSON 116,048–189,453 B and `state` JSON 36,746–49,010 B (~153–238 KB per match row; e.g. run copy `01982ae1-…`: room
  161083 finished, arena 128,221 B, state 38,271 B).
- [E] `_persist_many` serializes, per dirty batch, one `dump_arena` graph per room (comment `:801-802`), a canonical state JSON per
  match, an UPSERT into `multiplayer_matches`, plus `UPDATE worlds` for each participant whose state changed (`:817-828`). If nearly
  every 50 Hz tick is dirty during battle (as the 58.4 S1564/s rate suggests), that is order **7–12 MB/s of JSON encoding plus
  SQLite write amplification per active match**, with `BEGIN IMMEDIATE`/`COMMIT` per batch. This is the largest estimated
  performance risk in the current design; it is not CPU-profiled or write-metered here.
### E. Simulation and collision — `server/battle_runtime.py`

- `BattleArena.tick` (`:402-458`) drains a heap of scheduled events (`heapq`, due-time ordered), then loops `actor.update(now)` for
  every actor (`:448-451`), with mode-specific ticks for PvE/world-boss/map rules. `handle_for` (`:481-490`) resolves the owned
  actor and dispatches `TankActions.handle` (`:1673`); per-map `_map_tick` re-queues itself every 50 ms (`:542`).
- [M] `doctor.log` confirms the C++ accelerator is active for "map rectangle queries, native nine-cell walking, checkpoint graph
  construction" (ABI 1 self-test passed). No native-vs-Python microbenchmark was run (out of scope), so the actual share of Python
  vs C++ simulation time is unknown [E: collision queries delegated to C++; orchestration, packet creation and scheduling stay
  Python].
### F. Client input, state and render — `www/html5/*`

- Render loop is `requestAnimationFrame` (`battle_view.js:299-311`); each frame calls `input.tick(now)` (`battle_view.js:362`) →
  `battle_input.js:618-629`; when a movement key is held and direction != 8 it calls `client.move(...)` (`battle_input.js:626`).
  `m4.js:113-120` runs `beginPredictedStep` then `gate.send(encodeMoveForward(...))` (`m4.js:117`; encoder
  `combat_protocol.js:11-16`).
- `beginPredictedStep` (`combat_state.js:991-1039`) predicts one native 24 px step and refuses a new step while `actor.motion`
  exists (`:1002`). [E] Hold-to-move therefore emits roughly one C501 per step duration (24 px at the actor's speed), not 60/s;
  the short harness movement window produced only 8 C501 admission records [M].
- Inbound packets pass through `applyCombatPacket` (`combat_state.js:695-718`), which bumps revision and per-type counters, validates
  sceneId and updates actor state; presentation interpolates motion in `visualPosition` (`combat_state.js:381-404`). [E] Per-packet
  work is O(1) bookkeeping plus per-actor motion queue handling; no per-frame allocation profiling was done.
- [M] Browser trace R5 capture window (~3.4 s): 406 WS events, dominated by S1564 ×362 and S1554 ×14 — the inbound fanout visible
  to one client in the movement scenario, not a full-match frame rate.
### G. SQLite paths — `server/storage.py`, `server/battle_persistence.py`

- `storage.connection` (`:59-77`) opens a fresh connection per call (no pool), with two PRAGMAs and a schema-version check;
  `save_world` (`:127-146`) does a durable `BEGIN IMMEDIATE` transaction per snapshot with `json.dumps` of non-battle state.
- `battle_persistence.encode` (`:50-100`) serializes the arena object graph to JSON with reference de-duplication; `dump_arena`
  (`:126-145`) encodes actors, pending event heap, buffs, objects, PK state, bot brains and RNG state; `restore_arena` (`:148+`)
  rebuilds it for recovery.
- [M] The isolated DB copy is 13,381,632 B (same as the bundled save); stored arena/state JSON is 116–189 KB / 37–49 KB per match
  row (see D). [E] With 50 Hz dirty-tick persistence, SQLite is on the hot path for every combat tick, not only on match end or
  disconnect.
## 4. Proposed thresholds and regression gates for Phase 3B/3C (proposals only)

These are **proposals**, not implemented gates; Phase 2C tooling does not exist (missing implementation; no uncommitted 2C work). Thresholds are set from a single loaded host and
must be re-derived on a quiet reference machine before enforcement. A gate should fail on status FAIL regardless of timing.

| Gate (proposed) | Baseline measured here | Proposed threshold | Rationale |
| --- | --- | --- | --- |
| `doctor` wall time | 1.2 s wall / 431 ms report | ≤ 5 s, PASS | headroom for cold start/host load |
| `doctor` runner peak RSS | 67,884 KiB | ≤ 80,000 KiB | +18% |
| `build:web` wall time | 5.1–6.6 s | ≤ 12 s, PASS | ~2× baseline for loaded hosts |
| `build:web` runner peak RSS | 95,220–95,512 KiB | ≤ 110,000 KiB | +15% |
| `verify` wall time | 81.4 s (one sample; Phase 2B 76.7–102.5 s) | ≤ 150 s, PASS | absorb known host-load spread |
| movement-replication wall time | 64.8–89.6 s (Phase 2B 71–262 s) | median of 3 ≤ 120 s, each ≤ 240 s, PASS | single run is too noisy |
| browser-flow runner peak RSS | 95,176–95,512 KiB | ≤ 110,000 KiB, no upward trend over 3 runs | catches leak/regression |
| HTTP `TIME_WAIT` after movement run | 1,697–1,878 sockets | ≤ 2,500 on the run's fresh HTTP port | connection-churn regression signal |
| fanout rate in movement capture | 58.4 S1564/s (11.8 s window) | ≤ 75/s with same clients/bots | detects fanout loop or tick-rate regression |
| stored match checkpoint size | arena 116–189 KB, state 37–49 KB | arena ≤ 250 KB, state ≤ 60 KB per reference match | detects checkpoint bloat (write amplification) |
| static client payload | 2.25 GB / 6,465 files; JS 2.70 MB | ≤ 2.5 GB and JS ≤ 3.0 MB; files ≤ 7,000 | payload budget; no bundler exists today |
| run artifact footprint | 3.1–3.6 MB (scenario), 13.4 MB (build:web) | ≤ 6 MB scenario / ≤ 16 MB build:web | disk-growth guard |
| harness metadata | `report.json` has status/exit/duration/RSS only | add CPU time and server RSS sampling in Phase 3B | needed to separate load from regressions |

Additional proposal: record host-load context (process count, free MB) next to each run ID so thresholds can be normalized;
currently `report.json` contains no CPU or host fields.
## 5. Measurement limits

- **Single host, loaded machine.** All timings include 61–63 unrelated Chromium/Node processes and normal desktop activity (~4 GB
  working set); no CPU affinity, priority or idle-machine control. Absolute numbers are not portable; only same-host relative
  comparisons are meaningful.
- **Small sample.** Six runs total (doctor ×1, build:web ×2, verify ×1, movement ×2). No statistical confidence; the 1.39× movement
  spread shows one or two samples cannot detect a moderate regression.
- **No CPU profiling or heap tracing.** No py-spy/perf/Chrome tracing was used; `runnerPeakRssKiB` covers the Node harness process
  only, not the Python server, Edge renderers, bridge threads or the C++ extension.
- **No wire/latency instrumentation.** No end-to-end packet correlation ID exists (Phase 2B limitation), so input→fanout→render
  latency is not measured; fanout rate is inferred from trace record counts.
- **No native-vs-Python microbenchmarks.** C++ acceleration is active per doctor, but its share of frame time is unmeasured; no
  synthetic collision/simulation benchmarks were run.
- **Anomaly attribution is inferred.** The `TIME_WAIT` churn is measured; the HTTP/1.0 per-request-close explanation is estimated
  from the stdlib default and was not proven with packet capture.
- **Disk totals include older artifacts** (Phase 1/2B), so `.artifacts` totals are not this session's footprint alone.
- Phase 2C has no implementation artifacts (missing implementation and documentation); no 2C gates were assumed. This document is audit evidence, not an acceptance verdict.
## 6. Evidence ledger

Exact commands (PowerShell; env vars scoped to the run, cleared afterwards). Each command's stdout/stderr is kept under
`.artifacts/perf-3a/` (gitignored).

```powershell
npm run doctor                     # R1 -> 1003fcea-bcf1-40c4-bdf3-b643aebea863, log r1-doctor.log
$env:BB_HTTP_START='24617'; $env:BB_NATIVE_START='52052'; npm run build:web   # R2 -> 7fd24f33-b95e-46d1-b40d-aa618fd0c2c6
$env:BB_HTTP_START='24717'; $env:BB_NATIVE_START='52152'; npm run build:web   # R3 -> 762b90e3-41b1-4ffb-924e-8b468c1e8669
$env:BB_HTTP_START='24627'; $env:BB_NATIVE_START='52062'; npm run verify      # R4 -> 43fe16ca-efd5-4664-89b8-6e31ea650dcf
$env:BB_HTTP_START='24637'; $env:BB_NATIVE_START='52072'; npm run --silent scenario:run -- movement-replication
#                                                       R5 -> 94028fd7-69c9-41d5-b5b2-217092d26a12
$env:BB_HTTP_START='24737'; $env:BB_NATIVE_START='52252'; npm run --silent scenario:run -- movement-replication
#                                                       R6 -> ce72cda8-fcc4-423c-bc09-8596faedc184
# read-only checkpoint sizing over isolated artifact DB copies (never data/bangbang.sqlite3)
runtime/python/python.exe -I -B -X utf8 .artifacts/perf-3a/inspect_artifact_dbs.py .artifacts/runs/*/game.sqlite3
```

Per-run `report.json`, screenshots and protocol traces live under `.artifacts/runs/<run-id>/`. Sources inspected for the hot-path
section: `server/app.py`, `server/html5_bridge.py`, `server/sixcube_server.py`, `server/multiplayer_battle.py`,
`server/battle_runtime.py`, `server/battle_persistence.py`, `server/storage.py`, `server/auth_store.py`,
`server/multiplayer_gate.py`, `server/combat_protocol.py`, `www/html5/battle_input.js`, `www/html5/combat_state.js`,
`www/html5/battle_view.js`, `www/html5/m4.js`, `dev/bootstrap.mjs`, `dev/inspector/protocol-inspector.mjs`, plus
`docs/PHASE_2B_REPORT.md` for historical envelopes. Git status was unchanged by this audit apart from this file and gitignored
`.artifacts/` evidence; `data/bangbang.sqlite3` was not modified.

## Persistence write measurements (Phase 3B.3 / HB-09)

The Phase 3B.3 measurement-first pass used real checkpoint payloads (11 rows from
the bundled save) to measure WAL growth, per-batch commit latency and checkpoint
truncate cost without changing persistence code. See
[`PERSISTENCE_MEASUREMENTS.md`](PERSISTENCE_MEASUREMENTS.md) and
`npm run bench:persistence`. Headline: single-row commit median 2.566 ms for a
172 KiB median payload; ~0.38 WAL bytes per payload byte; 512 KiB per-row review
cap proposed (largest observed row 238,462 B).
