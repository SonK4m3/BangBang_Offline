# Battle-frame timing metadata decision (Phase 3C.2 / HB-16)

**Status: decision recorded and first increment implemented 2026-11-30.**
**No wire-protocol change is made.** The dev-only protocol trace now carries
`roomId` and `matchTick` so latency/pacing can be correlated end-to-end without a
versioned wire extension.

## Decision

- **Do not add timing fields to S1554/S1564 in 3C.2.** All options are
  wire-visible and require: protocol-version negotiation, bridge allowlist/
  validator updates, client decode compatibility, and a rollout/rollback plan.
- **Adopt the non-wire first increment:** `_trace_event` includes `roomId` and
  `matchTick` (plus the existing `timestampMs`/`matchId`), enabling offline
  correlation of browser/bridge/worker events. This preserves compatibility and
  is disabled unless an owned dev run enables protocol tracing.
- Revisit a wire extension (option a: versioned optional fields; option b:
  envelope sequence metadata) only when network/multi-host or measured
  arrival-dependent pacing becomes a requirement, with before/after pacing
  evidence and a compatibility plan.

## Compatibility/rollout requirements for a future wire change

1. Version/capability negotiation before emitting new fields; legacy clients get
   the current frame shape.
2. Update `NativeGuard` allowlists/validators and both decode paths; add
   round-trip tests for old and new shapes.
3. Rollout: feature flag default off, then verify/movement + trace correlation,
   then default on with rollback to the old shape.
4. Record the decision and measurements in `docs/plans/PHASE_3C_PLAN.md` and this
   file; no silent protocol drift.

## Evidence

- Implementation: `server/multiplayer_battle.py:_trace_event` (`roomId`,
  `matchTick` fields).
- Tests: `tests/python/test_trace_metadata.py`.
- Protocol contract inventory remains green (`npm run inventory:check`); no new
  wire message IDs were added.
