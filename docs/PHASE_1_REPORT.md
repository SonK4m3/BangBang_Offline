# Phase 1 Report

**Overall status: COMPLETE for the approved Python/HTML5 scope.** Phase 1.1 and the independent H1 follow-up passed. See [the stabilization report](PHASE_1_1_STABILIZATION.md) and [independent review](reviews/PHASE_1_INDEPENDENT_REVIEW.md#remediation-review).

**Approved target:** BangBang Offline on Windows, Python and HTML5. The owner explicitly selected this repository. Godot import, editor, native clients and engine export are N/A.

## Environment and verification evidence

Baseline: `main` at `c1cf0f2b`, Windows NT 10.0.26300, PowerShell 7.6.9, Git 2.52.0.windows.1. The modified ignore file and untracked Phase 0 documentation were present before Phase 1. Final environment used Node 24.22.1, bundled CPython 3.13.15 and installed Edge. See [execution plan](plans/PHASE_1_ENVIRONMENT_BOOTSTRAP.md) and [environment](ENVIRONMENT.md).

- `node dev/bootstrap.mjs verify`, exit 0, run `01982ae1-ca29-4d72-b9a4-a75d39c1ef49`. The doctor, matching HTTP readiness instance, HTML MIME, two independent Chromium profiles, shared-room roster join/removal, GATE and CHAT socket closure and owned process exit passed.
- Repeat `node dev/bootstrap.mjs verify` with both port search starts set to occupied loopback port `63592`, exit 0, run `f966deae-6549-4555-8f9a-3590c0266a0c`. HTTP selected `63593` and native TCP selected `63594`. The same two-client scenario and cleanup passed on fresh runtime state.
- `npm run verify`, exit 0, run `ad4120df-9dc8-4c7a-a5df-ac86127a9d20`. Both browsers logged in, the host roster synchronized and guest logout closed both persistent sockets.
- `npm run build:web`, exit 0, run `7876558e-4dbe-48e3-a552-1a670f06c89b`. HTML and the JavaScript entry served with expected MIME types. `npm run dev:stop` stopped a persistent `npm run dev:server` started from another terminal. The owner exited 0 in run `b9c31c81-4b14-4987-9ad4-227f66e8ece1`.
- Evidence root is `.artifacts/runs/<run-id>/`. See `report.json`, `doctor.log`, `server.log`, both `client-*.json` event summaries and both PNG screenshots. These artifacts are local and Git ignored.
- Earlier runs exercised nonzero failure paths including login wait and readiness timeouts. An occupied-port test identified a Windows bind-probe issue, addressed by checking for a listening socket before probing bind availability.
- The passing room scenario did not exercise in-match combat or LAN play. Some browser resource requests recorded connection refusals without blocking the scenario.

## Commands and files

Run these from the repository root with `npm run <command>`.

| Command | Behavior |
| --- | --- |
| `doctor`, `check`, `setup` | Unattended package check. Setup uses the shipped runtime and installs no dependencies. |
| `dev:server`, `dev:web` | Serve an isolated game and print its URL. Ctrl+C stops the owned run. |
| `dev:client`, `test:smoke` | Run a headless browser login against an isolated server. |
| `dev:multiplayer`, `dev:web:multiplayer` | Run independent browser profiles and the two-player room scenario. |
| `verify` | Run the full local smoke suite and write its result. |
| `dev:stop` | Ask persistent development runners to clean up their own processes. Ctrl+C works in the owning terminal. |
| `dev:editor` | Start the isolated server and open the existing browser game for development. |
| `build:web:debug`, `build:web` | Validate serving the existing Web entry points. This stack serves modules directly. |

Automation lives in `dev/bootstrap.mjs`. The portable launcher accepts port search starts. The dev runner disables optional mirror fetching using `BB_LOCAL_ASSETS_ONLY=1`. Isolation uses SQLite backup, a separate state directory and disposable browser profiles. Phase 1.1 added a private owner-to-server shutdown pipe, checked native handler drain and both ports, and independently verified the browser open and stop commands. Forced termination remains a fallback and fails the graceful server check.

## Acceptance matrix

| Criterion | Status | Evidence or result |
| --- | --- | --- |
| AC-01 | N/A | Godot engine version |
| AC-02 | N/A | Godot CLI |
| AC-03 | N/A | Godot export templates |
| AC-04 | PASS | Windows, Python, browser and automation prerequisites documented |
| AC-05 | PASS | Unattended doctor, SQLite and accelerator checks |
| AC-06 | PASS | Original baseline captured in the plan |
| AC-07 | PASS | Phase 0 documentation preserved in the working tree |
| AC-08 | PASS | Run directory and local state ignored |
| AC-09 | PASS | No new source credentials. Run files can contain private local state |
| AC-10 | PASS | Existing runtime retained. Local asset mode and port probing added |
| AC-11 | N/A | Godot import |
| AC-12 | N/A | Godot parse and resource checks |
| AC-13 | PASS | HTML and launcher entry points documented |
| AC-14 | N/A | Godot native client |
| AC-15 | PASS | Phase 1.1 verified two browsers in a shared scene and remote movement |
| AC-16 | PASS | Python entry and Sixcube transport documented |
| AC-17 | PASS | Matching instance on /health |
| AC-18 | N/A | Godot native multi-client launch. Web equivalent covered by AC-29 |
| AC-19 | PASS | Two independent browser profiles authenticated |
| AC-20 | PASS | Host saw guest join and leave |
| AC-21 | PASS | Guest logout closed GATE and CHAT sockets |
| AC-22 | PASS | Loopback port fallback and bounded readiness |
| AC-23 | PASS | Owned browser and server process exit observed |
| AC-24 | PASS | Existing HTML5 renderer and local browser constraints documented |
| AC-25 | N/A | Godot debug export |
| AC-26 | N/A | Godot release export |
| AC-27 | PASS | HTML MIME and actual browser loading |
| AC-28 | PASS | Two browser logins and room smoke |
| AC-29 | PASS | Two separate browser profiles on one instance |
| AC-30 | PASS | Shared room roster synchronized |
| AC-31 | PASS | No uncaught runtime exception or scenario-blocking browser errors in passing run. Nonblocking connection refusals recorded |
| AC-32 | PASS | npm commands documented, including cross-terminal stop |
| AC-33 | PASS | Browser executable, port search starts and client count configurable |
| AC-34 | PASS | Runs generate independent working state |
| AC-35 | PASS | Bounded operations and observed 0/1 exits |
| AC-36 | PASS | Verify aggregates checks and returns nonzero on failure |
| AC-37 | PASS | Server log and separate browser event summaries per run |
| AC-38 | PASS | Reports, event summaries and screenshots generated |
| AC-39 | PASS | Environment, usage and recovery documented |
| AC-40 | PASS | Contributor guide visible to Git |
| AC-41 | PASS | All criteria mapped. Runtime rows refer to run evidence below |
| AC-42 | PASS | Repeated on isolated database, launcher state and browser profiles |

## Remaining coverage

The H1 implementation now propagates native cleanup and shared worker close failures. Three consecutive verification runs exercised shutdown and restart on the same isolated database. See the H1 remediation evidence in the [stabilization report](PHASE_1_1_STABILIZATION.md#h1-remediation).

Phase 1.1 verified movement synchronization and battle exit across three consecutive runs. Doctor, Web serving and verification also passed in a separate workspace copy during the independent review. Public and LAN deployment remain outside the executed scenario. See [stabilization results](PHASE_1_1_STABILIZATION.md) and [technical debt](TECHNICAL_DEBT.md).
