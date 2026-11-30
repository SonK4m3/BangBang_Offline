# Phase 3B.0 report — baseline, tests, measurement, documentation reconciliation

**Status: COMPLETE for the approved 3B.0 scope** (no production gameplay,
protocol, architecture or dependency change). The **baseline was committed and
pushed on developer approval**: commit `850c63ae`, annotated tag
`phase-3a-audit-baseline`. **Phase 3B.1 was not started.**
**Date:** 2026-11-30. **Baseline:** commit `850c63ae` on `main` (previously
`c1cf0f2b` plus the uncommitted Phase 1/2A/2B/3A/3B.0 worktree).

## 1. Executive summary

| 3B.0 scope item | Status | Evidence |
| --- | --- | --- |
| 1. Inspect the Git working tree | DONE | §4; `git status`, `git log`, `git fsck` |
| 2. Identify/separate existing phase changes | DONE | §4 classification retained from the plan |
| 3. Propose reviewable baseline commit strategy | DONE (proposal only; no commit) | `PHASE_3B_PLAN.md` §5; §4 below |
| 4. Minimum tracked characterization tests | DONE | `tests/` 37 tests PASS; §5 |
| 5. Runtime measurement fields | DONE | report `schemaVersion 2`; §6 |
| 6. Reconcile documentation and capabilities | DONE | §7 |
| 7. Verify existing development/multiplayer gates | DONE (one flake retried) | §8 |

- **Tests:** 24 Python (`unittest`) + 13 Node (`node:test`) = **37 PASS**, zero new
  dependencies; `npm run test:unit` exits 0.
- **Measurement:** `report.json` schema v2 adds host load, owned-server RSS/CPU,
  wall time and environment fields; existing fields/checks/exit codes unchanged.
- **Docs:** stale ROADMAP/current-state claims corrected; Phase 2C gap classified
  precisely; Phase 3A audit wording reconciled; development guide updated.
- **Gates:** doctor PASS, build:web PASS, movement-replication PASS, verify PASS on
  retry. The first verify run failed after 200 s with a CDP timeout + cleanup
  failure; no owned process survived and the retry passed in 76.8 s. This is
  recorded as host-load flakiness, not a code regression (pre-change verify also
  passed; no production source changed).
- **No production code was edited** (`server/`/`www/` file mtimes unchanged),
  `data/bangbang.sqlite3` unchanged; on explicit developer approval the approved
  baseline was committed (`850c63ae`), tagged `phase-3a-audit-baseline`, and
  pushed to `origin` (see §4).

## 2. Scope and constraints honored

All work: dev harness measurement fields, tracked tests, docs, test runner
scripts, `.gitignore` test tracking. Preserved: gameplay/protocol/architecture,
H1 protections, developer changes, zero npm dependencies. After the developer's
explicit `commit and push` approval, the approved baseline was committed, tagged
and pushed (§4). Not done: 3B.1, any P1 remediation.

## 3. Changes by area

| Area | Change |
| --- | --- |
| Tests (new) | `tests/python/test_frames.py`, `test_combat_protocol.py`, `test_storage_guard.py`, `test_checkpoint_codec.py`; `tests/node/test_frames.test.mjs`, `test_state_comparator.test.mjs`; `tests/README.md` |
| Test runner | root `package.json`: `test:unit:py`, `test:unit:node`, `test:unit` (no dependencies) |
| Tracking | `.gitignore`: removed the `/tests/` exclusion only; `/tools/` and other rules unchanged |
| Dev harness | `dev/bootstrap.mjs`: additive `report.json` schema v2 fields (`host`, `server`, `timing`, `env`); every existing field/check/exit code preserved |
| Docs | `docs/ROADMAP.md` (program status table), `docs/CURRENT_STATE.md` (committed vs worktree, quality section), `docs/DEVELOPMENT.md` (test command + measurement fields), `docs/TECHNICAL_DEBT.md` (audit pointer), `docs/knowledge/INDEX.md` (audit links), `docs/knowledge/KNOWN_LIMITATIONS.md` (test/2C limits) |
| Phase 3A remediation records | `docs/audits/HARDENING_BACKLOG.md` revision 2, `docs/plans/PHASE_3B_PLAN.md` (approved plan record), `docs/plans/PHASE_3A_PLAN.md` revision note, `docs/reviews/PHASE_2C_REVIEW.md` classification addendum, `docs/audits/*` Phase 2C wording |

## 4. Git state and baseline status (executed)

- **Commit executed after developer approval:** `850c63ae` "Import Phase 1-3B.0
  development harness, audit and hardening baseline" — 69 files, +6,163/−183;
  annotated tag `phase-3a-audit-baseline`.
- **Pushed:** `origin/main` `c1cf0f2b..850c63ae`; tag
  `phase-3a-audit-baseline` pushed to `origin`.
- **Approach:** Option A single integrated baseline import was used because the
  3B.0 changes were already in the worktree when approval arrived and the hybrid
  server files cannot be split retroactively without hunk surgery. The four small
  3B.0 commits described in the proposal were therefore folded into the baseline
  import; this report-status update is a follow-up commit.
- **Worktree after push:** clean except ignored `.artifacts/` and runtime state;
  `data/bangbang.sqlite3` mtime unchanged (2026-11-27).
- No production source edits: 0 files under `server/` or `www/html5` modified
  today.
- Rollback: revert/restore from tag `phase-3a-audit-baseline`; no force operations
  were used.

## 5. Test coverage inventory and results

| Test file | Boundary characterized | Result |
| --- | --- | --- |
| `tests/python/test_frames.py` | Sixcube frame encode/reassembly, policy probe, invalid-length resync | 7 PASS |
| `tests/python/test_combat_protocol.py` | Move/stop/scene byte layouts, `immediate_positions` stop conversion | 6 PASS |
| `tests/python/test_storage_guard.py` | `storage.connection` schema guard/FK, write transaction, `quote`, `setting_key`; temp DBs only | 5 PASS |
| `tests/python/test_checkpoint_codec.py` | Checkpoint graph encode/decode, reject paths, version-gate location | 6 PASS |
| `tests/node/test_frames.test.mjs` | `SixcubeStream` handshake/frames/fragmentation/errors, `encodeFrame`, version probe | 7 PASS |
| `tests/node/test_state_comparator.test.mjs` | Comparator identity/fallback/missing/tolerance/stale/predicted semantics | 6 PASS |

Evidence: `npm run test:unit` → Python `Ran 24 tests ... OK` (0.38 s), Node
`tests 13 / pass 13 / fail 0`, process exit 0. This is a **minimum
characterization layer**, not a coverage claim: full protocol, gameplay,
concurrency, persistence and browser coverage remains a Phase 3B/3C gap. One
characterization detail is pinned deliberately: `decode` does not itself validate
the checkpoint version (only `restore_arena` does). Python tests use temp DBs and
never open the bundled save; Node tests import browser ES modules via Node 24
syntax detection (expected `MODULE_TYPELESS_PACKAGE_JSON` warning).

## 6. Runtime measurement fields (report schema v2)

Added to `dev/bootstrap.mjs` (dev-only; no server/gameplay/protocol change):

- `host`: CPU model/count, total/free MiB, process counts before/after, timestamps.
- `server`: owned server child names/PIDs, peak working set (KiB), approximate
  cumulative user CPU (ms), sampled during the run (~2 s, best effort).
- `timing`: wall time alongside existing `durationMs`.
- `env`: effective HTTP port, requested native port, local-assets flag, Node and
  bundled Python versions.

Validation sample (`build:web`, run `1dcfc3a9-a2d0-45e4-847e-04bd4785c13d`):
`host` → i7-1365U, 12 threads, 32,433 MiB, process count 345;
`server` → `{pid: 9592, peakWorkingSetKiB: 70988, cpuUserMs: 1078}`;
`timing` → `wallMs`; `env` → `{httpPort: 24727, nativePortRequested: 52222,
localAssetsOnly: true, nodeVersion: "v24.22.1", bundledPythonVersion: "3.13.15"}`.
Doctor runs report an empty `server` list and null ports as expected. Existing
fields (`status`, `exitCode`, `checks`, `runnerPeakRssKiB`, limitations) are
unchanged; nulls mean "not measured".

## 7. Documentation reconciliation

| File | Correction |
| --- | --- |
| `docs/ROADMAP.md` | Replaced the stale "Phase 2B has not started" block with a dated program-status table (Phase 1–3B) and marked the old phase sections as a historical proposal with different numbering |
| `docs/CURRENT_STATE.md` | Split committed baseline (`c1cf0f2b`) from current worktree; corrected the false "only Ruffle package.json" claim; recorded 3B.0 tests; kept truthful CI/coverage limits |
| `docs/DEVELOPMENT.md` | Added `npm run test:unit`, tests scope, report schema v2 fields and measurement caveats; updated the test recommendation |
| `docs/TECHNICAL_DEBT.md` | Added a pointer to the Phase 3A debt audit and hardening backlog (kept as Phase 1-era inventory) |
| `docs/knowledge/INDEX.md` | Added audit/backlog/Phase 3B navigation row |
| `docs/knowledge/KNOWN_LIMITATIONS.md` | Updated test-coverage statement; recorded the Phase 2C gap as process debt |
| Phase 3A/2C artifacts | Backlog rev 2 counts/references; Phase 2C classification addendum; audit wording clarifies missing implementation + documentation with no uncommitted/lost 2C work |

Verification: `docs/ROADMAP.md` no longer claims Phase 2B is unstarted; the
`CURRENT_STATE.md` package.json statement now distinguishes committed HEAD from the
worktree; no document claims Phase 2C implementation exists.

## 8. Verification evidence

Pre-change preflight (2026-11-30 morning): doctor `fe45b631`, build:web
`5d91f28e`, verify `7f107a7f` (53.1 s), movement `02605f60` — all PASS.

Post-change 3B.0 gates (same host, isolated ports):

| Gate | Run ID | Result | Duration | Runner peak RSS | Notes |
| --- | --- | --- | --- | --- | --- |
| Unit tests | `npm run test:unit` | PASS (37 tests) | 24 Python 0.38 s + Node 13 pass | n/a | exit 0 |
| doctor | `02576be9-bd30-4bfb-b9c0-9eca0c096b62` | PASS | 1,685 ms | 61,096 KiB | schema v2, `server: []` |
| build:web | `1dcfc3a9-a2d0-45e4-847e-04bd4785c13d` | PASS | 4,158 ms | 88,888 KiB | server RSS CPU fields present |
| verify | `9ccbba6d-df87-4ee0-a817-fd8cb95313ad` | **FAIL** | 200,005 ms | 88,784 KiB | `client-1 CDP timeout: Runtime.evaluate`; cleanup could not stop the two hung Edge clients; no owned process survived after cleanup |
| verify retry | `dc0f5bdc-9204-4ef8-b5c0-c028b22c760b` | PASS | 76,780 ms | 81,488 KiB | 15 checks incl. `same-save recovery`; both server + restart RSS sampled |
| movement-replication | `931b00b2-0234-4195-b215-f505846ab549` | PASS | 66,431 ms | 88,968 KiB | 14 checks incl. trace/worker/match movement |

Flake assessment: the failed verify is a 200 s CDP-timeout/Edge-hang under a host
with ~320–370 processes; the pre-change verify PASSed (53.1 s), the immediate retry
PASSed (76.8 s), no production source changed, and no owned process remained after
cleanup. This is recorded as host-load sensitivity, not a 3B.0 regression; the new
measurement fields exist precisely to expose this class of variance in future runs.

## 9. Constraints and H1

- No gameplay, protocol, architecture, SQLite-schema or dependency change; server
  and client source files have no edits today.
- H1 protections untouched and observed PASS: verify asserts graceful shutdown,
  port release and restart/`same-save recovery`; shutdown negatives were not
  re-run because no runtime behavior changed.
- Baseline commit/tag/push executed only after explicit developer approval (no
  force operations); `.artifacts/` remains ignored; bundled save untouched; no
  credentials in any changed file.

## 10. Remaining blockers and decisions

1. **Baseline commit** — executed and pushed (`850c63ae`, annotated tag
   `phase-3a-audit-baseline`); no longer a blocker.
2. **HB-11 deferral** — proposed P1 deferral (handler seam) still needs explicit
   approval; it is not in 3B.0.
3. **Phase 2C disposition** — accept as process debt (recommended), scope a small
   replacement in 3C, or rebuild the workflow.
4. **3B.1 product policy** — auth KDF/provisioning/test-account/loopback exposure
   decisions are required before HB-03; 3B.1 must not start before its own approval.
5. No other blocker: 3B.0 scope is complete within the approved constraints.

## 11. Next steps

1. Baseline commit/tag/push is complete (`850c63ae`, tag pushed). No further Git
   action is required for 3B.0.
2. Request approval for Phase 3B.1 (security edge) as a separate wave.
3. Keep the failing-verify flake in mind for 3B.1 gates; re-run and record both
   outcomes rather than silently dropping a failed run.

## Appendix — evidence ledger

Commands run for this report: `npm run test:unit`; `npm run doctor`;
`BB_HTTP_START=24727 BB_NATIVE_START=52222 npm run build:web`;
`BB_HTTP_START=24737 BB_NATIVE_START=52232 npm run verify` (failed);
`BB_HTTP_START=24757 BB_NATIVE_START=52252 npm run verify` (retry PASS);
`BB_HTTP_START=24747 BB_NATIVE_START=52242 npm run --silent scenario:run --
movement-replication`; `git status`, `git log`, `git fsck --unreachable`.
Artifacts: `.artifacts/runs/<run-id>/report.json`, logs
`.artifacts/phase3b0-*.log` (ignored). No production file was modified; the
baseline commit/tag/push was executed after explicit developer approval
(`850c63ae`).
