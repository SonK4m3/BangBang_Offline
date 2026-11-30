# Phase 1 Independent Completion Review

**Current verdict: APPROVED for the Python/HTML5 Phase 1 scope.** See the remediation review below. The original review findings and statuses are preserved as baseline evidence.

## Scope and baseline

Reviewed Windows checkout `main` at `c1cf0f2b`. Before execution, Git showed edits in `.gitignore`, `README.md`, three server modules and existing untracked `AGENTS.md`, `dev/`, `docs/`, and `package.json`. The prior commit history contains package resources and an inventory fix. Reviewed the contributor guide, README, development guide, plans, Phase 1 and stabilization reports, npm scripts, runner, lifecycle diff and saved runs. No implementation edits, installations, or production service calls were performed.

## Evidence and source map

- **A — Architecture.** HTML imports the JS client entry, which composes the connection, DOM UI and battle view. WebGL textured sprites fall back to Canvas2D, and audio uses Web Audio. Python starts the HTTP edge, WebSocket relay and Sixcube TCP listener. The Python arena and shared worker own game simulation. The browser predicts some local movement and applies authoritative packets for remote state. SQLite owns save data and C++ optionally accelerates geometry/checkpoint encoding. No tracked Godot project, scene or export preset was found. The architecture doc labels future proposals separately. [Client entry](../../www/html5/index.html#L347) · [Renderer](../../www/html5/sprite_surface.js#L31) · [Audio](../../www/html5/m6_audio.js#L36) · [HTTP](../../server/app.py#L244) · [Bridge](../../server/html5_bridge.py#L590) · [Arena](../../server/battle_runtime.py#L168) · [Worker](../../server/multiplayer_battle.py#L195) · [SQLite](../../server/storage.py#L60) · [C++](../../server/cpp_backend.py#L158).
- **D — Commands.** `doctor` invokes bundled Python directly with a bounded timeout and checks SQLite and acceleration. `dev:open` and `dev:editor` dispatch the same visible-profile path. Both multiplayer aliases use the browser runner. `dev:web:multiplayer` additionally accepts lobby or room shutdown stages. `build:web` checks static MIME and JavaScript entry contents. `dev:stop` requests shutdown from persistent owners via their run-directory marker, while `verify` owns its own teardown. The Edge default is machine-specific but documented and overridable with `BB_BROWSER`. Node 24 is required for the native APIs and no npm dependencies are declared. [npm mapping](../../package.json#L5) · [Environment](../ENVIRONMENT.md) · [Development](../DEVELOPMENT.md).
- **R — Runtime ownership.** Each run uses SQLite backup and unique state, browser profiles and credentials. Readiness requires the child PID and matching health instance. Stop requests address run directories and never kill the PID from a marker. A stale PID reused by another process can make stop wait on a stale directory, but cannot make it terminate that process. A simultaneous port probe/bind race can still fail one startup. [Runner](../../dev/bootstrap.mjs#L65) · [Stop](../../dev/bootstrap.mjs#L166) · [Launcher](../../server/portable_launcher.py#L21).
- **M — Match assertions.** Normal UI paths handle room, ready/camp rules, tank confirmation, keyboard action and exit. Two browser snapshots compare the map and scene and independently see the human actors. The guest's coordinates come from the server-packet reducer, not host prediction. The gate would catch a complete loss of remote actor or motion updates. See M2 for the remaining attribution gap. [Scenario](../../dev/bootstrap.mjs#L317) · [Position reducer](../../www/html5/combat_state.js#L438).
- **E1 — Independent execution.** Ran `npm run doctor`, `npm run build:web`, and `npm run verify` in the existing separate workspace copy `.artifacts/onboarding-1c2b9bc6-46be-4742-b832-cccf27b6b2c9`. Compared SHA-256 hashes of package.json, runner, app, launcher and Sixcube server against the primary workspace. All five matched. All three commands exited 0. Nested run IDs: doctor `e7c27108-2068-4821-a5c1-09dbb350aed4`, Web `7b235bc9-675c-43f7-9c62-477905eb7ecd`, full verify `3c534e5d-62b5-420c-98eb-ba9e62583cdf`. The full verify observed both browsers in the match, remote movement, guest exit, socket closure, server exit, and both listener probes. All evidence was written below the copy. This checks same-machine portability of the copied tree and does not establish fresh machine onboarding.
- **E2 — Earlier evidence inspected.** Room/lobby/no-player and visible editor lifecycle artifacts are linked by run ID in the stabilization report. The three consecutive successful run IDs are `7a5f02c4-ed8c-4ef9-9d5b-e87a3536dbde`, `75e55ce3-c6d1-4bc2-8909-9c40f7ebc15d`, and `afce21a3-b053-43a9-9672-c0dae600341d`. The last guest screenshot shows the Robo match and HUD. Its match JSON records the actor moving from `[516,372]` to `[540,372]`. Editor was assessed from its retained evidence and source, rather than opened again. [Stabilization run index](../PHASE_1_1_STABILIZATION.md#L15).
- **E3 — Earlier failed run.** `e5c2285b-313d-4f9e-9c53-be7a90a3aacf` reports successful match exit and active socket closure, followed by native drain and two browser process failures. The report exits 1. The timestamped native socket errors start at 18:20:06.979, the server log last write is 18:20:18, and the report last write is 18:20:33. These are coarse file-time observations consistent with the old bound, rather than per-handler or browser exit durations.

## Shutdown investigation and findings

### H1 · High · Drain success can hide failed persistence

The runner requires exit 0, the drain log marker and closed ports before reporting graceful PASS. Forced termination happens after a failed graceful check and cannot promote that check to PASS. However, the server joins only the TCP listener and connection handlers. A handler catches and logs exceptions from shared room disconnect and checkpoint, then returns normally. The shared battle worker is a daemon, owns a SQLite context and exposes `close()`, but the dev shutdown path does not call it. Consequently a failed disconnect/save or an unjoined shared worker are invisible to the success predicate. E1 proves the sockets and process ended. Its artifacts do not prove the final transaction result or worker close. No lost save was observed. **Required:** propagate cleanup failures, close and join the shared worker with a bound before the drain marker, and verify a persisted match resumes or is settled as expected on the same isolated DB. [Handler finalizers](../../server/sixcube_server.py#L1847) · [Application join](../../server/app.py#L342) · [Shared worker and close](../../server/multiplayer_battle.py#L164) · [Worker close](../../server/multiplayer_battle.py#L907) · [PASS predicate](../../dev/bootstrap.mjs#L203).

### M1 · Medium · Timeout improvement has execution evidence, with incomplete attribution

The native join grew from 12 to 25 seconds and the outer runner wait from 15 to 30 seconds. Browser wait grew from 5 seconds to 8 seconds plus a 5-second fallback. E3 confirms the original native join expired after socket shutdown and both browser children missed the observed exit deadline. The logs identify neither the exact waiting handler or database operation nor why the browser exits were late. Subsequent successes support the new bounded configuration, while the specific cause remains unresolved. Add monotonic phase timings and child exit/fallback outcomes to the sanitized report. [Bounds](../../server/app.py#L346) · [Runner waits](../../dev/bootstrap.mjs#L203) · [Connection shutdown](../../server/sixcube_server.py#L1918).

### M2 · Medium · Movement evidence could identify the packet more precisely

The runner compares a guest-observed verified host coordinate before and after input. The reducer also sets that field for spawn refresh, forced movement and server stop. The assertion retains neither source nor receive time and accepts a changed coordinate from any of those updates. E1 and E2 provide positive evidence of synchronized movement. They do not isolate the input causal chain from other authoritative moves. Capture guest packet source/order, assert it advances after input, check movement direction, and take a settled baseline. Browser reports intentionally omit URLs, console bodies and packet bytes, so resource errors can be counted but cannot be traced to their asset from the report alone. The local run tree contains private SQLite/profile data and generated admin key files and is ignored. [Movement assertion](../../dev/bootstrap.mjs#L347) · [Reducer sources](../../www/html5/combat_state.js#L144) · [Event summary](../../dev/bootstrap.mjs#L109).

### L1 · Low · Multiplayer command description is stale

The development guide still describes the aliases as a room smoke scenario. Both now run the full match by default. Document that behavior and the optional stage-specific shutdown. [Development commands](../DEVELOPMENT.md#L9) · [Scenario dispatch](../../dev/bootstrap.mjs#L293).

## Acceptance matrix

Reported status is from the Phase 1 and stabilization reports. Evidence keys above supply source references. H1 is the required remediation. M1, M2 and L1 are optional improvements unless needed to demonstrate H1 reliably.

| Criterion | Reported | Independent | Evidence and limits |
| --- | --- | --- | --- |
| AC-01 | N/A | N/A | Engine version. Approved Python/HTML5 scope. |
| AC-02 | N/A | N/A | Godot CLI. Approved Python/HTML5 scope. |
| AC-03 | N/A | N/A | Export templates. Approved Python/HTML5 scope. |
| AC-04 | PASS | PASS | Runtime prerequisites — E1, D |
| AC-05 | PASS | PASS | Package doctor — E1, R. Browser prerequisite has a separate check |
| AC-06 | PASS | PASS | Baseline — Git and execution plan |
| AC-07 | PASS | PASS | Preserved changes — working tree diff, no original data edits |
| AC-08 | PASS | PASS | Artifact ignore — .gitignore and git check-ignore |
| AC-09 | PASS | PASS | No new tracked credentials — diff and event summary inspection |
| AC-10 | PASS | PASS | No engine change or architecture migration — Git diff |
| AC-11 | N/A | N/A | Godot import. Approved Python/HTML5 scope. |
| AC-12 | N/A | N/A | Godot resource validation. Approved Python/HTML5 scope. |
| AC-13 | PASS | PASS | HTML and Python entry points — A |
| AC-14 | N/A | N/A | Godot native client. Approved Python/HTML5 scope. |
| AC-15 | PASS | PASS | Live match smoke — E1, M |
| AC-16 | PASS | PASS | Server and transport — A |
| AC-17 | PASS | PASS | Instance readiness — E1, R |
| AC-18 | N/A | N/A | Godot native multiplayer. Approved Python/HTML5 scope. |
| AC-19 | PASS | PASS | Independent profiles — E1, R |
| AC-20 | PASS | PASS | Room and remote updates — E1, M |
| AC-21 | PASS | PASS | Match exit and socket closure — E1, M |
| AC-22 | PASS | PASS | Collision recovery and bounded polling — E2, R |
| AC-23 | PASS | PASS | Owned cleanup — E1. Failure propagation gap H1 |
| AC-24 | PASS | PASS | Web compatibility — A, D |
| AC-25 | N/A | N/A | Godot debug export. Approved Python/HTML5 scope. |
| AC-26 | N/A | N/A | Godot release export. Approved Python/HTML5 scope. |
| AC-27 | PASS | PASS | Static MIME and browser load — E1 |
| AC-28 | PASS | PASS | Web smoke — E1 |
| AC-29 | PASS | PASS | Two isolated browser sessions — E1 |
| AC-30 | PASS | PASS | Room and match sync — E1, M |
| AC-31 | PASS | PASS | No scenario-blocking exception in E1. See M2 for network evidence limits |
| AC-32 | PASS | PASS | Commands mapped — D. Visible launch inspected through E2 |
| AC-33 | PASS | PASS | Browser, client count and ports — R, D |
| AC-34 | PASS | PASS | Repeated independent runs — E1, E2 |
| AC-35 | PASS | FAIL | Timeouts and exit behavior — E1, E3. See M1 for timing evidence. Required graceful failure can be missed (H1). |
| AC-36 | PASS | FAIL | Verify verdict integrity — H1. Required graceful failure can be missed (H1). |
| AC-37 | PASS | PASS | Separate logs and event summaries — E1 |
| AC-38 | PASS | PASS | Artifacts and exit evidence — E1, M1 |
| AC-39 | PASS | PASS | Copied workspace onboarding — E1, D |
| AC-40 | PASS | PASS | Contributor guide exists and is visible to Git — D |
| AC-41 | PASS | PASS | 42 original rows documented — Phase 1 report |
| AC-42 | PASS | PASS | Isolated runtime and copied workspace verification — E1 |
| AC-STB-01 | PASS | PASS | Same room — E1, M |
| AC-STB-02 | PASS | PASS | Existing readiness, camp and tank confirmation — E1, M |
| AC-STB-03 | PASS | PASS | Both loaded — E1, match screenshots and scene check |
| AC-STB-04 | PASS | PASS | Common scene/map with human actors — E1, M |
| AC-STB-05 | PASS | PASS | Remote verified coordinates changed — E1, M2 limits attribution |
| AC-STB-06 | PASS | PASS | Guest returned to lobby through battle UI — E1, M |
| AC-STB-07 | PASS | PASS | No-client Web serving shutdown — E1 |
| AC-STB-08 | PASS | FAIL | Connected clients closed sockets — E1 and E2. Full drain verdict affected by H1 |
| AC-STB-09 | PASS | PASS | Sockets, children and ports closed in E1. Browser descendant telemetry limited — M1 |
| AC-STB-10 | PASS | PASS | Restart on fresh local state — E1 and E2 |
| AC-STB-11 | PASS | PASS | Editor screenshot and successful cross-terminal stop — E2; alias maps to same command |
| AC-STB-12 | PASS | PASS | Three adjacent passing historical runs and one independent replay — E1, E2 |
| AC-STB-13 | PASS | PASS | Doctor, Web and full verify in matching separate directory — E1 |
| AC-STB-14 | PASS | PASS | Source documentation aligns with observed stack — A |
| AC-STB-15 | PASS | PASS | No gameplay edits in diff. Existing match smoke passed — E1, A |
| AC-STB-16 | PASS | PASS | Reports, screenshots, failure logs and match coordinates — E1, E3 |
| AC-STB-17 | SKIPPED | FAIL | Independent review performed. H1 remains open |

## Readiness and verdict

Before Phase 2, close H1 and repeat the active-match shutdown against an isolated save, with evidence that the worker and final persistence completed. Record the outcome against AC-STB-17. Optional improvements are timed shutdown evidence, a stronger movement packet assertion, and command documentation cleanup. **Final verdict: CHANGES REQUIRED.**

## Remediation review

The independent follow-up reviewed cleanup error propagation, bounded handler and worker joins, the exit/marker/port predicate, and same-save recovery evidence. H1 closes for the development runtime. Three consecutive full runs passed, and a final run `e75a25a7-921b-41b3-9a9d-98c4184a7af8` also explicitly asserted the canonical host disconnect state before and after restart.

An injected final disconnect error and a simulated worker join timeout both made `npm run verify` return 1 without emitting the drain marker. This resolves the original failures of AC-35, AC-36 and AC-STB-08 for the verified scope. AC-STB-17 is PASS. The old live timeout's exact wait source remains unknown, and stronger packet attribution and fine-grained timing remain optional. See [H1 execution evidence](../PHASE_1_1_STABILIZATION.md#h1-remediation).
