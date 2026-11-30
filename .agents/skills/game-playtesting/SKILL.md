---
name: game-playtesting
description: Use when running or extending local browser multiplayer scenarios, collecting runtime evidence, or verifying player-facing BangBang behavior.
---

# Purpose

Operate the existing Phase 1 harness and distinguish observed game behavior from static checks.

## When to use / when not to use

Use for real browser/multiplayer verification and evidence review. For pure source analysis, do not start the game. Do not create a parallel test runner for scenarios already supported by `dev/bootstrap.mjs`.

## Required context and preconditions

Read `docs/DEVELOPMENT.md`, `docs/PHASE_1_1_STABILIZATION.md`, the relevant match/protocol knowledge and runner usage. Confirm Node, browser/runtime availability and that the harness will use isolated DB/state/profiles under `.artifacts/runs/`. Never target the bundled save.

## Decision workflow

1. Select the smallest existing command matching the acceptance path: `npm run dev:web:multiplayer` for the two-client smoke; `npm run verify` for persistence/restart and full lifecycle.
2. Set only documented scenario options, then capture the run ID, exit code and output directory.
3. Inspect summary JSON, relevant screenshots/logs, synchronization assertions, persisted-state evidence, process exit and released ports as applicable.
4. Classify each check PASS, FAIL, BLOCKED or SKIPPED. PASS requires observed evidence for that assertion; a launch alone is not a gameplay pass.
5. Run `npm run dev:stop` for owned persistent sessions and confirm cleanup.

## Phase 2B scenarios and evidence

Use `npm run scenario:list` to discover registered flows, then `npm run scenario:run -- <id>` and retain the printed run ID. Core IDs are `movement-replication`, `persistence-restart`, `assertion-negative` and `shutdown-negative`. Read results with `npm run scenario:report -- <run-id>`, `npm run inspect:game -- <run-id>` and `npm run inspect:protocol -- <run-id>`. `npm run playtest` runs the core set.

Game inspection is read-only. Server values come from the authoritative shared worker. Client prediction and remote observation are separate fields where supported. Protocol evidence is bounded and sanitized. It begins at validated bridge forwarding or the authoritative worker, so it cannot establish browser delivery when no matching client observation exists. Cross-run identity and timing comparisons are unsupported unless the report explicitly correlates them.

## Constraints and verification

Do not claim fixture-only tests prove live integration. Do not convert forced termination into graceful shutdown PASS. Protect credentials, admin keys and private SQLite/profile artifacts; cite their run folder without exposing content. The harness covers a bounded two-client scenario, not every mode or browser. Scenario artifacts include private logs, profiles and copied databases. Cleanup must run on both passing and failing scenarios.

## Failure, stop and deliver

Stop if isolation cannot be confirmed or a process cannot be safely attributed to this run. Preserve artifacts and non-zero status for failures. Report command, run ID, exact observed client/server state, evidence paths, cleanup result and uncovered cases. Done means the target scenario actually ran, assertions were inspected, and owned processes were cleaned up.
