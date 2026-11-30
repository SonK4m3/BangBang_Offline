# Phase 2B independent technical review

**Review status: IN PROGRESS / BLOCKED on the live two-browser movement gate.**

This is an independent read-only review of the Phase 2B implementation. The
reviewer did not modify implementation files. The host was heavily loaded by
other Chromium runs, so the requested movement-replication and persistence
browser scenarios were deferred until the owner confirms that concurrent runs
have settled. The lightweight forced-shutdown negative and Web serving checks
were run independently with distinct port search starts.

## Independent execution

| Command | Result | Evidence |
| --- | --- | --- |
| `npm run scenario:list` | PASS | Registered `movement-replication`, `persistence-restart`, `assertion-negative`, `shutdown-negative`. |
| `BB_HTTP_START=24567 BB_NATIVE_START=52002 npm run scenario:run -- shutdown-negative` | PASS (expected negative) | Run `04121fb6-e875-423e-be8f-c4b84622b57f`; doctor, readiness and HTML hosting passed; forced termination produced `server graceful shutdown: FAIL`, exit 1, and cleanup PASS. |
| `BB_HTTP_START=24577 BB_NATIVE_START=52012 npm run build:web` | PASS | Run `546afa34-4fed-4853-8314-5fac23f5dc11`; Web MIME check, graceful drain, port release and cleanup passed. |

The negative result is not a graceful-shutdown pass: it confirms the runner
does not promote forced termination. Run folders are private and ignored; no
database, profile or key contents are reproduced here.

## Source review

The implementation is coherent with the Phase 2B plan: snapshots are requested
through the shared worker command queue; client prediction is separated from
observed/authoritative positions; protocol capture is opt-in, bounded and
metadata-only; the launcher rejects inspector mode against the bundled save or
default state directory; and cleanup failures propagate through the native
join and shared-worker close path. The protocol trace starts after bridge
validation and therefore cannot prove an unobserved browser hop. The report's
own limitation statement correctly says that capture clocks are independent
and that no end-to-end correlation ID exists.

No material source defect was confirmed in this pass. Remaining technical risk
is evidence risk: the positive movement assertion must be rerun and inspected
in one correlated run before the Phase 2B verdict can be PASS. Historical
artifacts listed in `docs/PHASE_2B_REPORT.md` are implementation-session
evidence, not a substitute for this independent replay.

## Acceptance matrix (canonical AC-2B-01–45)

The matrix below uses the canonical ledger in
`docs/plans/PHASE_2B_PLAN.md`. “BLOCKED” means the code or historical claim may
be plausible, but this independent review has not observed the required live
evidence yet.

| AC | Status | Independent basis |
| --- | --- | --- |
| AC-2B-01 | PASS | Existing runtime/runner audited; source and commands inspected. |
| AC-2B-02 | PASS | Instrumentation is opt-in; default path has no inspector/trace flags. |
| AC-2B-03 | PASS | Launcher rejects bundled DB/default state for inspector mode. |
| AC-2B-04 | PASS | No gameplay/protocol semantics change confirmed in source review. |
| AC-2B-05 | PASS | Versioned snapshot/event schemas are documented and implemented. |
| AC-2B-06 | BLOCKED | Client snapshot implementation reviewed; independent positive capture pending. |
| AC-2B-07 | PASS | Worker-owned authoritative snapshot implementation reviewed. |
| AC-2B-08 | PASS | Room/scene/map/actor correlation is explicit. |
| AC-2B-09 | BLOCKED | Position implementation reviewed; live client/server observation pending. |
| AC-2B-10 | PASS | Predicted, observed and authoritative state fields are distinct. |
| AC-2B-11 | PASS | Missing/unsupported state is represented explicitly. |
| AC-2B-12 | PASS | Source and capture-time metadata are included. |
| AC-2B-13 | PASS | Comparator handles identity, missing data and optional timing. |
| AC-2B-14 | PASS | Inspector output path and worker dispatch verified in source. |
| AC-2B-15 | BLOCKED | Positive inbound/outbound event capture pending live replay. |
| AC-2B-16 | PASS | Direction/source/transport fields are emitted. |
| AC-2B-17 | PASS | C501 schema and S1554/S1564 headers are allowlisted/verified. |
| AC-2B-18 | PASS | Unknown/invalid frames receive explicit decode statuses. |
| AC-2B-19 | BLOCKED | End-to-end movement trace pending independent positive run. |
| AC-2B-20 | PASS | Credentials/raw auth data are excluded. |
| AC-2B-21 | PASS | Event, buffer, match and actor bounds are implemented. |
| AC-2B-22 | PASS | Existing CDP/browser automation is reused. |
| AC-2B-23 | BLOCKED | Two-client independent replay pending settled host. |
| AC-2B-24 | BLOCKED | Real keyboard input not independently observed yet. |
| AC-2B-25 | PASS | Readiness uses observable UI/server conditions. |
| AC-2B-26 | PASS | Timeouts/failures are reported and affect exit status. |
| AC-2B-27 | PASS | Runner uses normal UI and authoritative worker path. |
| AC-2B-28 | PASS | Existing smoke path remains reusable. |
| AC-2B-29 | PASS | Four scenarios list and execute independently. |
| AC-2B-30 | PASS | Setup/action/assertion/cleanup lifecycle is explicit. |
| AC-2B-31 | BLOCKED | Positive real-input replication pending independent run. |
| AC-2B-32 | BLOCKED | Persistence/restart independent replay pending. |
| AC-2B-33 | PASS | False expectation scenario is wired to exit 1 on failed assertion. |
| AC-2B-34 | PASS | Cleanup runs after success and failure; negative run confirmed. |
| AC-2B-35 | PASS | Phase 1 protections and H1 failure propagation remain present. |
| AC-2B-36 | BLOCKED | Positive correlated artifact set pending independent run. |
| AC-2B-37 | PASS | CLI emits machine-readable JSON results. |
| AC-2B-38 | PASS | Reports distinguish PASS/FAIL/BLOCKED/SKIPPED semantics. |
| AC-2B-39 | PASS | Report/game/protocol retrieval is run-ID based and bounded. |
| AC-2B-40 | PASS | Skills reference the verified scenario/inspector capabilities. |
| AC-2B-41 | BLOCKED | Fresh-agent execution evidence is outside this review; replay pending. |
| AC-2B-42 | BLOCKED | Runtime regression measurement awaits positive run under settled load. |
| AC-2B-43 | PASS | Independent Web/cleanup check passed; full Phase 1 verify not rerun here. |
| AC-2B-44 | BLOCKED | Phase 2B report lacks its promised matrix/evidence section. |
| AC-2B-45 | BLOCKED | Independent review cannot approve before positive/restart evidence. |

## Provisional verdict

**CHANGES NOT REQUESTED; ACCEPTANCE BLOCKED.** The static design and negative
paths reviewed here are sound, and no confirmed implementation defect is being
reported. Phase 2B must not be marked complete until the owner runs the
settled-host positive movement flow, inspects its report/game/protocol artifacts
without mixing run IDs, and independently reruns the persistence/restart path.

## Reconciliation addendum (2026-11-29, Phase 2C review session)

The provisional verdict above is preserved. This addendum reconciles it with
evidence that now exists in the run store and with the new "Reconciled completion
evidence" section of `docs/PHASE_2B_REPORT.md`. It records status changes only; it
does not rewrite the original source review and does not by itself grant
acceptance (AC-2B-45 remains a developer verdict/waiver decision).

### Evidence used for reconciliation

| Evidence | Observed result |
| --- | --- |
| `ec0d7e44-9dd4-43c3-9a9e-1714e633052d` | `movement-replication` PASS, 71 s; before/after client+server snapshots, comparisons and protocol traces; host actor 1 `[516,372]`→`[564,372]`; `movement trace`, `worker movement`, `match movement` PASS. |
| `cde9ba75-bfaa-4934-90c6-d1eac2646bb4` | Independent full movement-replication PASS, 262 s, same check set. |
| `454ead7e-f774-4fcf-a1c3-9e74b0c12648` | Independent `verify` PASS, 76.7 s: two clients, movement, graceful shutdown, restart with `same-save recovery` PASS (unchanged checkpoint), cleanup. |
| `f3e0d494-c666-4c91-b4bc-9f2e642693b8`, `70bb1061-…` | Earlier `verify` PASS runs with `restart.json` evidence. |
| `9fd9f039-e9c1-4f43-8e8b-4fa0b962bda5` | `assertion-negative` expected PASS: exit 1, `controlled expectation` FAIL by design, all other checks PASS, cleanup PASS. |
| `04121fb6-…`, `a699daf9-…` | `shutdown-negative` expected PASS: forced termination recorded as `server graceful shutdown` FAIL, cleanup PASS. |
| `ec0d7e44-…` protocol artifacts | 252 browser / 242 server / 410 merged lines; C501/S1554/S1564 verified, unknown messages marked explicit; metadata-only. |
| `docs/PHASE_2B_REPORT.md` | Acceptance matrix and required evidence sections now present (AC-2B-44 basis). |

The earlier statement that the positive movement and persistence paths were
"deferred" is superseded by these runs. Note that `2539187a-…` is not valid
negative evidence: it failed on a snapshot-wait timeout before the controlled
expectation ran.

### Updated acceptance rows

Unchanged rows keep their original status; the rows below are superseded.

| AC | Before | Reconciled | Basis |
| --- | --- | --- | --- |
| AC-2B-06 | BLOCKED | PASS | Before/after client snapshots in `ec0d7e44-…/snapshots/`. |
| AC-2B-09 | BLOCKED | PASS | Positions observed for client and authoritative worker; host moved. |
| AC-2B-15 | BLOCKED | PASS | Protocol events captured on both directions. |
| AC-2B-19 | BLOCKED | PASS | Movement trace PASS plus trace/snapshot artifacts. |
| AC-2B-23 | BLOCKED | PASS | Two independent clients in movement/verify/negative runs. |
| AC-2B-24 | BLOCKED | PASS | Real keyboard input produced C501; `input` events recorded. |
| AC-2B-31 | BLOCKED | PASS | Real input plus worker/guest state evidence in PASS runs. |
| AC-2B-32 | BLOCKED | PASS | `verify` PASS with restart/same-save recovery (`f3e0d494-…`, `454ead7e-…`). |
| AC-2B-36 | BLOCKED | PASS | Run-ID-scoped snapshots, protocol, match and report artifacts. |
| AC-2B-42 | BLOCKED | PASS (limited) | No regression signal; default paths fast; same flow 71–262 s host-load variance; no controlled A/B benchmark. |
| AC-2B-43 | BLOCKED | PASS | `verify` PASS without weakened checks; H1 negative paths intact. |
| AC-2B-44 | BLOCKED | PASS | Report now contains the acceptance matrix and evidence. |
| AC-2B-41 | BLOCKED | WAIVED (developer 2026-11-29) | No fresh-agent execution evidence; explicitly waived by the developer. |
| AC-2B-45 | BLOCKED | PASS | Developer accepted Phase 2B on 2026-11-29 with AC-2B-41 waived. |

### Remaining conditions

1. **AC-2B-41 — fresh-agent execution evidence.** Not present. Resolve by running
   a scenario from a fresh agent session and retaining its transcript, or by an
   explicit developer waiver recorded against this review.
2. **AC-2B-45 — verdict.** The evidence basis is now complete for the managed
   scenario; the approval decision belongs to the developer. Record the verdict or
   waiver in this document or in the Phase 2B report before Phase 2C starts.
3. No source or runtime blocker remains from the original review. The documented
   limitations (independent clocks, no wire correlation ID, match-UUID fallback,
   host-load timing variance) are unchanged and must be carried into later phases.

### Recommendation

Accept Phase 2B with an explicit waiver of AC-2B-41, or commission the fresh-agent
validation before acceptance. Do not begin Phase 2C until the verdict or waiver is
recorded. This addendum supplies the evidence; it does not self-approve.

### Developer verdict (2026-11-29)

The developer accepted Phase 2B on 2026-11-29 and explicitly waived AC-2B-41
(fresh-agent execution evidence). AC-2B-45 is closed by that decision. Phase 2B is
ACCEPTED with the stated waiver and the limitations carried in
`docs/PHASE_2B_REPORT.md`. The provisional verdict above remains visible as
pre-reconciliation history.


