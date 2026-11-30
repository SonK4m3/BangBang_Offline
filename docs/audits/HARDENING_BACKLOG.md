# Phase 3A — Prioritized Hardening Backlog (revision 2)

**Status:** revised after developer review on 2026-11-30. Audit output only — no
remediation is implemented or authorized. Phase 3B.0 implementation requires
explicit developer approval of `docs/plans/PHASE_3B_PLAN.md`.

**Inputs:** `docs/audits/ARCHITECTURE_AUDIT.md` (ARCH-01–20),
`docs/audits/TECHNICAL_DEBT.md` (DEBT-01–21),
`docs/audits/PERFORMANCE_BASELINE.md`, Lead cross-cutting findings CROSS-01–06
(`docs/plans/PHASE_3A_PLAN.md` §12), and the Phase 2C verification/classification
in `docs/plans/PHASE_3B_PLAN.md` §2.2.

## 0. Revision notes (2026-11-30)

1. **Fixed invalid backlog references.** Revision 1 cited a non-existent `HB-20`
   and pointed the documentation-drift row at the wrong item; the pointers now
   resolve to `HB-06` and `HB-18`.
2. **Corrected severity totals.** Revision 1 reported 18 items as "P1 6 / P2 9 /
   P3 3", but the rows contain seven P1 and eight P2 items. Revision 2 records
   **18 items = P1 7 (6 active + 1 deferred) / P2 8 / P3 3** and marks the deferred
   item explicitly.
3. **Revised sequencing** to the developer-requested waves: 3B.0 (baseline,
   minimum tests, measurement fields, docs), 3B.1 (security edge), 3B.2 (runtime
   robustness + lifecycle coverage), 3B.3 (incremental protocol inventory and
   measurement-first persistence). **HB-11 is deferred** as a proposed P1 deferral
   requiring developer approval.
4. **Phase 2C gap reclassified** after repository verification: missing Phase 2C
   implementation and missing Phase 2C documentation, with **no uncommitted or lost
   Phase 2C work found**; the underlying Phase 1/2A/2B capabilities are uncommitted
   but implemented (`docs/plans/PHASE_3B_PLAN.md` §2.2).
5. **Stale-documentation reconciliation is a 3B.0 task (HB-18),** not an audit
   claim: `docs/ROADMAP.md` and `docs/CURRENT_STATE.md` describe the committed
   `c1cf0f2b` baseline and do not reflect the uncommitted Phase 1/2B harness or the
   current phase status.

## 0.1 Reading the backlog

- **Wave** is the sequencing bucket: **3B.0** prerequisite/baseline, **3B.1**
  security edge, **3B.2** robustness/lifecycle, **3B.3** incremental
  structure/measurement, **Deferred** (requires developer approval), **3C** later
  extensibility/scale, **Keep** preserve.
- **Sev** is the severity recorded by the source audit: P0 blocks safe play/data;
  P1 high security/change-regression cost; P2 contained structure; P3 minor.
  Source severities are preserved; §2 explains constructs rated differently under
  different rubrics.
- **Effort** S (<1 day), M (1–3 days), L (4+ days) — estimates, not commitments.
- **Reg risk** low/med/high = expected blast radius, not current brokenness.
- **Close evidence** is the minimum proof expected before an item is called done.
- **No P0 finding was observed** by any workstream.

## 1. Summary

| Source | Findings | P0 | P1 | P2 | P3 |
| --- | --- | --- | --- | --- | --- |
| Architecture audit | 20 | 0 | 4 | 10 | 6 |
| Technical debt audit | 21 | 0 | 4 | 13 | 4 |
| Lead cross-cutting (CROSS-01–06) | 6 | 0 | 2 | 2 | 2 |

**Deduplicated backlog: 18 items — P1 7 (6 active + 1 deferred) / P2 8 / P3 3.**
Distribution: 3B.0 = 4, 3B.1 = 3, 3B.2 = 3 (incl. the HB-14 slice), 3B.3 = 2,
Deferred = 1 (HB-11), 3C = 5 items plus the HB-14 remainder.

## 2. Cross-document reconciliation

The audits used different severity rubrics. This table is the canonical decision
used by the backlog; it also records the revision-2 reference fixes.

| Construct | Sources | Source severities | Canonical decision | Rationale |
| --- | --- | --- | --- | --- |
| `sixcube_server._client_handler` monolith plus interleaved managed/solo authority | ARCH-01, ARCH-02, DEBT-05 | ARCH P1 ×2, DEBT P2 | **P1**, REFACTOR when conditions met (HB-11, deferred) | Architecture lens rates change-amplification; debt lens rates contained structure. Same code, same Phase 3B tax. |
| Protocol contract spread across dispatch, allowlists, validators, decoders, catalog | ARCH-03, ARCH-14, DEBT-10, DEBT-11, DEBT-20 | ARCH P1+P2, DEBT P2+P2+P3 | **P1** inventory/drift first (HB-07, 3B.3); parser policy in 3B.2 (HB-08) | Highest multi-site error surface; no schema registry or mismatch detection. |
| `app.py` HTTP edge and missing-asset fetch | ARCH-11, DEBT-01, DEBT-03, DEBT-09, DEBT-19 | ARCH P2, DEBT P1+P2+P1+P3 | **P1** security fixes in 3B.1 (HB-01, HB-02); structural seam later | Traversal/file write and TLS-off fetch are distinct P1 weaknesses; rest is edge hygiene. |
| Thread amplification / per-connection threads | ARCH-15, DEBT-15 | ARCH P3 (KEEP for loopback), DEBT P2 | **P2** lifecycle coverage in 3B.2 (HB-14 partial); scale work in 3C | Acceptable at local scale; a limit only under load/multi-process plans. |
| Dual checkpoint/world writers and schema lifecycle | ARCH-13, DEBT-14, PERF persistence risk | P2/P2 | **P2** measurement-first in 3B.3 (HB-09); DDL/migration ownership in 3C (HB-14 remainder) | Data-safety/write-amplification risk, not a current failure. |
| Documentation drift | ARCH-16, CROSS-03 | P3/P3 | **P3**, 3B.0 (HB-18) | Correct status/provenance; no functional change. |
| Phase 2C workflow gap | CROSS-01, Phase 2C review | P1 process | **P1 process**, part of 3B.0 hygiene (HB-06) and a developer decision | Verified as missing implementation + missing documentation; no uncommitted or lost 2C work (§0 note 4; PHASE_3B_PLAN §2.2). |

## 3. Backlog by wave

### 3.1 Wave 3B.0 — baseline, safety net, measurement, documentation

| ID | Sev | Item | Sources | Impact | Effort | Reg risk | Action | Close evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HB-06 | P2 | **Repository and evidence hygiene.** With developer approval, create a reviewable commit baseline for the uncommitted Phase 1/2A/2B work, adopt a branch/commit convention, keep `.artifacts/` ignored, and record the Phase 2C disposition. | CROSS-01/CROSS-04; PHASE_3B_PLAN §2.2 | Work becomes attributable and bisectable; phase decisions auditable. | S | low | IMPROVE | Developer-approved baseline commit(s) and tag; clean `git status` except ignored artifacts; handoff note listing commits/evidence. |
| HB-05 | P1 | **Minimum tracked characterization tests (3B.0 slice).** Tracked tests with existing dependencies (Python stdlib `unittest`, Node `node:test`): frame parsing, combat packet builders, storage guard/backup, checkpoint decode rejection, browser stream reassembly/comparator. Full-suite expansion stays later. | DEBT-04, CROSS-02, CROSS-05 | Safe change becomes possible; protocol/persistence edits get fast feedback. | M (3B.0 slice; L full) | low | IMPROVE | Minimum suite green on unchanged behavior; one-command runner; `.gitignore` no longer excludes `/tests/`; no new dependencies. |
| HB-10 | P2 | **Runtime measurement fields.** Add additive report metadata (host load, server RSS/CPU sampling, effective ports/env) to dev harness reports, schema-versioned and backward compatible; document the fields. | PERF §4, CROSS | Regressions become detectable on a loaded single host; measurement-first basis for HB-09. | S | low | IMPROVE | One doctor/build:web/verify/movement run set produces the new fields; consumers tolerate old reports; no gameplay/protocol change. |
| HB-18 | P3 | **Documentation and capability reconciliation.** Correct `docs/ROADMAP.md` phase status, `docs/CURRENT_STATE.md` committed-baseline vs worktree claims, and record Phase 2A review/Phase 2C gaps where future agents look. | ARCH-16, CROSS-03/05 | Navigation docs stop contradicting the repository. | S | low | IMPROVE | Docs re-checked against tree; status table matches Phase 1/2A/2B/2C/3A reality; no functional change. |

### 3.2 Wave 3B.1 — security edge

| ID | Sev | Item | Sources | Impact | Effort | Reg risk | Action | Close evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HB-01 | P1 | **Confine and harden the missing-asset fallback.** Reject `..`/absolute paths before joining to `WWW`, restore certificate/hostname verification, cap response size, bound JSON `Content-Length`, keep fetch disabled by default in development. | DEBT-09, DEBT-03, DEBT-19, ARCH-11 | Unauthenticated file create/overwrite and MITM-able asset bytes become impossible; edge input bounded. | S | low | REFACTOR (edge) | Traversal-normalization unit tests; TLS-verification config test; `build:web` + `verify` PASS. |
| HB-02 | P1 | **Make the loopback boundary explicit.** Direct `app.py`/`start_sixcube`/policy-server defaults must not bind all interfaces unless an explicit opt-in flag is set; validate and log the effective bind. | DEBT-01, ARCH-11 | Removes accidental LAN exposure from a direct run; packaged behavior unchanged. | S | low | IMPROVE | Startup bind tests; packaged gates PASS; README note. |
| HB-03 | P1 | **Authentication hardening and account policy.** Replace salted single SHA-256 with a KDF, remove/limit the `username "1"` short-password test path outside development, decide explicit provisioning policy (no silent auto-create), add login attempt delay/lockout. | DEBT-02 | Credential-compromise impact drops sharply; brute force slowed. | M | med | IMPROVE | KDF/login regression tests; developer-recorded policy decision; `verify` PASS. Product decision needed first. |

### 3.3 Wave 3B.2 — runtime robustness and lifecycle coverage

| ID | Sev | Item | Sources | Impact | Effort | Reg risk | Action | Close evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HB-04 | P1 | **Worker backpressure and failure semantics.** Bounded wait/timeout policy or watchdog for `_call`, surface queue-full input drops, define teardown/resync when a match tick/persist fails, prevent a slow DB commit from stalling every GATE thread; preserve commit-before-fanout and INV-04. | DEBT-12, DEBT-13, DEBT-14 | Local stalls become observable and bounded instead of silently hanging all players. | M | high | IMPROVE | Concurrency/error-path tests; `verify` + movement PASS; accepted-input ordering unchanged. Depends on HB-05 fixtures. |
| HB-08 | P2 | **Unify framing/parsing policy.** One documented frame limit and error policy for client, bridge and native parser; stop silent byte-dropping resynchronization; malformed/truncated-frame tests. | DEBT-11 | Consistent, testable handling of hostile/corrupted streams. | M | med | IMPROVE | Cross-parser boundary tests; valid-wire behavior unchanged; `verify` PASS. |
| HB-14 | P2 | **Recovery and lifecycle coverage (split across waves).** 3B.2 adds the mid-match disconnect/reconnect scenario and shared-worker error-recovery coverage needed to validate HB-04; the 3C remainder adds connection-cap/load behaviour, per-handler drain deadlines and broader reconnect/load scenarios. | DEBT-15/16, ARCH-15 | Untested lifecycle edges become covered before scale work. | M (split) | med | IMPROVE | 3B.2 slice: new scenario(s) PASS and negative variant fails correctly, H1 unchanged; 3C remainder: load notes + drain-deadline evidence. |

### 3.4 Wave 3B.3 — incremental protocol and measurement-first persistence

| ID | Sev | Item | Sources | Impact | Effort | Reg risk | Action | Close evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HB-07 | P1 | **Protocol contract inventory and drift detection first.** Produce a machine-readable inventory of message IDs, field layouts and role allowlists from current source, plus a parity check that fails when dispatch/bridge/validators/client decoders drift. Code generation is a later, separate decision. | ARCH-03, ARCH-14, DEBT-10/11/20 | Removes the silent multi-site drift class without forced generation. | M increments | high | IMPROVE | Inventory reviewed; parity check green on current protocol and failing on a seeded mismatch; both-endpoint codec tests; movement/verify PASS. |
| HB-09 | P2 | **Persistence measurement first.** Using HB-10 fields and checkpoint sizes, measure write amplification/commit cadence/WAL behavior before changing persistence; propose a bounded change only with before/after evidence. Schema-migration ownership stays in 3C (HB-14 remainder). | DEBT-14, ARCH-13, PERF §4 | Avoids unmeasured persistence surgery; measurement-first basis for any fix. | M | high | IMPROVE | Measured before/after report; restart/`same-save recovery` PASS if behavior changes; checkpoint size within proposed cap. |

### 3.5 Deferred — proposed P1 deferral requiring developer approval

| ID | Sev | Item | Sources | Conditions to un-defer | Action |
| --- | --- | --- | --- | --- | --- |
| HB-11 | P1 | **Sixcube handler seam and managed/solo authority separation.** Split transport/session/dispatch from legacy and managed match lifecycles; move checkpoint writers behind an owner interface; keep wire bytes identical. | ARCH-01/02, DEBT-05 | (a) characterization coverage exists for handler/checkpoint boundaries (HB-05 expanded); (b) a demonstrated feature-development need or concrete defect class; (c) developer approval of refactor scope. | REFACTOR (deferred) |

### 3.6 Wave 3C — later extensibility, scale and protocol decisions

| ID | Sev | Item | Sources | Impact | Effort | Reg risk | Action |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HB-12 | P2 | Unified gameplay registries (tank, mode/map) with parity checks. | ARCH-04/05/06/07 | New tank/mode becomes a small validated change. | M | high | IMPROVE |
| HB-13 | P2 | Client composition cleanup (9-layer connection chain, `BattleView` split, dual room protocols). | ARCH-08/09/10 | UI work stops colliding in god-objects. | L | high | REFACTOR |
| HB-15 | P2 | Lobby template robustness and client payload/caching strategy (2.25 GB payload, 255 MB catalogs, `TIME_WAIT` churn). | ARCH-12, DEBT-17, PERF anomalies | Payload/load become intentional budgets. | M–L | med | IMPROVE |
| HB-16 | P3 | Battle-frame timing metadata (tick/sequence/server time) — protocol change with compatibility/rollout plan. | DEBT-21 | Enables latency correlation; decision-gated. | M | high | IMPROVE (decision-gated) |
| HB-17 | P3 | Accepted local-only constraints recorded, not reworked (native token, cookie `Secure`, asset provenance). | DEBT-07/18, ARCH-15 | Avoids unnecessary rework; keeps decision record. | S | low | KEEP (record) |

## 4. Preserve (KEEP) — do not rework without new evidence

- **BattleService worker design:** single serialized worker, bounded command queue,
  commit-before-fanout, per-profile mailboxes with resync bound, `close(require_clean)`.
- **Bridge/session boundary:** cookie session, same-origin, role/message allowlists,
  payload-shape validation, 5 s session revalidation.
- **Persistence:** versioned data-only checkpoint codec, decode rejection, downtime
  rebasing, interrupted-match retirement.
- **Development isolation:** run-private SQLite backup copies, inspector guards,
  read-only integrity check, H1 negative tests.
- **Admin guard:** actual-peer loopback, Host/Origin/CSRF, preview/confirm receipts,
  key-file protections.
- **Existing harness:** `doctor`/`build:web`/`verify`/scenario runner remain the
  supported verification path; do not build a parallel harness.

## 5. Revised Phase 3B waves (summary; details in `PHASE_3B_PLAN.md`)

| Wave | Items | Goal | Gate to next wave |
| --- | --- | --- | --- |
| 3B.0 | HB-06, HB-05 (minimum), HB-10, HB-18 | Reviewable baseline, minimum tests, measurement fields, truthful docs | Baseline gates PASS; tests green; no production behavior change; developer approval to proceed. **Executed 2026-11-30**: commit `850c63ae`, tag `phase-3a-audit-baseline` pushed; see `docs/PHASE_3B_0_REPORT.md` |
| 3B.1 | HB-01, HB-02, HB-03 | Remove P1 security edge weaknesses | Security tests + `build:web`/`verify` PASS; product policy recorded. **Executed/committed 2026-11-30**: HB-01/02/03 implemented, commit `12d79ef4` pushed; see `docs/PHASE_3B_1_REPORT.md`. **Re-verified/reviewed 2026-11-30**: fresh doctor/build:web/verify PASS, independent review PASS WITH FINDINGS (`docs/audits/PHASE_3B_1_REVIEW.md`); two medium findings (encoded-path check, throttle race) and implementable low items fixed in commit `7caa5b4b` with tests (75 Python + 13 Node PASS, frozen-tree `doctor`/`build:web` PASS and `verify` PASS on retry); independent follow-up review **APPROVED WITH NOTES**; not pushed yet. Acceptance matrix: `docs/PHASE_3B_1_ACCEPTANCE.md` |
| 3B.2 | HB-04, HB-08, part HB-14 | Bounded worker/framing behavior; lifecycle coverage | New lifecycle scenario PASS; `verify`+movement PASS. **Executed/committed 2026-11-30**: HB-04/08 implemented, commit `b4af0b73` pushed; HB-14 covered by server-side grace/worker tests (browser reconnect scenario deferred); see `docs/PHASE_3B_2_REPORT.md` |
| 3B.3 | HB-07 (inventory/drift), HB-09 (measure-first) | Contract visibility, measured persistence | Inventory/parity evidence; measured before/after report. **Executed/committed 2026-11-30**: inventory + drift check PASS (seeded-drift tests), persistence measurements recorded, no persistence change; 69 unit tests PASS; fresh browser gates hit host-load timeouts while runtime code is unchanged (3B.2 PASS carried); commit `ba5891a7` pushed. See `docs/PHASE_3B_3_REPORT.md` |
| Deferred | HB-11 | Handler seam refactor only when conditions met | Developer approval + characterization coverage |
| 3C | HB-12, HB-13, HB-14 remainder, HB-15, HB-16, HB-17 | Extensibility and scale | Per-item close evidence. **3C.1 executed/committed 2026-11-30**: HB-12 tank parity guard PASS (91/91/91 + seeded-drift tests); HB-14 bounded handler drain + load notes; HB-15 payload/catalog budget measured; HB-17 accepted constraints recorded; 72 unit tests PASS; commit `17276e07` pushed. **3C.2 first increments committed (`d4b592a3`)**: HB-13 composition guard + refactor plan, HB-16 dev timing metadata + wire decision; full refactor/wire extension decision-gated. See `docs/PHASE_3C_REPORT.md` / `docs/PHASE_3C_2_REPORT.md` |

**Phase 3B overall exit (after 3B.3):** P1 items closed or explicitly waived;
tracked tests cover every touched boundary; `doctor`, `build:web`, `verify` and
movement-replication PASS within proposed performance envelopes; no
gameplay/wire/DB behavior change unless explicitly scoped; independent review
recorded. Rough effort ~10–18 developer-days (estimate only).

## 6. Phase 3C and non-goals

Phase 3C is not authorized by this backlog. Candidates: HB-12, HB-13, HB-14
remainder, HB-15, HB-16 (decision-gated), HB-17. **Not recommended:** engine
migration, SQLite replacement, wire-format replacement, gameplay rewrite, or
MCP/multi-agent harness expansion — no audit evidence supports those costs.

Phase 2C disposition is a developer decision: accept as process debt for now
(recommended; underlying Phase 1/2A/2B capabilities exist), scope a small
replacement inside 3C, or rebuild the full workflow. No Phase 2C work is part of
3B.0.

## 7. Tracking rules

- One backlog item per change; the implementation report links source finding IDs
  and close evidence.
- A P1 item cannot be closed without the close-evidence column and an independent
  check of the claimed result; "code written" is not closure.
- New findings discovered during Phase 3B are added here with the same schema
  before implementation.
- No commit/push or deployment is implied by this backlog; each requires the
  approval gate in `docs/plans/PHASE_3B_PLAN.md` §11.
