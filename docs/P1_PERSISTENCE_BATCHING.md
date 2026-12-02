# P1/P2 code-only batching note

**Status:** CODE-ONLY, unverified. No build/test was run after these edits (owner
request). Review before commit.
**Date:** 2026-12-01. **Plan:** [Phase 3E plan](plans/PHASE_3E_PLAN.md) §3–§4.

## Change

`server/multiplayer_battle.py`:

1. `_persist_many` now reads `time.time_ns()` once per match checkpoint and writes
   all changed world rows with one `executemany` instead of one `execute` per
   world. The committed rows, `updated_ms` semantics, transaction boundary,
   settlement ordering and commit-before-fanout contract are unchanged.
2. `_fanout` computes the connected-minus-left recipient set once and returns
   early when it is empty (in addition to the existing empty-packet return).

No wire, gameplay, schema, recovery or SQLite durability change.

## Why

- The P1 SQLite branch calls for less per-row dispatch inside the writer lock;
  this is a small, reversible step in that direction without changing bytes.
- The P2 fanout branch already skips empty packet batches; the early recipient
  return avoids set work when a match has no connected recipients.

## Verification required

- `npm run test:unit` (Python persistence tests included).
- `npm run verify` (commit-before-fanout, recovery, shutdown).
- `perf-burst-10` / `perf-overhead-10` before/after once the measurement lane is
  stable; do not claim an improvement from this note.
- Confirm `updated_ms` is still monotonic per checkpoint and that no world row
  is skipped/duplicated; re-run restart/recovery with a replaced-world case.

If the measured effect is neutral, keep only if it simplifies the writer path;
otherwise revert these two small changes.
