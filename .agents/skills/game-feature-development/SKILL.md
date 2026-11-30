---
name: game-feature-development
description: Use for a BangBang feature or refactor that crosses client, server, gameplay, protocol, or persistence boundaries and needs coordinated impact analysis and verification.
---

# Purpose

Plan and deliver a scoped game change using the repository's actual ownership boundaries and verification capabilities.

## When to use / when not to use

Use for end-to-end features and cross-domain changes. For a clearly isolated UI, server, protocol, defect, or playtest task, use its domain skill directly. Do not use this skill to assume a feature's architecture before tracing it.

## Required context and preconditions

Read `docs/knowledge/INDEX.md`, the relevant `CODE_MAP.md` rows and `STATE_OWNERSHIP.md` entries. Load `SYSTEM_INVARIANTS.md` and the domain pages affected. Confirm current Git changes, the actual task acceptance criteria, and whether an isolated local runtime/data copy is available.

## Decision workflow

1. Translate the request into observable outcomes and explicit non-goals.
2. Trace source entry points, callers, state owner, packet/data boundaries, and both shared and solo paths where applicable.
3. Select domain skills: client, server, protocol, debugging, playtesting, and/or Git review. Compose only those needed.
4. Identify affected invariants, compatibility risks, unknowns, and the smallest safe implementation.
5. Choose checks at the affected boundary; preserve a pre-change baseline for behavior changes.
6. Implement in small steps, inspect the complete diff, then run selected checks and review evidence.

## Constraints and verification

Do not trust browser state as authoritative, invent packet APIs, change production behavior outside scope, touch the bundled save for experiments, or add a parallel harness when the Phase 1 runner applies. Use `npm run build:web` for client entry changes and `npm run verify` when the changed behavior is represented by its live scenario. Add focused checks for uncovered behavior when asked/appropriate; disclose missing coverage.

## Failure, stop and deliver

If behavior cannot be reproduced or ownership is unclear, gather evidence and state the uncertainty before making a broad change. Stop if the task requires an unapproved protocol/deployment/product decision or safe test state is unavailable. Deliver changed paths, behavior, relevant invariants, executed commands/results, evidence locations, and remaining limits. Done means requested acceptance is met and no verification failure is hidden.
