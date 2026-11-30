# Phase 3A — Architecture and Technical Audit Plan

**Status: COMPLETE — audit delivered 2026-11-29** (audit window 22:15–22:40
Asia/Saigon; no remediation performed).
**Baseline revision:** `c1cf0f2b` (`main`) plus the uncommitted Phase 1/2B worktree
(7 modified tracked files, 48 untracked paths at start).
**Nature:** read-only audit. No production code changes, no remediation, no
Phase 3B work without developer approval.
**Revision 2026-11-30:** developer review remediation applied — backlog revision 2
(ID/severity fixes, revised 3B sequencing, HB-11 deferral), Phase 2C gap
reclassified after repository verification, and `docs/plans/PHASE_3B_PLAN.md`
(DRAFT) supersedes §10 for Phase 3B. No production code or commit was made.

## 1. Purpose and scope

Determine whether the current BangBang codebase is ready for long-term
multiplayer game development, using the knowledge, skills, runtime inspectors and
playtesting framework established in Phase 1/2B. The audit must support findings
with current source and runtime evidence, separate observed problems from
hypothetical risks, classify findings P0–P3, estimate impact/effort/regression
risk, and recommend KEEP / IMPROVE / REFACTOR / REPLACE per component.

Audit scope (from the Phase 3A request):

1. Client and server architecture.
2. Module boundaries, coupling and cohesion.
3. Gameplay extensibility.
4. Authoritative state ownership.
5. Multiplayer synchronization.
6. Protocol maintainability.
7. Concurrency and worker lifecycle.
8. Persistence and recovery.
9. Performance and resource usage.
10. Security and input validation.
11. Test coverage.
12. Technical debt.

Non-goals: implementing remediation, modifying production code, redesigning the
architecture, changing gameplay behavior, adding dependencies, committing or
pushing, or starting Phase 3B.

## 2. Completion verification of previous phases (required before starting)

Read-only verification performed before this audit; the audit re-checks claims
against source instead of inheriting them.

| Phase | Recorded status | Evidence | Consequence for Phase 3A |
| --- | --- | --- | --- |
| Phase 1 (environment and stabilisation) | **COMPLETE**, independent review **APPROVED** for the Python/HTML5 scope | `docs/PHASE_1_REPORT.md:3`, `docs/PHASE_1_1_STABILIZATION.md:3`, `docs/reviews/PHASE_1_INDEPENDENT_REVIEW.md:3`; run IDs in `PHASE_1_1_STABILIZATION.md` | The two-client movement, shutdown/restart, persistence and cleanup baseline is usable evidence. |
| Phase 2A (knowledge and skills) | **PARTIALLY COMPLETE**; the independent review was never issued (BLOCKED); blind evaluation evidence judged insufficient | `docs/PHASE_2A_REPORT.md:3`, `docs/reviews/PHASE_2A_REVIEW.md:3`, `docs/evaluations/PHASE_2A_EVALUATION_RESULTS.md:3` | Knowledge docs and 7 skills exist but are not independently validated. Treat them as navigation aids; verify every claim in source. |
| Phase 2B (runtime inspection and playtesting) | **ACCEPTED** by the developer on 2026-11-29 with **AC-2B-41 explicitly waived** (fresh-agent execution evidence) | `docs/PHASE_2B_REPORT.md:3`, "Reconciled completion evidence" section; `docs/reviews/PHASE_2B_REVIEW.md` reconciliation addendum and developer verdict; runs `ec0d7e44…`, `cde9ba75…`, `454ead7e…`, `9fd9f039…`, `04121fb6…` | Runtime inspection, scenario runner, negative validation and persistence/restart evidence are usable for this audit. |
| Phase 2C (autonomous development workflow) | **NOT COMPLETE**: no implementation artefacts and no plan/report documentation; independent review verdict **BLOCKED**; no uncommitted or lost 2C work found | `docs/reviews/PHASE_2C_REVIEW.md`; verification in `docs/plans/PHASE_3B_PLAN.md` §2.2 (no `PHASE_2C_PLAN.md`, no report, no workflow/gates/templates, no validation tasks) | Phase 3A runs without the Phase 2C workflow/quality gates/self-correction/approval-boundary artefacts. Do not claim or rely on Phase 2C capabilities; record the gap as process debt in the backlog. |
| Environment | Working tree dirty by design; Node/npm and bundled Python available; Edge available; no tracked general test suite | `git status`, `npm run doctor`, docs/DEVELOPMENT.md | Runtime measurements are single-host and host-load sensitive; test coverage must be assessed honestly. |

**Readiness verdict: CONDITIONAL PROCEED.** The audit is safe and useful because
it is read-only and Phase 1/Phase 2B evidence exists, but two prerequisite gaps
must be carried explicitly: Phase 2A was never independently reviewed, and Phase
2C has missing implementation and missing documentation (no uncommitted 2C work
found). The developer initiated Phase 3A with those gaps known; no remediation is
performed here.

## 3. Workstreams, owners and write scopes

| Workstream | Owner | Deliverable (write scope) | Coverage |
| --- | --- | --- | --- |
| W1 Architecture audit | `architecture-auditor` (teammate, task-1) | `docs/audits/ARCHITECTURE_AUDIT.md` | Areas 1–4, 8 (architecture, boundaries/coupling, extensibility, state ownership, persistence/recovery) |
| W2 Debt/risk audit | `debt-auditor` (teammate, task-2) | `docs/audits/TECHNICAL_DEBT.md` | Areas 5–7, 10–12 (synchronization, protocol, concurrency, security, tests, debt) |
| W3 Performance baseline | `perf-auditor` (teammate, task-3) | `docs/audits/PERFORMANCE_BASELINE.md` | Area 9 (performance and resource usage, measured baselines) |
| W4 Integration | Lead | `docs/plans/PHASE_3A_PLAN.md`, `docs/audits/HARDENING_BACKLOG.md` | Readiness, method, backlog, Phase 3B/3C scope, cross-document consistency, acceptance |

Write scopes are disjoint per file. The Lead may edit audit documents after their
owners complete them for consistency and cross-references; substantive findings
remain attributed to the workstream. No teammate may edit production source.

## 4. Method and evidence rules

- **Source first.** Cite repository-relative paths plus symbols (and stable line
  numbers where useful). Re-check prior-phase documentation claims instead of
  copying them.
- **Runtime evidence.** Use existing `.artifacts/runs/<run-id>/` reports, logs and
  snapshots, documented Phase 1/2B runs, and the bounded Phase 3A baseline runs.
  Never invent a measurement or claim a run that does not exist.
- **Observed vs hypothetical.** Facts backed by source or artefacts are OBSERVED;
  risks extrapolated from them are HYPOTHETICAL and labelled as such.
- **Root cause** is stated only where source/runtime evidence supports it;
  otherwise the finding records a symptom and an uncertainty.
- **Severity.** P0 = correctness/security/data-loss or invariant violation that
  blocks safe development; P1 = high impact or high regression risk in the next
  phase; P2 = medium; P3 = low/cleanup/maintainability.
- **Each finding** carries ID, evidence, impact, implementation effort (S/M/L),
  regression risk (low/medium/high), and component recommendation
  KEEP/IMPROVE/REFACTOR/REPLACE.
- **Safety.** No production edits; never open the bundled save
  (`data/bangbang.sqlite3`); runtime runs use isolated `.artifacts/runs/` state;
  no secrets in documents; no commit/push.
- **No speculative redesign.** Recommendations are scoped to observed evidence.

## 5. Deliverables and coverage map

| Deliverable | Content |
| --- | --- |
| `docs/plans/PHASE_3A_PLAN.md` | This plan: readiness, scope, method, ownership, acceptance, risks, next-phase recommendation |
| `docs/audits/ARCHITECTURE_AUDIT.md` | Architecture, module boundaries/coupling/cohesion, extensibility, state ownership, persistence/recovery |
| `docs/audits/TECHNICAL_DEBT.md` | Sync, protocol, concurrency, security/validation, test coverage, debt register |
| `docs/audits/PERFORMANCE_BASELINE.md` | Measured baselines, resource usage, hot paths, proposed regression thresholds |
| `docs/audits/HARDENING_BACKLOG.md` | Cross-workstream prioritized backlog (P0–P3) with effort, regression risk and phase mapping |
| Recommended Phase 3B and Phase 3C scope | Section 10 of this plan, derived from the backlog |

## 6. Sequence and milestones

1. **M0 — readiness verified** (this section, complete before workstreams start).
2. **M1 — workstreams run** (W1/W2/W3 in parallel; W3 is the only workstream that
   runs browser scenarios, sequentially and on isolated ports).
3. **M2 — drafts complete** (each owner reports findings by severity and
   recommendations).
4. **M3 — integration** (Lead cross-checks source references and severities,
   reconciles duplicates, writes the prioritized backlog and Phase 3B/3C scope).
5. **M4 — acceptance** (deliverables exist, coverage matrix satisfied, no
   production changes, claims evidence-linked; final report to developer).

## 7. Codebase scale baseline (for audit judgement)

Measured 2026-11-29 from the current worktree (line counts from `Get-Content`
arrays, blank lines included):

- Server: 237 Python files, 56,513 lines. Largest integration modules:
  `server/sixcube_server.py` 1,958 lines / 47 module-level defs;
  `server/battle_runtime.py` 1,779; `server/multiplayer_battle.py` 1,051 / 66
  defs; `server/multiplayer_rooms.py` 1,035; `server/html5_bridge.py` 763;
  `server/multiplayer_gate.py` 710; `server/battle_persistence.py` 474;
  `server/app.py` 422 / 19 defs and 8 route branches; `server/battle_map.py` 311;
  `server/storage.py` 159; `server/auth_store.py` 97;
  `server/combat_protocol.py` 103. `sixcube_server.py` contains ~39 raw
  message-id comparisons, a coupling signal for the dispatch review.
- Gameplay fan-out: 93 `server/*_actions.py` tank-ability modules; 8 mode/rules
  modules (`base_mode`, `pk_rules`, `pve_rules`, `escort_mode`, `death_mode`,
  `world_boss_mode`, `occupy_rules`, `borrowed_e_rules`).
- Client: 175 top-level JavaScript modules, 30,112 lines (vendored Ruffle
  excluded). Largest: `battle_view.js` 1,263; `combat_state.js` 1,148;
  `battle_input.js` 649; `net.js` 369; `app.js` 311.
- Documentation: 33 Markdown files under `docs/`; no tracked test-like files
  detected by filename patterns; runtime evidence under `.artifacts/runs/`
  (Phase 1 + Phase 2B scenarios).

These numbers are context, not conclusions: they motivate the coupling/cohesion
analysis in W1 and the hot-path analysis in W3.

## 8. Acceptance criteria for Phase 3A

- **AC-3A-01** Previous-phase completion verified and gaps recorded (§2).
- **AC-3A-02** Plan defines scope, method, ownership and write scopes (§1–§4).
- **AC-3A-03** `ARCHITECTURE_AUDIT.md` covers its five areas with ≥10 findings,
  source references, P0–P3 severity, effort/risk and KEEP/IMPROVE/REFACTOR/REPLACE.
- **AC-3A-04** `TECHNICAL_DEBT.md` covers its six areas, includes the re-verified
  debt register and confirmed-vs-unverified labels.
- **AC-3A-05** `PERFORMANCE_BASELINE.md` contains measured runs with IDs,
  durations/RSS, host-load caveats, hot-path references and proposed thresholds.
- **AC-3A-06** `HARDENING_BACKLOG.md` prioritizes all cross-workstream findings by
  P0–P3 with impact, effort, regression risk and target phase.
- **AC-3A-07** Phase 3B and Phase 3C scope is recommended from the evidence; no
  speculative redesign.
- **AC-3A-08** No production code was modified; no commit/push; bundled save
  untouched; no secrets included.
- **AC-3A-09** Claims are evidence-linked; observed and hypothetical findings are
  separated; no fabricated runtime evidence.
- **AC-3A-10** Deliverables are internally consistent (severities, counts,
  references do not contradict across documents); Lead review recorded.
- **AC-3A-11** Verification tooling remains usable (baseline checks pass; any
  measurement anomaly explained).
- **AC-3A-12** Phase stops before Phase 3B remediation pending developer approval.

## 9. Risks and limitations

- **Phase 2C absent.** No development workflow, quality-gate matrix, bounded
  self-correction or approval-boundary artefacts exist; the audit cannot validate
  them and must not imply they were used.
- **Phase 2A review gap.** Knowledge documents and skills are not independently
  validated; every relied-upon claim is re-checked against source.
- **No tracked automated test suite.** Coverage assessment is necessarily
  qualitative; runtime coverage is bounded to the managed two-client scenario.
- **Single host, loaded machine.** Timing measurements vary (the same movement
  flow has ranged 71–262 s); performance conclusions are envelopes, not precise
  benchmarks. No CPU profiling is available in this pass.
- **Legacy breadth.** 93 action modules, 8 mode modules and 175 client modules
  cannot all be read line-by-line; the audit samples by ownership and risk and
  labels untouched areas as unknowns.
- **Documentation drift.** `docs/ROADMAP.md` and `docs/CURRENT_STATE.md` contain
  stale phase/state claims (Phase 2A/2B era); the audit flags drift rather than
  treating those docs as current truth.
- **No remediation.** P0/P1 findings discovered here are reported; fixes require
  explicit developer approval and a separate Phase 3B plan.

## 10. Recommended Phase 3B and Phase 3C scope

Revised 2026-11-30 per developer review. The authoritative Phase 3B sequencing,
3B.0 scope, Git baseline proposal, test inventory and verification plan are in
`docs/plans/PHASE_3B_PLAN.md`. Summary:

- **3B.0** — baseline commit strategy, minimum tracked characterization tests,
  runtime measurement fields, documentation reconciliation (HB-06, HB-05-min,
  HB-10, HB-18).
- **3B.1** — security edge: asset fallback/path/TLS, bind boundary, auth policy
  (HB-01, HB-02, HB-03).
- **3B.2** — runtime robustness: worker backpressure, unified framing, lifecycle
  coverage slice (HB-04, HB-08, HB-14 slice).
- **3B.3** — protocol inventory/drift detection first, measurement-first
  persistence (HB-07, HB-09).
- **Deferred** — HB-11 handler seam: proposed P1 deferral; un-defer only with
  characterization coverage, demonstrated feature-dev need and developer approval.
- **3C** — registries, client composition, remaining lifecycle/scale, payload
  strategy, decision-gated timing metadata (HB-12, HB-13, HB-14 remainder,
  HB-15, HB-16, HB-17).

Backlog counts (revision 2): 18 items = P1 7 (6 active + 1 deferred) / P2 8 /
P3 3; no P0. No engine/SQLite/wire/gameplay rewrite is recommended. Phase 2C
disposition is a developer decision (accept as debt recommended; optional small
3C replacement).

## 11. Completion record

| Item | Owner | Status | Evidence |
| --- | --- | --- | --- |
| Readiness verification | Lead | COMPLETE | §2 (Phase 1 APPROVED; 2A review gap; 2B accepted with AC-2B-41 waiver; 2C missing implementation+documentation) |
| Plan | Lead | COMPLETE | this file |
| W1 architecture audit | architecture-auditor | COMPLETE | `docs/audits/ARCHITECTURE_AUDIT.md`; 20 findings (P0 0 / P1 4 / P2 10 / P3 6); `doctor` PASS run `e7a97d5c-…` |
| W2 debt/risk audit | debt-auditor | COMPLETE | `docs/audits/TECHNICAL_DEBT.md`; 21 findings (P0 0 / P1 4 / P2 13 / P3 4); `doctor` PASS run `d25a9fb5-…` |
| W3 performance baseline | perf-auditor | COMPLETE | `docs/audits/PERFORMANCE_BASELINE.md`; 6 measured PASS runs `1003fcea…`, `7fd24f33…`, `762b90e3…`, `43fe16ca…`, `94028fd7…`, `ce72cda8…` |
| Prioritized backlog | Lead | COMPLETE | `docs/audits/HARDENING_BACKLOG.md` revision 2: 18 items — P1 7 incl. 1 deferred / P2 8 / P3 3 |
| Cross-document acceptance | Lead | COMPLETE | §13 below; numeric metrics normalized across audit documents |
| 2026-11-30 review remediation | Lead | COMPLETE | backlog revision 2; Phase 2C reclassified; preflight gates PASS (`fe45b631…`, `5d91f28e…`, `7f107a7f…`, `02605f60…`); `docs/plans/PHASE_3B_PLAN.md` DRAFT awaiting approval |
| Phase 3B.0 implementation | Lead | COMPLETE (2026-11-30) | `docs/PHASE_3B_0_REPORT.md`: 37 tracked tests PASS, report schema v2 measurement, docs reconciled, gates PASS (one verify flake retried); baseline committed `850c63ae`, tag `phase-3a-audit-baseline` pushed; 3B.1 not started |
| Phase 3B.1 implementation | Lead | COMPLETE (2026-11-30, committed/pushed) | `docs/PHASE_3B_1_REPORT.md`: HB-01/02/03; 53 unit tests PASS; doctor/build:web/verify/movement PASS after host-load retries (all failed attempts recorded); commit `12d79ef4` pushed; 3B.2 not started |
| Phase 3B.2 implementation | Lead | COMPLETE (2026-11-30, committed/pushed) | `docs/PHASE_3B_2_REPORT.md`: HB-04/08 + HB-14 server-side grace slice; 65 unit tests PASS; doctor/build:web/verify/movement PASS first attempts (run IDs recorded); commit `b4af0b73` pushed; 3B.3 not started |
| Phase 3B.3 implementation | Lead | COMPLETE (2026-11-30, committed/pushed) | `docs/PHASE_3B_3_REPORT.md`: HB-07 inventory/drift check PASS + seeded mismatch tests; HB-09 persistence measurements (no behavior change); 69 unit tests PASS; dev-only, no server/www diff; fresh browser gates host-load flaky (3B.2 PASS carried); commit `ba5891a7` pushed; Phase 3C not started |
| Phase 3C.1 implementation | Lead | COMPLETE (2026-11-30, committed/pushed) | `docs/PHASE_3C_REPORT.md`: HB-12 tank parity 91/91/91 + seeded-drift tests; HB-14 bounded handler drain + load notes; HB-15 payload/catalog budget; HB-17 accepted constraints; 72 unit tests PASS; no gameplay/protocol change; commit `17276e07` pushed; 3C.2/HB-16 decision-gated |

## 12. Lead cross-cutting findings

Findings observed directly by the Lead during readiness verification and
integration (not separate rows in the workstream audits):

| ID | Sev | Finding | Evidence | Action / target |
| --- | --- | --- | --- | --- |
| CROSS-01 | P1 (process) | Phase 2C is not complete: its implementation artifacts (workflow, quality gates, self-correction, approval boundaries, templates, validation tasks) and its plan/report documentation do not exist; repository and Git-object verification found **no uncommitted or lost Phase 2C work**. Underlying Phase 1/2A/2B capabilities exist but are uncommitted. | `docs/reviews/PHASE_2C_REVIEW.md`; `docs/plans/PHASE_3B_PLAN.md` §2.2; no `docs/plans/PHASE_2C_PLAN.md` or report; `git fsck` scan | Record as accepted process debt or scope a small replacement in Phase 3C; do not claim 2C capabilities. |
| CROSS-02 | P2 | No tracked unit/integration/protocol test layer, no CI, no lint/typecheck. `.gitignore:17-18` excludes `/tests/` and `/tools/`, so test infrastructure would be ignored by default. | `package.json` (0 dependencies, scripts only); `.gitignore:17-18`; no `test_*`/`*.test.*` files | HB-05: tracked tests + one-command check. |
| CROSS-03 | P3 | Documentation drift: `docs/ROADMAP.md:7` says Phase 2B has not started; `docs/CURRENT_STATE.md:30-32` says no root `package.json`/build system. Both contradict the current tree. | file references; current worktree | HB-18: reconcile when docs are touched. |
| CROSS-04 | P1 (process) | Worktree is uncommitted: HEAD `c1cf0f2b` (2026-11-22), 7 modified tracked files, 48 untracked paths before this audit; zero commits for Phase 1/2A/2B work. Review/bisect/handoff attribution is weak. | `git log`, `git status`, `git reflog` | HB-06: developer-approved commit baseline and branch/commit convention. |
| CROSS-05 | P2 (process) | Phase 2A was never independently reviewed (reviewer BLOCKED; evaluation evidence insufficient), so the knowledge/skills layer is not independently validated; the audit re-checked architecture/ownership docs but not the skills evaluation. | `docs/reviews/PHASE_2A_REVIEW.md:3`; `docs/evaluations/PHASE_2A_EVALUATION_RESULTS.md:3` | HB-05/HB-18; do not treat the 2A evaluation as complete. |
| CROSS-06 | P3 | `storage.py:66-67` tells operators to run `tools/migrate_sqlite.py`, but `tools/` is absent and gitignored; there is no in-code schema-migration path. | `storage.py:66-67`; `.gitignore:18`; no `tools/` directory | HB-09/HB-14: migration runner or documented alternative. |

Positive Lead checks: all 237 server Python files compile cleanly (read-only
`compile()`, 0 syntax errors); `git status` shows no production file changes from
this audit; bundled `data/bangbang.sqlite3` size/mtime unchanged (2026-11-27); run
evidence under `.artifacts/` is ignored and private.

## 13. Phase 3A acceptance verification

| AC | Status | Verification |
| --- | --- | --- |
| AC-3A-01 | PASS | §2 records prior-phase statuses and gaps with file references. |
| AC-3A-02 | PASS | §1–§4 define scope, method, ownership and write scopes. |
| AC-3A-03 | PASS | `ARCHITECTURE_AUDIT.md`: five required sections, 20 findings with severity/impact/effort/risk/recommendation and source references. |
| AC-3A-04 | PASS | `TECHNICAL_DEBT.md`: six required sections, 21-row register, old-debt re-verification, confirmed/unverified labels. |
| AC-3A-05 | PASS | `PERFORMANCE_BASELINE.md`: six measured runs with IDs/duration/RSS, variance and host-load notes, hot paths, proposed thresholds and limits. |
| AC-3A-06 | PASS | `HARDENING_BACKLOG.md` revision 2: 18 deduplicated items (P1 7 incl. 1 deferred / P2 8 / P3 3) with priority, severity, impact, effort, regression risk, phase target and close evidence. |
| AC-3A-07 | PASS | §10 + backlog §5–§6 recommend Phase 3B/3C scope from evidence; no speculative redesign. |
| AC-3A-08 | PASS | No production edits (git status unchanged except untracked docs/artifacts); no commit/push; bundled DB untouched; no secrets. |
| AC-3A-09 | PASS | Findings labelled OBSERVED/HYPOTHETICAL/UNVERIFIED; runtime claims cite run IDs; no fabricated evidence. |
| AC-3A-10 | PASS | §2 reconciliation table and Lead metric normalization remove numeric/severity contradictions; cross-document review performed. |
| AC-3A-11 | PASS | Baseline tooling verified: `doctor`/`build:web`/`verify`/movement PASS in fresh runs R1–R6; 237/237 Python files compile. |
| AC-3A-12 | PASS | Audit stops at recommendation; Phase 3B implementation requires explicit developer approval. |

**Phase 3A status: COMPLETE.** Recommendation: approve the Phase 3B scope in
`docs/audits/HARDENING_BACKLOG.md` §5 (starting with the safety net and P1
security items) or request changes to the audit before remediation starts. No
production code was modified and no Phase 3B work was begun.
