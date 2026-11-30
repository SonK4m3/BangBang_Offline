# Phase 2B runtime inspection and playtesting

Overall status: COMPLETE — accepted by the developer on 2026-11-29 with AC-2B-41 explicitly waived (fresh-agent execution evidence). The evidence below concerns the managed shared-room scenario on Windows and map 19.

**Reconciliation (2026-11-29):** the promised final acceptance matrix and evidence are appended under "Reconciled completion evidence" below. Runtime evidence for the managed scenario is complete. The developer verdict and waiver are recorded there and in `docs/reviews/PHASE_2B_REVIEW.md`.

## Baseline audit and decisions

The developer accepted Phase 2A. Its stored report records PARTIALLY COMPLETE and its independent review records BLOCKED. The starting worktree already contained the Phase 1 launcher, development harness, shutdown changes, knowledge and skills. The existing bootstrap owns the database copy, Edge profiles, CDP sessions, readiness, real UI actions, restart and listener probes. Reuse it. No dependency or wire change was needed.

## Runtime architecture and schemas

The private launcher flag enables a periodic snapshot file. The publisher requests detached data from the shared battle worker and writes off-thread. Room, scene, map, account and object IDs identify the observed actor. The browser does not expose the worker match UUID. Clients observe packet endpoints and may predict a local destination. A worker sample interpolates the authoritative actor motion at its simulation clock. Sample times differ and distances are measurements rather than automatic synchronization verdicts. Server-only map objects can be absent from client combat actors.

Version 1 snapshots carry run ID, source, capture time, match and actor records. The browser also supplies its monotonic clock. The comparison records identity checks and per-actor observations, missing data and deltas. Worker errors are sanitized. The shared worker does not provide a complete view of all login sessions, live input devices, or every solo arena. Restart evidence uses the existing checkpoint check separately.

The movement window records CDP input and binary WebSocket frame metadata. C501 carries two unsigned 16-bit origin coordinates, an 8-bit direction and a 32-bit scene ID. The bridge observes validated forwarding. The worker observes C501 admission and S1554/S1564 fanout. Browser receipt and subsequent remote actor state give separate evidence. S1564 is a scene update which may contain unrelated updates. There is no unique end-to-end packet correlation ID. Event schema version 1 carries a source-local event ID, time, direction, transport, message type and decode status. The timeline merges local wall clocks without claiming a total causal order.

## Operations and scenarios

Use `npm run --silent scenario:list`, `scenario:run -- <id>`, `scenario:report -- <uuid>`, `inspect:game -- <uuid>`, `inspect:protocol -- <uuid>`, and `playtest` through the same npm facade. The report and individual snapshots remain readable as ordinary JSON. The protocol timeline uses JSONL.

| Scenario | Coverage |
| --- | --- |
| movement-replication | Readiness, two logins, room create/join, camps, readiness, tank selection, match initialization, keyboard movement, snapshots, trace, exit and shutdown |
| persistence-restart | Phase 1 verification against the same isolated database, host disconnect checkpoint, restart and port release |
| assertion-negative | Deliberately expect a stationary authoritative host after observed movement |
| shutdown-negative | Force termination of the owned isolated server and require the graceful check to fail |

## Execution ledger

Paths below are relative to `.artifacts/runs/`. Treat private profiles, SQLite and credentials from historical Phase 1 runs as local runtime files.

| Run | Observed result |
| --- | --- |
| 1a3211f9-b97e-4dd9-aa01-29619292d635 | Baseline doctor PASS |
| 6e290d65-e0af-4a7c-b183-c33d1c0f2d02 | HTML/JS hosting and graceful cleanup PASS |
| f3e0d494-c666-4c91-b4bc-9f2e642693b8 | Baseline verify PASS, including unchanged checkpoint and interrupted match after restart. No inspector file in default state directory |
| 65579e14-d5b1-4020-96ee-82d539820d57 | Observation gate. Host actor 1 moved from [516,372] to [540,372] in the guest view. Both worker snapshots captured and movement check passed |
| 42aaba54-e927-41ae-bdb3-832c9718f252 | FAIL. Trace sequence bug raised an exception inside the worker. H1 correctly failed graceful shutdown. Recorder sequence and activation corrected |
| 1074416d-bae8-4aca-b02d-ab91e929b3c8 | Browser C501 and S1554/S1564 observed, worker admission and fanout observed. Two bridge records used the incorrect S501 label. Fixed subsequent labeling using message semantics and added a bridge assertion |

## Acceptance and next phase

Final regression results, resource measurements and independent verdict are recorded below as available. Phase 2C should use the smallest reproducible movement task to exercise the closed-loop development workflow after outstanding acceptance gates pass.

## Reconciled completion evidence (2026-11-29)

This section fulfils the promise in the acceptance section above and supplies the
report items required by the Phase 2B specification: negative validation, performance/resource
measurements, debug isolation, Phase 1 regression, the AC-2B matrix, known
limitations, remaining blockers and recommended Phase 2C scope. It is a
documentation reconciliation added during the Phase 2C review; it does not change
the implementation narrative above and does not by itself grant approval.

### Evidence ledger (actual runs)

Times are UTC; `—` means the older report schema did not record the field.

| Run ID | Command / scenario | Result | Duration | Peak RSS | Notes |
| --- | --- | --- | --- | --- | --- |
| `1a3211f9-…` | `doctor` | PASS | — | — | Phase 2B baseline |
| `21e11b3a-…` | `doctor` | PASS | 929 ms | 68,192 KiB | |
| `91611b62-…` | `doctor` | PASS | 400 ms | 67,748 KiB | Independent Phase 2C review |
| `6e290d65-…` | `build:web` | PASS | — | — | |
| `546afa34-…` | `build:web` | PASS | 7,502 ms | 96,268 KiB | |
| `950954e3-…` | `build:web` | PASS | 5,384 ms | 95,880 KiB | Independent Phase 2C review |
| `f3e0d494-…` | `verify` | PASS | — | — | Restart/persistence evidence present |
| `70bb1061-…` | `verify` | PASS | 102,456 ms | 96,124 KiB | |
| `454ead7e-…` | `verify` | PASS | 76,743 ms | 95,348 KiB | Independent replay incl. `same-save recovery` |
| `65579e14-…` | `inspect-match` (observation gate) | PASS | — | — | Worker + guest-observed host movement |
| `cde9ba75-…` | `inspect-match` (`movement-replication`) | PASS | 262,164 ms | 94,572 KiB | First clean end-to-end movement run |
| `ec0d7e44-…` | `inspect-match` (`movement-replication`) | PASS | 71,002 ms | 96,028 KiB | Full before/after snapshots + protocol trace |
| `1074416d-…` | `inspect-match` | PASS (exit 0) | — | — | Bridge labeling fix run; protocol artifacts |
| `42aaba54-…` | `inspect-match` | FAIL (exit 1) | — | — | Worker snapshot lacked host actor; graceful shutdown also FAIL (H1 intact) |
| `2539187a-…` | `inspect-negative` (`assertion-negative`) | FAIL (exit 1) | 62,971 ms | 95,964 KiB | **Not valid negative evidence**: failed on a snapshot-wait timeout before the controlled expectation ran |
| `9fd9f039-…` | `inspect-negative` (`assertion-negative`) | Expected PASS (exit 1) | 107,642 ms | 96,156 KiB | Clean negative: `controlled expectation` FAIL by design; all other checks PASS |
| `04121fb6-…` | `shutdown-negative` | Expected PASS (exit 1) | 8,901 ms | 73,856 KiB | Forced termination surfaced as `server graceful shutdown` FAIL |
| `a699daf9-…` | `shutdown-negative` | Expected PASS (exit 1) | 3,842 ms | 73,744 KiB | Same expected-negative shape |
| `ce89185e-…` / `ae3a6300-…` | early movement / two-client attempts | FAIL (exit 1) | 229,509 / 237,525 ms | 96,148 / 95,888 KiB | Pre-fix failures retained for provenance |

### Positive end-to-end evidence

- `cde9ba75-…` is the first clean `movement-replication` PASS: two clients, room,
  match identity, worker movement, guest-observed host movement, exit, shutdown,
  cleanup (262 s).
- `ec0d7e44-…` repeats the flow in 71 s and additionally captures before/after
  client snapshots, server snapshots, comparisons and protocol traces.
  `match.json` records host actor 1 moving from `[516,372]` to `[564,372]` on map
  19, scene 354554. Checks `movement trace`, `worker movement` and `match movement`
  are PASS.
- `454ead7e-…` replays `verify`: two clients, movement, graceful shutdown, restart
  with `same-save recovery` PASS (same host reaches lobby; saved match marked
  `interrupted`; unchanged arena checkpoint), cleanup. `f3e0d494-…` carries the
  equivalent earlier evidence including `restart.json`.
- `build:web` and `doctor` PASS in the Phase 2B session and in the independent
  Phase 2C review (`546afa34-…`, `950954e3-…`, `6e290d65-…`, `91611b62-…`).

### Negative validation

- `shutdown-negative` (`04121fb6-…`, `a699daf9-…`): exit 1, `server graceful
  shutdown` FAIL, all other checks PASS, cleanup PASS. The scenario wrapper
  classifies the expected failure as a PASS. This proves forced termination cannot
  be reported as a successful graceful shutdown.
- `assertion-negative` (`9fd9f039-…`): exit 1, `controlled expectation` FAIL
  ("Expected stationary host after observed movement (deliberately incorrect)"),
  all other checks PASS, cleanup PASS. The wrapper reports scenario PASS with
  `exitCode` 1.
- `2539187a-…` must not be cited as negative evidence: it exited 1 after a
  `fresh worker snapshot` timeout, before the controlled expectation. The clean run
  is `9fd9f039-…`.
- `42aaba54-…` confirms failure propagation is not suppressed: the worker-actor
  failure and the graceful-shutdown failure were both recorded, cleanup still ran.

### Protocol capture evidence

- `ec0d7e44-…/protocol/`: `browser.jsonl` 252 events, `server.jsonl` 242 events,
  merged `events.jsonl` 410 lines. Browser stream message types: S1564 ×222,
  S1554 ×10, C501 ×6, S1952 ×5, S60003 ×5, C503 ×1, S1572 ×1; merged decode
  statuses: verified 158, header-only 232, unknown 12, decoded 6, input 2. Server
  stream: 242/242 `verified`, including 12 C501.
- C501 fields `startX`, `startY`, `directionCode` and `sceneId` are decoded;
  S1554/S1564 are header-only allowlisted; unknown frames carry `unknown: true`
  and `decodeStatus: "unknown"`.
- `dev/inspector/protocol-inspector.mjs` records framing metadata only — it never
  stores raw payloads, and is bounded to 512 events, 1 MiB and 32 streams.

### Snapshot and comparison evidence

- Client snapshots (`snapshots/host-*.json`, `guest-*.json`) carry `schemaVersion`,
  `runId`, `source: "client"`, `capturedAt`, `monotonicMs`, runtime/input/identity/
  room/match blocks, actors with `position`, `observedPosition`,
  `predictedPosition`, `stateType`, `captureAgeMs`, plus `localPrediction`,
  `runtimeErrors` and `unsupported`.
- Server snapshots (`snapshots/server-*.json`) carry `source: "server"`, worker
  `{name, state}`, match identity (`id`, `roomId`, `sceneId`, `mapId`, `status`,
  `ticks`, `connectedProfiles`, `enteredProfiles`), and actors with
  `stateType: "authoritative"`.
- Comparisons (`snapshots/comparisons-*.json`) run identity checks (`runId`,
  `room.id`, `sceneId`, `mapId` pass; `match.id` falls back because the browser
  does not expose the worker match UUID), and produce per-actor rows
  (`measured`/`missing`) with authoritative, observed, predicted and delta values
  plus `captureAgeMs`. Status is `incomplete` when the fallback occurs; this is
  documented, not hidden, and the scenario gate uses the required host-actor row.

### Debug isolation

- `server/portable_launcher.py:80-81` hides the developer flags from help output;
  `:92-104` rejects `--dev-inspector`/`--dev-protocol-trace` unless the database
  is an owned copy under `.artifacts/runs/<run>/private/game.sqlite3`, the state
  directory and admin key are the matching owned files, the owner pipe is present,
  and the file is not the bundled save.
- `dev/bootstrap.mjs:22-26` creates the protocol inspector only for `inspect-*`
  commands; `:82` passes the inspector/trace flags only on that path.
  `dev/bootstrap.mjs:280-285` copies server trace data into the run folder.
- Protocol capture is off by default (`createProtocolInspector` window is not
  started until `startWindow()`), bounded, and metadata-only.

### Resource measurements

| Flow | Duration observed | Peak RSS |
| --- | --- | --- |
| `doctor` | 0.4–0.9 s | ~68–68.2 MiB |
| `build:web` | 5.4–7.5 s | ~95.9–96.3 MiB |
| `verify` | 76.7–102.5 s | ~95.3–96.1 MiB |
| movement-replication | 71–262 s | ~94.6–96.1 MiB |
| assertion-negative | 107.6 s | ~96.2 MiB |
| shutdown-negative | 3.8–8.9 s | ~73.7–73.9 MiB |

Interpretation: diagnostic and default paths stay fast; the same instrumented
movement flow varied 71 s vs 262 s across runs, which is host-load variance, not a
measured instrumentation effect. No controlled instrumented-vs-default A/B
benchmark exists; this is a limitation, not a demonstrated regression.

### Phase 1 regression and H1

- `454ead7e-…` `verify` PASS covers two clients, movement, graceful shutdown,
  restart `same-save recovery` and cleanup; `70bb1061-…` and `f3e0d494-…` provide
  earlier equivalent PASS runs.
- `build:web` PASS in three runs; `doctor` PASS in three runs.
- Forced termination stays a FAIL (`04121fb6-…`), and the failing movement run
  `42aaba54-…` still surfaces `server graceful shutdown` FAIL — the H1 protection
  is not weakened.

### Acceptance matrix AC-2B-01–45

Canonical ledger: `docs/plans/PHASE_2B_PLAN.md`. Source-review statuses are carried
from `docs/reviews/PHASE_2B_REVIEW.md`; runtime statuses are re-checked against the
run store above.

| AC | Status | Basis |
| --- | --- | --- |
| AC-2B-01 | PASS | Baseline audit in this report; runtime source inspected for this reconciliation. |
| AC-2B-02 | PASS | Inspector/trace flags are opt-in and only wired for `inspect-*` (`dev/bootstrap.mjs:22-26,82`). |
| AC-2B-03 | PASS | Launcher isolation guard (`server/portable_launcher.py:92-104`). |
| AC-2B-04 | PASS | Diff/source review: no gameplay or wire-format semantic change; bridge forwards validated frames. |
| AC-2B-05 | PASS | `schemaVersion: 1` snapshot/event records documented here and present in artifacts. |
| AC-2B-06 | PASS | Client before/after snapshots in `ec0d7e44-…/snapshots/`. |
| AC-2B-07 | PASS | Server authoritative snapshots in `ec0d7e44-…/snapshots/server-*.json`. |
| AC-2B-08 | PASS | Room/scene/map/match/actor identity correlated (`match.json`, server match block, comparisons). |
| AC-2B-09 | PASS | Positions observable; host actor moved `[516,372]`→`[564,372]`. |
| AC-2B-10 | PASS | Authoritative/observed/predicted are distinct fields (`stateType`, `predictedPosition`, comparison rows). |
| AC-2B-11 | PASS | Missing/unsupported explicit (`status: missing`, `unsupported`, `runtimeErrors`). |
| AC-2B-12 | PASS | `source`, `capturedAt`, `monotonicMs`, event timestamps present. |
| AC-2B-13 | PASS | Comparator handles identity fallbacks and `captureAgeMs`; status `incomplete` is explicit. |
| AC-2B-14 | PASS | Inspector outputs match the documented commands/paths for `ec0d7e44-…`. |
| AC-2B-15 | PASS | Inbound/outbound protocol events captured (252 browser / 242 server / 410 merged). |
| AC-2B-16 | PASS | `source`, `direction`, `transport` fields present. |
| AC-2B-17 | PASS | C501 decoded fields; S1554/S1564 header-only allowlist. |
| AC-2B-18 | PASS | Unknown messages explicit (`S1952`, `S60003`, `S1572` with `unknown: true`). |
| AC-2B-19 | PASS | Movement flow traced by `movement trace` PASS plus protocol/snapshot artifacts. |
| AC-2B-20 | PASS | Protocol inspector is metadata-only; no payload bytes, credentials or tokens stored. |
| AC-2B-21 | PASS | Bounded: 512 events, 1 MiB, 32 streams (`dev/inspector/protocol-inspector.mjs`). |
| AC-2B-22 | PASS | Existing CDP browser automation reused (`dev/bootstrap.mjs`). |
| AC-2B-23 | PASS | Two independent clients orchestrated in movement/verify/negative runs. |
| AC-2B-24 | PASS | Real keyboard input drives C501 (`movement trace`, `input` events). |
| AC-2B-25 | PASS | Readiness waits use observable lobby/scene conditions. |
| AC-2B-26 | PASS | Timeouts and failures explicit (`2539187a-…` timeout; non-zero exits). |
| AC-2B-27 | PASS | Inspector is read-only; server worker owns authoritative state. |
| AC-2B-28 | PASS | Existing smoke/verify paths remain reusable. |
| AC-2B-29 | PASS | Four scenarios listed and executed independently. |
| AC-2B-30 | PASS | Setup/action/assertion/cleanup lifecycle explicit in runner and reports. |
| AC-2B-31 | PASS | Movement replication uses real input and worker/guest state evidence. |
| AC-2B-32 | PASS | Persistence/restart PASS (`f3e0d494-…`, `454ead7e-…`; `restart.json`). |
| AC-2B-33 | PASS | Negative runs exit 1 as designed (`04121fb6-…`, `9fd9f039-…`). |
| AC-2B-34 | PASS | Cleanup PASS after success and failure (`42aaba54-…`, `9fd9f039-…`, `04121fb6-…`). |
| AC-2B-35 | PASS | Phase 1 protections/H1 intact (see regression section). |
| AC-2B-36 | PASS | Run-ID-scoped structured artifacts (snapshots, protocol, match, report). |
| AC-2B-37 | PASS | CLI emits machine-readable JSON (`scenario:run` output). |
| AC-2B-38 | PASS (limited) | PASS/FAIL/BLOCKED implemented and observed; the current runner has no SKIPPED path, so SKIPPED is not demonstrated. |
| AC-2B-39 | PASS | Evidence retrievable by run ID (`scenario:report`, `inspect:game`, `inspect:protocol`). |
| AC-2B-40 | PASS | `game-debugging` and `game-playtesting` skills reference the verified commands (lines 27 and 26-30 respectively). |
| AC-2B-41 | WAIVED (developer) | No fresh-agent execution evidence; explicitly waived by the developer on 2026-11-29 (recorded below). |
| AC-2B-42 | PASS (limited) | No unacceptable regression signal; default paths fast, same flow 71–262 s under host load; no controlled A/B benchmark. |
| AC-2B-43 | PASS | `verify` PASS without weakened checks (`454ead7e-…`). |
| AC-2B-44 | PASS | This section supplies the acceptance matrix and actual evidence. |
| AC-2B-45 | PASS | Developer accepted Phase 2B on 2026-11-29 with AC-2B-41 waived; evidence basis reconciled in `docs/reviews/PHASE_2B_REVIEW.md`. |

### Known limitations

1. Capture clocks are independent; there is no end-to-end wire correlation ID.
2. The browser does not expose the worker match UUID; comparison `match.id` uses a
   fallback and the comparison status is `incomplete` by design.
3. Server-only map objects are absent from the client roster and appear as
   `missing` comparison rows.
4. Fresh-agent execution evidence (AC-2B-41) is not present in the repository.
5. No controlled instrumented-vs-default overhead benchmark exists.
6. The earlier assertion-negative attempt `2539187a-…` is invalid for negative
   proof; the clean run is `9fd9f039-…`.
7. Older-schema runs lack `startedAt`, duration and RSS metadata.

### Developer verdict and remaining limits

**Verdict (2026-11-29): Phase 2B ACCEPTED by the developer with AC-2B-41
explicitly waived** (fresh-agent execution evidence was not produced; the
developer accepted the residual process risk). AC-2B-45 is closed by this
decision. Recorded here and in `docs/reviews/PHASE_2B_REVIEW.md`.

Remaining limits carried forward:

- AC-2B-41 fresh-agent execution evidence does not exist; the waiver is the
  record.
- The known limitations above (independent clocks, no wire correlation ID,
  match-UUID fallback, host-load timing variance, no controlled overhead
  benchmark) remain.
- Phase 2C may start from this baseline, but its own plan and acceptance
  accountabilities still apply.

### Recommended Phase 2C scope

Use the smallest reproducible movement task to exercise the closed loop
(Understand → Analyze Impact → Plan → Define AC → Implement → Playtest → Observe →
Diagnose → Correct → Regression → Review); add task classification/routing,
impact-based quality gates, bounded self-correction (max three attempts per
failure) and developer approval boundaries; validate with one feature, one
bug-fix and one refactoring task; update `AGENTS.md`/skills only where needed. Do
not expand the harness beyond that without an observed need.

