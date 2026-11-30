---
name: game-debugging
description: Use when investigating a BangBang defect, regression, timeout, desynchronization, persistence issue, or unexplained runtime error.
---

# Purpose

Establish root cause from reproducible evidence before selecting a fix.

## When to use / when not to use

Use for diagnosis and uncertain failures across browser, network, server, database or harness. For a clear requested feature with known ownership, use feature/domain development instead.

## Required context and preconditions

Read the relevant `CODE_MAP.md` and `KNOWN_LIMITATIONS.md`; inspect existing `.artifacts/runs/` evidence without exposing secrets or private DB contents. Confirm run ID, command, exit code, client/server logs and whether the state was isolated. Check current Git changes.

## Decision workflow

1. Reproduce with a bounded, safe command when possible.
2. Collect logs, artifacts, exit status, process/port state and exact steps.
3. Map the symptom to transport, validation, state owner, simulation, persistence, presentation or cleanup boundaries.
4. Form competing hypotheses and identify a check that can falsify each.
5. Test hypotheses; distinguish confirmed cause from correlation and unknowns.
6. Propose the smallest scoped correction, then verify reproduction and regression at the affected boundary.

For Phase 2B diagnosis, use `npm run scenario:run -- movement-replication`, then inspect the returned run with `npm run scenario:report -- <run-id>`, `npm run inspect:game -- <run-id>` and `npm run inspect:protocol -- <run-id>`. Treat server snapshots as authoritative and label client prediction or remote observation separately. Protocol traces begin only at validated bridge forwarding or the server worker. They cannot prove an unobserved browser hop, and evidence from different run IDs must not be merged without an explicit correlation record.

## Constraints and verification

Do not call a symptom the root cause, fabricate logs, suppress errors, or broaden scope to unrelated cleanup. Keep the bundled save safe. Use `npm run verify` for its supported full lifecycle path; otherwise state which evidence is missing. Preserve negative exit semantics.

## Failure, stop and deliver

If reproduction is unsafe or unavailable, report BLOCKED with the specific missing evidence and continue source-level analysis clearly labeled. Stop before speculative fixes that alter protocol or product behavior. Deliver steps, evidence, hypotheses tested, root-cause confidence, smallest fix, verification and remaining uncertainty. Done means the cause is supported and the correction survives the original reproduction.
