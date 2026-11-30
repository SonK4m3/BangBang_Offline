# Phase 3B plan — hardening implementation

**Status: APPROVED. Phase 3B.0 committed and pushed (`850c63ae`, tag
`phase-3a-audit-baseline`); Phase 3B.1 committed and pushed (`12d79ef4`);
Phase 3B.2 committed and pushed (`b4af0b73`); Phase 3B.3 committed and pushed
(`ba5891a7`). Phase 3C started: 3C.1 implemented, committed and pushed
(`17276e07`; HB-12/14-remainder/15/17); 3C.2 (HB-13) and HB-16 are
decision-gated and not started. See `docs/plans/PHASE_3C_PLAN.md`.**
No production gameplay, protocol, architecture or dependency change is proposed
before approval; 3C.2/HB-16 must not start without their own decision.
**Date:** 2026-11-30. **Baseline:** commit `ba5891a7` (`main`).
**Companion:** `docs/audits/HARDENING_BACKLOG.md` (revision 2).

## 1. Purpose and approval gate

This plan responds to the developer review of Phase 3A:

1. reconcile the Phase 3A audit findings and backlog errors;
2. verify the reported Phase 2C workflow gap against repository contents and
   completion evidence, distinguishing missing implementation from missing
   documentation or uncommitted work;
3. reconcile the stale roadmap/current-state documentation;
4. revise the Phase 3B sequencing and define Phase 3B.0.

**Nothing in this document is authorized until the developer approves §11.**
Phase 3B.0 work may begin only after that approval. Phase 3B.1 is a separate
gate after the 3B.0 report is accepted.

## 2. Phase 3A review remediation

### 2.1 Backlog corrections (HARDENING_BACKLOG.md revision 2)

| Defect found | Correction |
| --- | --- |
| Phase 2C reconciliation row cited non-existent `HB-20` | Points to `HB-06` (repository/evidence hygiene) and `HB-18` (documentation reconciliation) |
| Documentation-drift row pointed at the wrong item | Now `HB-18` |
| Severity totals said "P1 6 / P2 9 / P3 3" but rows contained P1 7 / P2 8 / P3 3 | Corrected to **18 items = P1 7 (6 active + 1 deferred) / P2 8 / P3 3**; HB-11 marked deferred |
| Wave targets did not match the requested sequence | All targets rebound to 3B.0/3B.1/3B.2/3B.3/Deferred/3C (§3) |
| HB-11 sat in the active structural wave | Deferred as a **proposed P1 deferral requiring developer approval** (§3.5, §7.5) |
| HB-05/HB-07/HB-09 scopes too broad for their waves | HB-05 reduced to the 3B.0 minimum slice; HB-07 inventory/drift before codegen; HB-09 measurement before behavior change |

### 2.2 Phase 2C workflow-gap verification and classification

Verified against repository contents, Git objects and recorded completion evidence
(not against the earlier narrative):

| Claim element | Repository evidence (2026-11-30) | Classification |
| --- | --- | --- |
| Phase 2C workflow document, quality-gate matrix, decision/escalation policy, self-correction bound, approval boundaries, task-plan/report templates | No such artifacts under `docs/`, `dev/`, `.agents/` or elsewhere; grep for the Phase 2C concepts finds no implementation file | **Missing implementation** (never created) |
| Phase 2C plan of record and report/AC ledger | `docs/plans/PHASE_2C_PLAN.md`, `docs/PHASE_2C_REPORT.md` absent; the Phase 2C master prompt existed only in chat; the only repository document is the independent review `docs/reviews/PHASE_2C_REVIEW.md` | **Missing documentation** (never written to the repository) |
| Phase 2C work that was implemented but uncommitted or lost | `git log`/`git branch -a`/`git stash list`/`git reflog`: one clone, one branch, no stash; `git fsck --unreachable --no-reflogs`: 40 unreachable blobs + 32 trees, none containing Phase 2C/quality-gate/self-correction/approval text | **No uncommitted or lost Phase 2C work found** |
| Underlying capabilities the phase would have connected | `AGENTS.md` routing, seven `.agents/skills/*` decision workflows/stop conditions, Phase 1 `verify`/negative tests, Phase 2B scenario runner/inspectors all exist — but they are **uncommitted Phase 1/2A/2B work**, not Phase 2C implementation | **Partially available prerequisites**, not Phase 2C fulfillment |
| Completion evidence for Phase 2C | No completion report, no AC matrix, no three validation tasks, no run IDs keyed to a Phase 2C workflow; independent review verdict BLOCKED | **Not complete** |

Conclusion: the previously reported gap is **real but must be described
precisely** — Phase 2C has *missing implementation and missing documentation*, not
lost/uncommitted work. The Phase 1/2A/2B capabilities remain available but
uncommitted. This wording replaces "Phase 2C was never implemented" wherever it
appeared as an ambiguous summary; the Phase 2C review verdict itself is unchanged.

### 2.3 Stale documentation reconciliation plan

These are **3B.0 edits (HB-18)** — proposed here, not yet applied:

| File | Stale statement | Current truth | Planned edit (3B.0) |
| --- | --- | --- | --- |
| `docs/ROADMAP.md:5-7` | "Current Phase 2A work … Phase 2B has not started" | Phase 1 COMPLETE/approved; Phase 2A PARTIALLY COMPLETE with review never issued; Phase 2B ACCEPTED 2026-11-29 with AC-2B-41 waiver; Phase 2C missing implementation+documentation (review BLOCKED); Phase 3A audit COMPLETE | Replace the status block with a dated program-status table; keep the forward-looking phases clearly labelled as an early proposal; note that this roadmap's phase numbering differs from the adopted 2A/2B/2C/3A sequence |
| `docs/CURRENT_STATE.md:3,30-32` | audited revision line; "No tracked test suite, root dependency manifest, build system… the only package.json belongs to vendored Ruffle" | HEAD is still `c1cf0f2b`, but the **worktree** adds root `package.json` + `dev/` + `docs/` + `AGENTS.md` (uncommitted); tracked-tree statement is true only for HEAD | Split "committed baseline (HEAD)" vs "current worktree (uncommitted Phase 1/2A/2B harness)"; correct the package.json sentence; keep the no-tracked-tests/CI limit until 3B.0 lands tests |
| `docs/DEVELOPMENT.md` | Documents Phase 1/2B commands only | Worktree has same commands; 3B.0 adds tests and measurement fields | Add `npm run test:unit`, report schema v2 fields and test paths after implementation |
| `docs/TECHNICAL_DEBT.md` | Phase-1-era debt list | Phase 3A audit supersedes/adds findings | Add a pointer to `docs/audits/TECHNICAL_DEBT.md` and the backlog; keep the historical list |
| `docs/knowledge/INDEX.md`, `KNOWN_LIMITATIONS.md` | No mention of audits/test foundation | Audit docs exist; tests planned | Add audit links; update the test-coverage statement only after tests exist |

### 2.4 Audit-document wording corrections (this remediation)

Small edits so the audit set carries the precise Phase 2C classification:
`docs/audits/ARCHITECTURE_AUDIT.md` (method/limitations lines),
`docs/audits/TECHNICAL_DEBT.md` (Phase 2C note and limitations),
`docs/audits/PERFORMANCE_BASELINE.md` (method/limits),
`docs/plans/PHASE_3A_PLAN.md` (§2 row and CROSS-01),
`docs/reviews/PHASE_2C_REVIEW.md` (classification addendum).
The Phase 2C verdict (BLOCKED) is unchanged.

## 3. Revised sequencing (developer-mandated)

| Wave | Items | Goal | Gate to next wave |
| --- | --- | --- | --- |
| **3B.0** | HB-06, HB-05 (minimum), HB-10, HB-18 | Reviewable baseline, minimum characterization tests, measurement fields, truthful docs | Baseline gates PASS; new tests green; report fields present; no production behavior change; developer accepts the 3B.0 report |
| **3B.1** | HB-01, HB-02, HB-03 | Remove P1 security-edge weaknesses (asset fallback/path/TLS, bind boundary, auth policy) | Security tests + `build:web`/`verify` PASS; product policy recorded; separate approval |
| **3B.2** | HB-04, HB-08, HB-14 (lifecycle slice) | Bounded worker/framing behavior; reconnect/error lifecycle coverage | New lifecycle scenario PASS and negative variant fails; `verify`+movement PASS |
| **3B.3** | HB-07 (inventory + drift detection first), HB-09 (measurement-first) | Protocol contract visibility; measured persistence understanding before any change | Inventory reviewed; parity check detects seeded drift; measurement report before behavior change |
| **Deferred** | HB-11 | Sixcube handler seam / managed-solo authority split | Un-defer only with characterization coverage + demonstrated feature-development need + developer approval (proposed P1 deferral, §11) |
| **3C** | HB-12, HB-13, HB-14 remainder, HB-15, HB-16, HB-17 | Extensibility, scale, protocol decisions | Own gates; not authorized by this plan |

Rules for the sequence: every wave preserves the wire protocol, authoritative
state, save format and H1 protections; no wave starts before the previous gate is
accepted; HB-11 never runs in parallel with 3B.0 baseline work.

## 4. Phase 3B.0 scope (the only work authorized by approval of this plan)

**Goal:** make the repository reviewable, minimally test-covered, measurement-
capable and truthfully documented, without changing game behavior.

| # | Scope item | Work | Acceptance evidence |
| --- | --- | --- | --- |
| 1 | Inspect the existing Git working tree | Record HEAD, branches/reflog/stash, tracked/untracked inventory, object anomalies; confirm no lost phase work | Inventory in this plan §5 refreshed at execution; `git status` evidence |
| 2 | Identify and separate existing phase changes | Attribute 7 modified tracked files and 53 untracked paths to Phase 1/2A/2B/2C-record/3A groups; flag hybrid files | Classification table (§5.2) confirmed/adjusted at execution |
| 3 | Propose a reviewable baseline commit strategy | Present options and a recommended single-baseline-import strategy with tags and follow-up commits; **execute only with approval** | Developer-approved strategy; commit plan recorded; no push |
| 4 | Establish minimum tracked characterization tests | Add the six test files in §6, a one-command runner, `.gitignore` change to track `/tests/`, docs entry | Suite green on unchanged behavior; command evidence; no new dependencies |
| 5 | Add runtime measurement fields | Additive report schema v2 fields (§7) in `dev/bootstrap.mjs`; no server/gameplay change | One run each of doctor/build:web/verify/movement contains the fields; old reports still readable |
| 6 | Reconcile documentation and actual capabilities | Apply the §2.3 edits; update test/measurement docs | Docs verified against tree; no behavior change |
| 7 | Verify existing development and multiplayer quality gates | Re-run doctor, build:web, verify, movement-replication plus the new unit suite; record run IDs and results | All PASS; evidence table; H1 still intact |

**Out of scope for 3B.0:** fixing any P1 finding, changing gameplay/protocol/DB
behavior, refactoring, adding dependencies, Phase 3B.1 work, committing/pushing
without explicit approval. New findings go to the backlog before action.

## 5. Git baseline proposal

### 5.1 Current state (verified 2026-11-30)

- HEAD `c1cf0f2b` ("Fix inventory buttons blocked by bag overlay", 2026-11-22);
  one branch `main`; one worktree; no stash; reflog shows only the clone.
- 7 modified tracked files, +495/−182: `.gitignore`, `README.md`,
  `server/app.py`, `server/html5_bridge.py`, `server/multiplayer_battle.py`,
  `server/portable_launcher.py`, `server/sixcube_server.py`.
- 53 untracked paths: 7 `.agents` skills, `AGENTS.md`, 6 `dev/` files, 4 audit
  docs, 20 other `docs/` files, 4 `docs/plans`, 4 `docs/reviews`, 2 evaluations,
  11 knowledge docs, 13 top-level docs, `package.json`.
- `git fsck --unreachable`: 40 blobs + 32 trees from index/tooling activity; none
  contain Phase 2C/workflow text (checked), i.e. no recoverable implementation.
- Bundled `data/bangbang.sqlite3` is tracked and unchanged (mtime 2026-11-27);
  `.artifacts/` is ignored; no admin key or secret is untracked.

### 5.2 Phase attribution (hybrid files flagged)

| Group | Paths | Phase attribution |
| --- | --- | --- |
| Tracked modified | `.gitignore`, `README.md` | Phase 1 harness/package docs (mixed hygiene rules added through 2A/2B) |
| Tracked modified | `server/app.py`, `server/multiplayer_battle.py`, `server/portable_launcher.py`, `server/sixcube_server.py` | **Hybrid**: Phase 1 shutdown/H1 + Phase 2B inspector/trace hooks; cannot be split cleanly without hunk-level reconstruction |
| Tracked modified | `server/html5_bridge.py` | Phase 2B protocol-trace observation |
| Harness | `package.json`, `dev/bootstrap.mjs`, `dev/controller/*`, `dev/inspector/*`, `dev/scenarios/*` | Phase 1 runner (bootstrap) extended by Phase 2B inspectors/scenarios |
| Knowledge/skills | `AGENTS.md`, 7 `.agents/skills/*`, 12 `docs/knowledge/*`, `docs/{ARCHITECTURE,CURRENT_STATE,ENVIRONMENT,GAMEPLAY,NETWORKING,ROADMAP,TECHNICAL_DEBT,TROUBLESHOOTING}.md`, `docs/plans/PHASE_2A_PLAN.md`, `docs/PHASE_2A_REPORT.md`, `docs/evaluations/*`, `docs/reviews/PHASE_1_INDEPENDENT_REVIEW.md`, `docs/reviews/PHASE_2A_REVIEW.md` | Phase 2A (two skills touched again in Phase 2B) |
| Phase docs | `docs/PHASE_1*`, `docs/plans/PHASE_1_ENVIRONMENT_BOOTSTRAP.md`, `docs/PHASE_2B_REPORT.md`, `docs/plans/PHASE_2B_PLAN.md`, `docs/reviews/PHASE_2B_REVIEW.md`, `docs/DEVELOPMENT.md` | Phase 1/2B records and guides |
| Review record | `docs/reviews/PHASE_2C_REVIEW.md` | Phase 2C review evidence (documents the gap; not Phase 2C implementation) |
| Audit | `docs/audits/*`, `docs/plans/PHASE_3A_PLAN.md` | Phase 3A |

### 5.3 Options

| Option | Description | Pros | Cons | Recommendation |
| --- | --- | --- | --- | --- |
| **A. Single baseline import** | One commit of the integrated worktree (7 modified + 53 untracked), tag `phase-3a-audit-baseline`, provenance in the message; then 3B.0 changes as small commits | Honest about hybrid files; fast; one reviewable snapshot; safe | Retroactive per-phase granularity lost; one large commit | **Recommended** |
| B. Reconstructed phase commits | Split by phase using path groups and hunk splitting for the hybrid server files | Granular history | High effort/risk; boundaries were never recorded; mis-attribution likely; rewrites present work | Not recommended |
| C. Baseline + provenance doc | Option A plus a `docs/PHASE_HISTORY.md` provenance record | Same as A with explicit history | Slight extra doc | Acceptable variant of A |

**Proposed sequence after approval (nothing executed now):**

1. `git add -A` (only 7 modified + 53 untracked doc/tool paths; `.artifacts/`,
   `runtime/state/`, keys, DB WALs are ignored), commit
   `Import Phase 1-3A development harness and audit work` with the provenance
   paragraph, tag `phase-3a-audit-baseline`. Do not push.
2. Commit `Add tracked characterization tests and unit-test runner` (HB-05:
   `tests/`, `.gitignore`, `package.json`, docs reference).
3. Commit `Add runtime measurement fields to dev reports` (HB-10:
   `dev/bootstrap.mjs`, `docs/DEVELOPMENT.md`).
4. Commit `Reconcile phase status and current-state documentation` (HB-18).
5. Run the full gate set; write `docs/PHASE_3B_0_REPORT.md`.

Executed 2026-11-30: single baseline import commit `850c63ae` + annotated tag
`phase-3a-audit-baseline`, pushed to origin. The four small commits were folded
into the baseline because the 3B.0 changes were already in the worktree when
approval arrived (see `docs/PHASE_3B_0_REPORT.md` §4).

Preconditions: developer approves this plan; gate baseline PASS (§9); review of
`git status`/`git diff` shows no secret, no generated artifact, no unexpected
binary; no other writer active. Rollback: baseline tag plus commit hashes; no
force operations, no rewrite.

## 6. Test coverage inventory and minimum 3B.0 tests

### 6.1 Current inventory (observed 2026-11-30)

| Surface | Inventory | What it actually proves |
| --- | --- | --- |
| Runner/gates | `doctor`, `build:web`, `verify`, `dev:*`, `test:smoke` in `package.json` | Startup, serving/MIME, one managed two-client movement/exit/shutdown/restart path, cleanup |
| Scenarios | 4 registered: movement-replication, persistence-restart, assertion-negative, shutdown-negative | One multiplayer path with two harness negative checks |
| Inspectors | client snapshots, protocol trace, state comparator under `dev/inspector/` | Observation of one movement window; not a verifier of every message |
| Unit/characterization tests | 6 tracked files under `tests/` (Phase 3B.0): frame parsing, combat packet bytes, storage guards, checkpoint codec, browser frame parsing, snapshot comparator; executed by `npm run test:unit` (24 Python + 13 Node). No CI/lint/typecheck. | 37 characterization assertions; not general gameplay/protocol/concurrency coverage |
| Runtime evidence | `.artifacts/runs/` (ignored, private) | Scenario-specific records only |

Highest-risk uncovered boundaries: protocol framing/parsing, checkpoint
encode/decode, storage transactions/schema guard, worker serialization/error
paths, auth/session edge cases, HTTP routes/admin guards, client reducers,
reconnect/grace behavior.

### 6.2 Minimum 3B.0 tests (no new dependencies)

Framework: Python stdlib `unittest`; Node 24 built-in `node:test`. All tests are
**characterization** tests of current behavior (they must pass before any fix;
they must not encode intended fixes).

| Test file | Boundary characterized | Minimum assertions |
| --- | --- | --- |
| `tests/python/test_frames.py` | `sixcube_server._frame`/`_pop_frames`: length header, fragmentation, multiple frames, invalid/oversized length behavior (characterize current resync) | Frame round-trip; partial buffer retained; invalid length handled as today |
| `tests/python/test_combat_protocol.py` | `combat_protocol.move_event`, `stop_move`, `scene`, `immediate_positions` byte layouts | Golden hex for move/stop; empty scene; moveType-5 stop conversion |
| `tests/python/test_storage_guard.py` | `storage.connection` PRAGMA/user_version guard, FK pragma, write transaction, `quote`/`setting_key`; temp DBs only | Wrong user_version rejected; FK pragma on; write commits; never opens `data/bangbang.sqlite3` |
| `tests/python/test_checkpoint_codec.py` | `battle_persistence.decode`/`encode` graph codec and reject paths | Graph root required; bad JSON rejected; supported values round-trip; unsupported object rejected; decode itself does not validate version (restore does) |
| `tests/node/test_frames.test.mjs` | `www/html5/sixcube.js` handshake/frame/fragmentation/invalid-length behavior and `encodeFrame`/`versionProbe` | Handshake; split/merged frames; invalid length rejected; encode range/header; version probe payload |
| `tests/node/test_state_comparator.test.mjs` | `dev/inspector/state-comparator.mjs` identity/fallback/missing/delta/tolerance contract | runId/room/match pass-fallback; missing rows; delta tolerance behavior; predicted/stale semantics |

Runner: `npm run test:unit` (Python via `runtime/python/python.exe -I -B -X utf8
-m unittest discover -s tests/python`, Node via `node --test` on the two tracked
`.test.mjs` files), plus
separate `test:unit:py` / `test:unit:node` scripts. `.gitignore` removes the
`/tests/` exclusion but keeps `/tools/` ignored. No coverage tool will be added;
coverage is described by the boundary table, not a fabricated percentage.

## 7. Runtime measurement fields (3B.0 item 5)

Additive, backward-compatible `report.json` schema v2 (dev harness only; no
server/gameplay change):

- `host`: `{cpuModel, cpuCount, totalMemMiB, freeMemMiB, processCount,
  sampledAt}` before/after each run.
- `server`: `{pid, peakWorkingSetKiB, cpuUserMs, cpuKernelMs}` — sampled through
  the OS at ~500 ms while the harness owns the server; documented as approximate.
- `timing`: `{wallMs, reportMs}` (wall around process spawn; `durationMs` kept).
- `env`: `{httpPort, nativePort, bbLocalAssetsOnly, nodeVersion,
  bundledPythonVersion}`.
- Keep existing fields (`status`, `exitCode`, `checks`, `runnerPeakRssKiB`,
  limitations); consumers must tolerate missing new fields. Bump the report
  `schemaVersion` to 2 with a note in `docs/DEVELOPMENT.md` (report schema is not
  the game protocol; no wire change).
- Acceptance: one run each of doctor, build:web, verify, movement contains the
  fields with plausible values; no measurable effect on status checks.

## 8. Documentation reconciliation (3B.0 item 6)

Apply the §2.3 edits. Specifically:

- `docs/ROADMAP.md`: dated program-status block showing Phase 1 COMPLETE/approved,
  2A PARTIALLY COMPLETE (review never issued), 2B ACCEPTED 2026-11-29 with
  AC-2B-41 waiver, 2C missing implementation+documentation (review BLOCKED), 3A
  audit COMPLETE; keep the forward-looking phases labelled as a proposal and note
  the numbering mismatch with the adopted phase sequence.
- `docs/CURRENT_STATE.md`: add "committed baseline vs current worktree" section
  (HEAD `c1cf0f2b` vs uncommitted harness), correct the package.json statement,
  keep the no-tracked-tests/CI limitation until 3B.0 lands the suite, and link
  the Phase 3A audit.
- `docs/DEVELOPMENT.md`: add `npm run test:unit`, the report schema v2 fields and
  test paths.
- `docs/TECHNICAL_DEBT.md`: pointer to `docs/audits/TECHNICAL_DEBT.md` and the
  backlog.
- `docs/knowledge/INDEX.md`, `docs/knowledge/KNOWN_LIMITATIONS.md`: audit links;
  update test-coverage wording only after the tests exist.

## 9. Verification plan and pre-approval evidence

Pre-approved baseline (run 2026-11-30 on this worktree, isolated ports, sequential,
log `.artifacts/phase3b0-preflight.log`):

| Gate | Command | Run ID | Result | Duration | Runner RSS |
| --- | --- | --- | --- | --- | --- |
| Prerequisites | `npm run doctor` | `fe45b631-b143-421c-b507-cd99dc494f09` | PASS, exit 0 | 1,405 ms | 51,628 KiB |
| Web serving | `BB_HTTP_START=24657 BB_NATIVE_START=52092 npm run build:web` | `5d91f28e-e8e7-46b9-9947-aa8b0b45a783` | PASS (6 checks incl. `web package`) | 3,905 ms | 81,396 KiB |
| Multiplayer/persistence | `BB_HTTP_START=24667 BB_NATIVE_START=52102 npm run verify` | `7f107a7f-88dc-4eb9-85ae-ff7a4b7825d6` | PASS (15 checks incl. `same-save recovery`; graceful shutdown 6/523 ms) | 53,122 ms | 81,336 KiB |
| Movement/playtest | `BB_HTTP_START=24677 BB_NATIVE_START=52112 npm run --silent scenario:run -- movement-replication` | `02605f60-54d4-4f71-a9de-2f02545b8aec` | PASS (14 checks incl. `movement trace`, `worker movement`, `match movement`) | 62,472 ms | 81,376 KiB |

Host note: runner RSS is lower than the Phase 3A baseline (≈81 MiB vs ≈95 MiB) and
durations are shorter because the host was less loaded this morning; use statuses
and same-host relative envelopes, not absolute times.

Post-3B.0 verification (after implementation): the four gates above **plus**
`npm run test:unit`; record run IDs; confirm report fields; confirm no production
gameplay/protocol/DB change (`git diff` review); confirm H1/negative shutdown
semantics unchanged (verify already asserts graceful shutdown; optional
shutdown-negative run for stronger H1 evidence).

3B.0 release gate: every gate PASS; unit suite green; measurement fields present;
docs consistent; scope-limited diff; no commit/push without the §11 approval;
report written.

## 10. Constraints, risks and stop conditions

Constraints (inherited and restated): no production gameplay changes; no protocol
changes; no architecture restructuring; no new dependencies without approval;
preserve existing developer changes; preserve H1 protections; do not commit or push
without approval; do not begin Phase 3B.1.

Risks and mitigations:

- **Import-time side effects in tests** (server modules may initialize native
  backend/DB helpers): tests must pass explicit temp paths and must not open the
  bundled save; if an import proves unsafe, stop and ask rather than refactoring
  production code.
- **Measurement overhead** may perturb timings: sample at ≥500 ms, mark values
  approximate, exclude them from hard gates until a quiet-host calibration.
- **`.gitignore` change** could expose generated files: review `git status` before
  committing; keep `/tools/`, `.artifacts/`, `runtime/state/` ignored.
- **Baseline commit size** includes 53 doc/tool paths but no untracked generated
  data; verify `git status` before `git add -A`.
- **Hybrid files**: if the developer wants phase-split history, that is a separate
  reconstruction project (Option B), not 3B.0.

Stop conditions: any gate FAIL; any unexpected production behavior difference;
missing approval for commits; test framework requiring new dependencies; discovery
of a P0 defect (report immediately, do not remediate in 3B.0).

## 11. Remaining blockers and developer decisions (approval required)

| # | Decision | Proposal | Effect if approved |
| --- | --- | --- | --- |
| 1 | Approve this plan and 3B.0 start | Approve §3–§4 | Work may begin; 3B.1 still separate |
| 2 | Git baseline strategy and commit execution | Option A (single baseline import + tag, then four small 3B.0 commits), no push | Makes work attributable; no history rewrite |
| 3 | Test approach | Python stdlib `unittest` + Node `node:test`; no dependencies; remove `/tests/` from `.gitignore` | Tracked minimum suite in 3B.0 |
| 4 | Dev-only measurement fields | Additive report schema v2 fields | Measurement-first basis for HB-09; no gameplay effect |
| 5 | **HB-11 deferral** | Defer the P1 handler-seam refactor until characterization coverage and demonstrated feature-development need exist | P1 recorded as deferred; un-defer later via backlog conditions |
| 6 | Phase 2C disposition | Accept as process debt for now (underlying 1/2A/2B capabilities exist); optionally scope a small replacement in 3C | No Phase 2C work in 3B.0 |
| 7 | 3B.1 product policy | **Recorded 2026-11-30 for 3B.1:** PBKDF2-HMAC-SHA256 (200k) with transparent legacy upgrade; auto-provision only for loopback peers; test account loopback-gated; in-memory 5-failures/300 s throttle; loopback bind default with explicit `--allow-non-loopback` opt-in. **Developer approved the recorded policy 2026-11-30** | Implemented in 3B.1 (`12d79ef4`); re-verified/reviewed 2026-11-30, review follow-ups in `7caa5b4b`, acceptance matrix `docs/PHASE_3B_1_ACCEPTANCE.md`; see `docs/PHASE_3B_1_REPORT.md` |
| 8 | Docs reconciliation scope | Rewrite ROADMAP/CURRENT_STATE status as in §8 | Truthful docs; no behavior change |

**Approval checklist:** Developer approved the 3B.0 start on 2026-11-30
("approve 3B0"), approved `commit and push`, then approved 3B.1, 3B.2 and 3B.3
(committing each after a separate `commit` request). [x] plan/3B.0 approved
[x] baseline commit execution approved/executed (`850c63ae`, tag
`phase-3a-audit-baseline`, pushed) [x] test approach approved
[x] measurement fields approved [x] 3B.1 approved/implemented/committed
(`12d79ef4` pushed) [x] 3B.2 approved/implemented/committed (`b4af0b73` pushed)
[x] 3B.3 approved/implemented/committed (`ba5891a7` pushed)
[ ] HB-11 deferral explicitly approved [ ] Phase 2C disposition chosen
[ ] Phase 3C scope approval scheduled.

## 12. After approval — execution order and report

1. Re-inspect Git state; confirm no other writer.
2. Execute HB-06 baseline commit strategy (single baseline import + tag), then the
   3B.0 commits in the §5.3 order — **only if the developer approved commits**;
   otherwise keep all changes uncommitted and propose the exact commands.
3. HB-05: add tests + runner + `.gitignore` change; suite green.
4. HB-10: add measurement fields; capture one run set.
5. HB-18: apply doc reconciliation.
6. Re-run doctor/build:web/verify/movement + `npm run test:unit`; record run IDs.
7. Write `docs/PHASE_3B_0_REPORT.md`: scope, changed paths, test inventory and
   results, measurement evidence, doc reconciliation, git history/state,
   verification runs, blockers, decisions requested, explicit statement that
   3B.1 has not started.
8. Stop; request approval for 3B.1 separately.

The report is intentionally **not created before execution**; a 3B.0 report
without executed 3B.0 work would be fabricated evidence.

## 13. Explicitly out of scope

- Phase 3B.1 (H1/security fixes), Phase 3B.2, Phase 3B.3, Phase 3C.
- HB-11 handler-seam refactor while deferred.
- Gameplay, protocol, SQLite-schema or architecture changes.
- New dependencies, CI service, MCP/multi-agent harness work.
- Commits, tags, pushes or deployment without explicit approval.
