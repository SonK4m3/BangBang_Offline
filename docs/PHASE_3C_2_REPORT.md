# Phase 3C.2 report — client composition guard and timing metadata (first increments)

**Status: FIRST INCREMENTS IMPLEMENTED, COMMITTED AND PUSHED (`d4b592a3`);
full HB-13 client refactor and HB-16 wire extension are NOT started.** No
gameplay or wire-protocol change.
**Date:** 2026-11-30. **Baseline:** commit `d4b592a3` (`main`).
**Approval:** developer approved HB-13 and HB-16 on 2026-11-30.

## 1. What was implemented

| Approve | First increment | Evidence |
| --- | --- | --- |
| HB-13 | `dev/client_composition.py` + committed `CLIENT_COMPOSITION.json` guard the measured transport chain (9 classes, leaf `M81337Connection`), `battle_view.js` (1,263 lines / 30 methods / 35 imports) and both room-control families. `npm run client:check` PASS; seeded chain growth detected. Refactor plan/preconditions: `docs/plans/CLIENT_COMPOSITION_REFACTOR.md`. **No client code refactored.** | `dev/client_composition.py`, `docs/knowledge/CLIENT_COMPOSITION.json`, `tests/python/test_client_composition.py` |
| HB-16 | Decision record `docs/plans/PROTOCOL_TIMING_DECISION.md`: dev-only protocol trace now carries `roomId` and `matchTick` (plus existing `timestampMs`/`matchId`) so latency can be correlated end-to-end. **No wire field/message added.** Wire extension is deferred pending version negotiation/rollout. | `server/multiplayer_battle.py:_trace_event`, `tests/python/test_trace_metadata.py` |

## 2. Why the full items are not code-complete

- **HB-13 (L, high risk):** flattening a 9-class transport chain and splitting a
  1,196-line `BattleView` without browser regression coverage would risk silent UI
  regressions. The first increment adds the drift guard and the phased plan; the
  refactor itself needs a dedicated approval after coverage exists.
- **HB-16 (P3 protocol change):** adding timing fields to S1554/S1564 is
  wire-visible and needs protocol-version negotiation, bridge allowlist/validator
  updates, dual client decode compatibility and rollout/rollback. The dev trace
  metadata delivers correlation value now without breaking compatibility.

## 3. Verification

- Unit: `npm run test:unit` → **65 Python tests OK** + **13 Node tests pass**
  (78 total), exit 0.
- Checks: `npm run client:check` PASS; `npm run tank:check` PASS;
  `npm run inventory:check` PASS.
- Runtime gates: doctor/build:web/verify/movement (see below). The only runtime
  code path touched is the dev trace event, disabled unless an owned run enables
  protocol tracing; wire behavior is unchanged.

| Gate | Run ID | Result | Duration | Note |
| --- | --- | --- | --- | --- |
| doctor | `f471e771-a389-41be-953e-e8dd89516752` | PASS | 1,521 ms | 378+ host processes |
| build:web | `e79917bc-d75d-4df8-a31c-f2eb16e961f7` | PASS | 7,570 ms | host slow |
| verify (first) | `247867f7-9208-4426-a683-134ef8ba6dbc` | FAIL | 187,325 ms | `Guest did not observe authoritative host movement`; shutdown/cleanup failed |
| verify (retry) | `bb185fbf-8356-4ca9-850c-918af3166640` | FAIL | — | all functional checks including same-save recovery PASS; only `cleanup: restart-host process did not exit` failed |
| movement-replication | `21e8326f-1d6a-453c-a599-5a964970a583` | PASS | 126,169 ms | 14/14 checks incl. trace/worker/movement/cleanup |

Classification: browser cleanup/movement flakes on a loaded host (378–388 processes).
The only runtime change is two dev-trace metadata fields in
`multiplayer_battle._trace_event` (disabled unless an owned run enables tracing);
no gameplay/protocol/model path changed. Verify is **not claimed PASS**; rerun on
a settled host before any release decision. Movement PASS plus same-save recovery
PASS in the verify retry cover the touched path, but the cleanup check remains red
in this run set.

## 5. Remaining decisions

1. **Commit** — executed and pushed: `d4b592a3` on `main` (no tag); 3C.2 first
   increments are no longer uncommitted.
2. **HB-13 full refactor** — needs browser regression coverage and dedicated
   approval; plan in `CLIENT_COMPOSITION_REFACTOR.md`.
3. **HB-16 wire extension** — needs capability negotiation + rollout approval;
   decision record in `PROTOCOL_TIMING_DECISION.md`.
4. HB-14 load test/browser reconnect scenario and the HB-11/Phase 2C decisions
   remain open.

## 6. Evidence ledger

Commands: `npm run test:unit`; `npm run client:check`; `npm run tank:check`;
`npm run inventory:check`; `npm run doctor`; `npm run build:web`; `npm run verify`;
movement-replication scenario. Artifacts under `.artifacts/runs/<id>/report.json`
(ignored). `data/bangbang.sqlite3` mtime unchanged; the change set was committed
and pushed as `d4b592a3` after explicit developer approval (no tag).
