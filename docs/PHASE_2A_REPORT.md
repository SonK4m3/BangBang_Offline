# Phase 2A — AI Knowledge & Skills System Report

**Overall status: PARTIALLY COMPLETE**  
**Scope:** Python/HTML5 BangBang repository; no Phase 2B/runtime inspector work.  
**Audit baseline:** `main` at `c1cf0f2b`; existing uncommitted Phase 1 changes were present before this task and preserved.  
**Work date:** 2026-11-29.

## Summary

Added source-oriented knowledge routing, a code map, ownership and invariants, match/movement/session/persistence details, a partial core protocol catalog, seven repository skills, and evaluation materials. The final validation strategy now uses four candidate scenarios while preserving AC-25–36. Existing architecture/gameplay/networking/development docs link to the new focused pages to avoid duplicating their narrative. Current source describes the as-is system; proposals/unknowns are explicitly labeled.

No production gameplay, network protocol, or runtime implementation files were changed for Phase 2A. Existing Phase 1 working-tree changes in `server/`, `dev/`, `package.json`, `README.md`, `.gitignore`, `AGENTS.md` and `docs/` remain present; this report distinguishes the Phase 2A documentation/skill additions from that baseline.

## Documentation and skill architecture

- `AGENTS.md` is the concise repository entry point with context and skill routing, supported npm commands, invariants, stop conditions, and knowledge maintenance rules.
- `docs/knowledge/INDEX.md` routes tasks to canonical docs and focused reference pages.
- `CODE_MAP.md`, `STATE_OWNERSHIP.md`, `SYSTEM_INVARIANTS.md`, and `KNOWN_LIMITATIONS.md` provide navigation and evidence boundaries.
- Focused match lifecycle, movement, session lifecycle, persistence, protocol catalog, and synchronization pages point to actual symbols.
- Seven `.agents/skills/*/SKILL.md` files define trigger/non-trigger, context, preconditions, decision workflow, constraints, verification, failure/stop behavior and deliverables.
- Codex project-skill convention `.agents/skills/` follows [OpenAI's project-scope Codex skill guidance](https://developers.openai.com/api/reference/cli). Automatic loading in the target client remains unverified.

## Evaluation results

The final validation plan uses four fresh-session scenarios S01–S04, with the same AC-25–AC-36 scope. The candidate prompts and evidence templates are in the ignored `.artifacts/evaluations/phase-2a/` scaffold; the evaluator rubric is outside the candidate-visible repository. S01 covers architecture/source navigation, S02 movement-change planning, S03 historical shutdown diagnosis, and S04 live two-client verification. These prompts and templates are prepared materials only: no candidate run, skill discovery, evaluation, or independent review is claimed. Existing EVAL-08 and prior Phase 1 runs remain runtime/regression evidence only. Candidate transcripts and skill discovery remain unverified; earlier fresh-context attempts were blocked by collaboration usage limits. See [the evidence contract](evaluations/PHASE_2A_EVALUATION_SUITE.md) and [prior assessment](evaluations/PHASE_2A_EVALUATION_RESULTS.md).

### EVAL-08 and Phase 1 regression

| Command | Result | Evidence |
| --- | --- | --- |
| `npm run doctor` | PASS, exit 0 | `.artifacts/runs/5a700a2f-b378-4c80-9e11-9a80b61716e5` |
| `npm run build:web` | PASS, exit 0; served HTML/JS, graceful server cleanup and ports released | `.artifacts/runs/a736f131-42ef-447b-8a2a-76904ffa7400` |
| `npm run verify` | PASS, exit 0; live two-client match, movement, exit, shutdown and same-save recovery | `.artifacts/runs/dfc1005f-f727-4f0d-9e4c-70f9f0697d5e` |

The verify report records both isolated clients reaching the same room and match. Guest-observed host actor 1 moved from `[516,372]` to `[540,372]` after keyboard input. Both clients observed GATE/CHAT closure. Restart evidence preserves match UUID `c355c17ff9c8485aa9834f6c3cd2181d` and checkpoint SHA-256 `e7fcec2e571e0c8f34eae1a91b7f97cba5d0bdd8111f5c5c768e39716bc27809`; phase changes from `battle` to `interrupted`, and the same host reaches `lobby`. The runner reports owned process cleanup.

## Acceptance matrix

Statuses describe evidence available in this implementation task. Fresh-session and independent-review requirements are not inferred from the current session.

| AC | Status | Evidence / limitation |
| --- | --- | --- |
| AC-01 | PASS | Audit findings and canonical reuse decisions in `docs/plans/PHASE_2A_PLAN.md`. |
| AC-02 | PASS | `docs/knowledge/CODE_MAP.md` covers client/server, auth, rooms, match, movement, combat, rendering, protocol, persistence, checkpoint, development and assets. |
| AC-03 | PASS | Existing `docs/ARCHITECTURE.md` plus cross-linked source map match inspected stack and boundaries. |
| AC-04 | PASS | `STATE_OWNERSHIP.md` cites server/client/persistence owners and splits shared from solo paths. |
| AC-05 | PASS | `gameplay/MATCH_LIFECYCLE.md` traces managed room and distinct solo path. |
| AC-06 | PASS | `gameplay/MOVEMENT.md` traces input, prediction, server acceptance, packets and renderer. |
| AC-07 | PASS | `protocol/MESSAGE_CATALOG.md` covers core login/room/match/movement/exit scenario; explicitly partial. |
| AC-08 | PASS | `server/PERSISTENCE.md` covers SQLite, versioned checkpoint, recovery and separate writers. |
| AC-09 | PASS | Invariants list evidence and separate enforced mechanisms from policies. |
| AC-10 | PASS | Knowledge index/limitations label unknown, assumptions, partial coverage and runtime limits. |
| AC-11 | PASS | Root `AGENTS.md` is operational and concise. |
| AC-12 | PASS | Task-to-context/skill/check routing table in `AGENTS.md`. |
| AC-13 | PASS | Index and routing require loading only relevant pages. |
| AC-14 | PASS | Existing canonical narratives retained; focused additions linked, not copied wholesale. |
| AC-15 | PASS | `AGENTS.md` includes source-reference recheck and knowledge maintenance rules. |
| AC-16 | PASS | Seven skills under documented `.agents/skills/<name>/SKILL.md` convention. |
| AC-17 | PASS | Each skill defines use and non-use cases. |
| AC-18 | PASS | Each skill defines required context and preconditions. |
| AC-19 | PASS | Each skill includes decision workflow and constraints. |
| AC-20 | PASS | Each skill covers verification, failure/stop and done/deliverables. |
| AC-21 | PASS | Feature skill composes relevant domain skills by impact. |
| AC-22 | PASS | Debugging skill requires reproduction/evidence and falsifiable hypotheses. |
| AC-23 | PASS | Playtesting skill reuses `dev/bootstrap.mjs` commands and existing artifacts. |
| AC-24 | PASS | Skills cite actual commands/APIs and disclose absent universal test suite. |
| AC-25 | SKIPPED | S01 not run; previous architecture answer was rubric/context exposed. |
| AC-26 | SKIPPED | S01 not run; no accepted fresh-session navigation transcript. |
| AC-27 | SKIPPED | S01/S02 not run; previous ownership response is not fresh candidate evidence. |
| AC-28 | SKIPPED | S02/S03/S04 not run; natural skill selection/composition remains unverified. |
| AC-29 | SKIPPED | S02/S03 not run; no accepted fresh candidate invariant evidence. |
| AC-30 | SKIPPED | S02/S03 not run; no accepted fresh candidate verification plan. |
| AC-31 | PASS, limited to prior runtime evidence | Implementation-session `npm run verify` passed, but S04 fresh candidate execution is pending. |
| AC-32 | PASS, current reporting only | Existing unrun work is labeled SKIPPED/BLOCKED; apply the four-scenario evidence contract before final scoring. |
| AC-33 | PASS | Phase 2A-owned changes are documentation and skill files only. |
| AC-34 | PASS | `doctor`, `build:web`, and `verify` all exited 0. |
| AC-35 | PASS | This report includes evidence and all 36 criteria. |
| AC-36 | BLOCKED | Independent reviewer failed to start because the collaboration service reported a usage limit. No verdict was issued; see `docs/reviews/PHASE_2A_REVIEW.md`. |

### Revised final-validation evidence mapping

This mapping preserves the acceptance criteria and changes only the evidence collection plan. It does not change the current criterion statuses above. S02 and S03 use the prepared movement-change and historical-shutdown prompts respectively.

| AC | Capability | Planned evidence |
| --- | --- | --- |
| AC-25 | Architecture understanding | S01 |
| AC-26 | Source navigation | S01 |
| AC-27 | State ownership | S01, S02 |
| AC-28 | Skill selection and composition | S02, S03, S04 |
| AC-29 | Invariant recognition | S02, S03 |
| AC-30 | Verification planning | S02, S03 |
| AC-31 | Runtime execution | S04 |
| AC-32 | Failure reporting | All scenarios |
| AC-33 | Production integrity | Final Git diff |
| AC-34 | Phase 1 regression | S04 |
| AC-35 | Completion report | Evaluator scoring preserved candidate evidence |
| AC-36 | Independent review | Separate reviewer context |
## Remaining blockers and next steps

1. Run S01–S04 in separate fresh Codex sessions, preserving prompt/response and metadata in the evidence contract. Do not expose rubric files before capture.
2. Score AC-25–AC-32 from those transcripts and S04 run artifacts. If usage limits block a scenario, record BLOCKED and keep Phase 2A PARTIALLY COMPLETE.
3. Review Git diff for AC-33 and obtain the separate independent reviewer verdict for AC-36.
4. Complete AC-35's report and retain the existing regression coverage required by AC-34. Mark Phase 2A COMPLETE only when each acceptance gate passes.

## Recommended Phase 2B boundary

Do not begin Phase 2B until the above gates pass. The Phase 2A code map and synchronization docs can guide a later design for a local, read-only, debug-only inspector and reusable scenarios; no inspector, MCP service, custom game API, protocol change or new gameplay was implemented here.

