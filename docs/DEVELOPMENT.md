# Development Guide

## Environment and startup

From the repository root on Windows with Node 24, npm and Edge:

| Command | Result |
| --- | --- |
| `npm run doctor` | Check portable Python, SQLite and acceleration. |
| `npm run dev:editor` | Start an isolated loopback server and open the web game for development. Edit the source files in your usual editor. |
| `npm run dev:multiplayer` or `npm run dev:web:multiplayer` | Run the two-client browser match smoke scenario. |
| `npm run dev:stop` | Request shutdown of active persistent development runs from a second terminal. |
| `npm run build:web` | Check that the existing HTML and JavaScript entry points can be served with the expected MIME types. The browser loads source modules directly. |
| `npm run verify` | Run two browser clients through room setup, tank selection, synchronized movement, battle exit, shutdown and restart on the same isolated save. |
| `npm run test:unit` | Run the Phase 3B.0 tracked characterization tests: Python stdlib `unittest` under `tests/python/` then Node `node:test` under `tests/node/`. No dependencies are required. |

The commands use a SQLite backup, independent server state and separate profiles for automated browser clients. No package installation is needed. See [the Phase 1 report](PHASE_1_REPORT.md) for coverage.

## Runtime inspection and playtesting

Phase 2B commands consume and write only structured artifacts under `.artifacts/runs/<run-id>/`.

| Command | Purpose |
| --- | --- |
| `npm run scenario:list` | List the registered scenarios. |
| `npm run scenario:run -- movement-replication` | Run a real two-client movement flow with isolated state. Other registered IDs include `persistence-restart`, `assertion-negative` and `shutdown-negative`. |
| `npm run scenario:report -- <run-id>` | Read the machine-readable report for an existing run. |
| `npm run inspect:game -- <run-id>` | Read client/server snapshots captured for a run. |
| `npm run inspect:protocol -- <run-id>` | Read bounded, sanitized protocol events captured for a run. |
| `npm run playtest` | Run the core scenario set and preserve per-scenario evidence. |

Inspectors are read-only observations. Server snapshots are authoritative worker-owned views. Client snapshots distinguish predicted and observed fields when the client exposes them. A snapshot from one run cannot prove state in another run, and a server-only trace cannot prove browser transport delivery. Missing fields are reported as unsupported rather than inferred.

Protocol capture is disabled by default, enabled only for an explicitly owned local run, and limited to allowlisted movement events with bounded event count and artifact size. Payload bytes, credentials, cookies, tokens and raw authentication data are excluded. The bridge trace begins after frame validation and forwarding. Unknown messages are not decoded by the inspector.

Every scenario must report setup, action, assertions, evidence and cleanup. Required assertion failures return a non-zero exit code. Run folders may contain private logs, browser profiles, SQLite copies and admin keys. Keep them local and do not publish their contents. Persistent development sessions still require `npm run dev:stop`; scenario runs clean up their owned processes on success and failure.

`npm run dev:open` is an alias for `dev:editor` that describes the browser launch more directly. Both use an owned browser profile and wait for the login UI. To inspect server shutdown with clients at an earlier stage, set PowerShell environment variable `$env:BB_SMOKE_STOP_AT` to `lobby` or `room` before running `npm run dev:web:multiplayer`. The default `match` covers the full scenario. The runner requests shutdown through its child process pipe and checks exit plus release of both loopback ports. A forced fallback counts as a failed graceful shutdown.

On restart an unfinished shared match is marked `interrupted`. The existing recovery flow retains its arena checkpoint for diagnostics and returns its host to the lobby. The runner records the same match identity and checkpoint hash before and after restart in `restart.json`.

The packaged workflow targets Windows 10/11 x64 and ships CPython 3.13.15. No system Python, pip, Godot, or root Node toolchain is required to play. Keep `data/`, `runtime/`, `server/`, and `www/` beside `Choi_Ngay.bat`.

- Start normally: run `Choi_Ngay.bat` and wait for `SẴN SÀNG`.
- Validate packaged runtime/database without serving: `Choi_Ngay.bat --check`.
- Start without opening browser tabs: `Choi_Ngay.bat --no-browser`.
- Inspect supported server options: `runtime\python\python.exe -I -B -X utf8 server\app.py --help`.

For development, stop the server and copy the database to an isolated directory. Pass the copy using the launcher's `--database` option, along with separate `--state-dir` and `--admin-key` paths. The launcher sets `BB_DATABASE` itself. Keep keys, logs, SQLite WAL/SHM files, and runtime state private. See [environment](ENVIRONMENT.md) and [troubleshooting](TROUBLESHOOTING.md).

## Unit tests and run measurements

`npm run test:unit` runs the tracked Phase 3B.0/3B.1/3B.2/3B.3 characterization
suite: Python stdlib `unittest` (`tests/python/`) and the Node built-in runner
(`tests/node/`). The suite pins frame parsing and strict malformed-length parity,
combat packet bytes, storage guards, checkpoint accept/reject behavior, HTTP
asset/bind guards, auth KDF/provisioning/throttle behavior, worker call timeouts
and cancellation, lifecycle grace bounds, protocol inventory drift, browser frame
parsing and snapshot comparator semantics. It is deliberately bounded: see
`tests/README.md` for scope and limitations. No package installation or extra
dependency is needed. Python tests use the bundled runtime and temporary
databases only; they never open `data/bangbang.sqlite3`.

The Phase 3B.3 contract inventory is derived from source:
`npm run inventory:check` fails when dispatch, bridge allowlists, client
encoders/decoders or protocol-module constants drift from the committed
[`PROTOCOL_INVENTORY.json`](knowledge/protocol/PROTOCOL_INVENTORY.json);
`npm run inventory:write` rewrites it after review. Code generation is not
included. Tank registry parity across the server registries and the browser
`NATIVE_TANK_IDS` is checked by `npm run tank:check` (committed
`docs/knowledge/gameplay/TANK_REGISTRY.json`); a drift fails with missing IDs.
Client composition is guarded by `npm run client:check` (transport-chain depth,
`battle_view.js` size/methods, dual room-control families) against
`docs/knowledge/CLIENT_COMPOSITION.json`; the full HB-13 refactor remains
decision-gated. Persistence write behavior is measured (not changed) by
`npm run bench:persistence` → [`PERSISTENCE_MEASUREMENTS.md`](audits/PERSISTENCE_MEASUREMENTS.md).
Its JSON evidence is written under ignored `.artifacts/`.

Since Phase 3B.0 the runner's `report.json` uses additive schema version 2 fields:
`host` (CPU model/count, memory, process counts before/after), `server` (owned
server PID, peak working set and approximate cumulative user CPU), `timing`
(wall time) and `env` (ports, local-assets flag, Node/Python versions). The
values are best-effort OS probes and mean "not measured" when null; existing
`status`, `exitCode` and `checks` semantics are unchanged, and older reports
remain readable.

## Source workflow

For task-specific source discovery, see [the code map](knowledge/CODE_MAP.md). Repository skills are under `.agents/skills/`; capability prompts and scoring are in [the Phase 2A evaluation suite](evaluations/PHASE_2A_EVALUATION_SUITE.md).

Python server code lives in `server/`. Browser source lives under `www/html5/`. The root `package.json` maps npm commands to `dev/bootstrap.mjs` and declares zero dependencies.

A minimum tracked characterization suite now exists under `tests/` (Phase 3B.0,
`npm run test:unit`); it is intentionally narrow and is not general gameplay,
protocol, concurrency or persistence coverage. Add focused, isolated tests for
changed behavior and ensure test data cannot target the bundled save. Protocol
changes should cover packet encode/decode and both client/server handling;
persistence changes should use temporary databases; UI changes should be checked
in a browser. These are development requirements, not evidence that those checks
have already been run.

## Asset and browser constraints

Preserve exact bytes and directory structure for packed resources; some manifests verify hashes. `www/html5/` uses ES modules, WebGL with Canvas2D fallback, canvas input/rendering, and browser audio APIs. `crypto.subtle` and `crypto.randomUUID` mean ordinary HTTP on a LAN IP is not equivalent to localhost; consult the LAN section of `README.md` before changing bind or HTTPS behavior. Ruffle's vendored package includes MIT and Apache-2.0 license texts; the portable Python runtime includes `LICENSE.txt`.

## GitNexus navigation

The current local GitNexus index is useful for symbol context and call traces. Example: `npx gitnexus context BattleArena --file server/battle_runtime.py`. This audit's Windows environment could not load GitNexus FTS, so broad keyword queries were degraded; exact symbol navigation worked. The graph also reports truncated candidate flows and is not a complete test or architecture proof.
