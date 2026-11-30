# Phase 2A — AI Knowledge & Skills System Plan

**Status:** IN PROGRESS  
**Audit baseline:** `main` at `c1cf0f2b` with Phase 1 changes already present in the working tree on 2026-11-29. Those existing changes are protected and are not part of Phase 2A implementation.

## Objective and scope

Make this Python/HTML5 repository easier for a fresh Codex session to navigate and change safely through source-backed knowledge, concise context routing, repository-scoped skills, and honest capability evaluations. Phase 2A is documentation and agent workflow work. It excludes production gameplay/networking changes, Godot migration, runtime inspectors, MCP, vector search, multi-agent orchestration, and Phase 2B.

## Baseline audit

- Existing canonical starting points: `AGENTS.md`, `README.md`, and `docs/{ARCHITECTURE,CURRENT_STATE,DEVELOPMENT,GAMEPLAY,NETWORKING,TECHNICAL_DEBT,ROADMAP}.md`, plus Phase 1 reports and review.
- The current docs accurately establish the Python 3.13.15 + JavaScript/HTML5 + SQLite stack and separate as-is from proposals. They already contain a useful architecture overview, development commands, broad gameplay and networking descriptions.
- Gaps for Phase 2A: no task-routed knowledge index, source/symbol code map, evidence-linked ownership table or invariant register; movement and match flows lack detailed end-to-end traces; no documented catalog for core scenario messages; no repository skills; no evaluation rubric/results.
- Repository has a large modular server and client, optional native acceleration, and Phase 1 scripts under `dev/`. No tracked general-purpose test suite was found in the baseline docs.
- Current Git changes include uncommitted Phase 1 work in `.gitignore`, `README.md`, `server/`, `dev/`, `package.json`, `AGENTS.md` and `docs/`. Preserve these files and build Phase 2A on their current contents.

## Milestones and gates

| Milestone | Work | Acceptance/evidence | Status |
| --- | --- | --- | --- |
| M1 Audit and canonical structure | Reconcile existing docs with source, identify canonical docs and avoid duplicates | Source paths/symbols recorded; conflicts and unknowns explicit | COMPLETE |
| M2 Knowledge system | Add index, code map, state ownership, invariants, limitations, movement/match lifecycle and core protocol catalog | AC-01–10, source-backed references and explicit coverage limits | COMPLETE |
| M3 Context routing | Update `AGENTS.md` with concise progressive loading, skill selection, commands and maintenance rules | AC-11–15 | COMPLETE |
| M4 Skills and evaluations | Add seven focused repository skills; collect blind evidence through four scenarios using the revised AC-25–36 matrix | AC-16–34 | PARTIAL — four candidate sessions and evaluator scoring remain pending; prompts/templates prepared under `.artifacts/evaluations/phase-2a/`; evaluator rubric moved outside the repository |
| M5 Regression and report | Run `doctor`, `build:web`, `verify`; report all 36 criteria honestly | AC-33–35 and regression evidence | COMPLETE |
| Independent acceptance | A separate fresh reviewer inspects artifacts and representative behavior | AC-36; required before Phase 2A can be COMPLETE | BLOCKED — reviewer agent failed to start due tool usage limit; no independent verdict issued |

## Decisions

1. Retain the existing `docs/ARCHITECTURE.md`, `GAMEPLAY.md`, `NETWORKING.md` and `DEVELOPMENT.md` as canonical narrative docs; add focused documents below `docs/knowledge/` only where the existing files do not provide the needed lookup detail.
2. Use `.agents/skills/<skill-name>/SKILL.md` as the proposed repository skill location, but verify discoverability in the available Codex conventions before claiming automatic discovery.
3. Treat implementation as the source of current behavior. Mark inference, partial catalog coverage, and unavailable evaluations explicitly.
4. Keep skill guidance generic to currently supported commands and APIs. Do not add runtime capabilities in this phase.
5. Do not claim the same implementation session is a fresh-session evaluation or an independent review. If separate evaluation/review execution is unavailable, leave those criteria SKIPPED/BLOCKED and report the remaining gate.

## Risks and controls

- **Stale/incorrect source map:** tie entries to real paths and stable symbols; recheck after edits.
- **Over-documentation:** link existing narrative docs and avoid duplicating their full contents.
- **False evaluation PASS:** separate prepared prompts from executed results; preserve run IDs and artifacts for runtime checks.
- **Phase 1 regression:** run the required existing commands without changing their assertions or using the bundled save.
- **Working tree loss:** do not reset, checkout, clean, or overwrite pre-existing Phase 1 changes without incorporating their current contents.

## Progress log

- 2026-11-29: Read Phase 2A specification, repository guide, existing docs, package scripts, and inspected launcher, HTTP/TCP startup, WebSocket bridge, room gate, battle runtime, client state/protocol, persistence and Phase 1 review evidence. Confirmed the baseline and identified the gaps listed above.
- 2026-11-29: Added the canonical knowledge index/code map/ownership/invariant and domain references, seven repository skills, context routing, evaluation prompts/rubric, and partial completion report. `npm run doctor`, `npm run build:web`, and `npm run verify` exited 0; live EVAL-08 evidence recorded in the evaluation suite and report. Fresh-context evaluations and independent review remain open.
- 2026-11-29: A separate-context source audit found that ordinary C501 movement uses `BattleMap.walk_end`; clarified this distinction in movement/ownership docs and the architecture diagram. Its rubric-visible task answers are not counted as fresh-session capability passes. A naturalistic fresh-context attempt and reviewer did not start because the collaboration service reported a usage limit.
