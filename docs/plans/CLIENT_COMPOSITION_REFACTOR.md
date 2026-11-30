# Client composition refactor plan (Phase 3C.2 / HB-13)

**Status: first increment implemented 2026-11-30; full refactor NOT started.**
The transport/BattleView refactor is L-risk and requires browser regression
coverage that does not yet exist. This plan records the measured baseline,
guard and phased prerequisites; no client code is changed by the first increment.

## Measured baseline (guarded)

`npm run client:check` / `dev/client_composition.py` records:

- transport chain: leaf `M81337Connection`, 9-class inheritance chain across six
  `*connection*.js` adapters;
- `battle_view.js`: ~1,263 lines, 30 methods, 35 imports;
- two room-control families coexist: legacy `room_protocol.js` and managed
  `m81337_rooms_protocol` references across client files.

`docs/knowledge/CLIENT_COMPOSITION.json` is the committed inventory. The check
fails when the measured composition changes (new inheritance layer, BattleView
growth, room-family references), forcing an explicit review and plan update. It
is a drift guard, not a behavior change.

## Refactor sequence (when separately approved)

1. Add browser regression coverage for the touched screens: login/lobby, room
   selection, battle HUD/postmatch. Existing `verify`/movement covers one room
   path but not all UI states; screenshots alone are not sufficient.
2. Flatten the 9-class transport chain to a small composition interface while
   preserving channel order, cookies, generation checks and reconnect semantics;
   run `build:web` + a browser scenario after each adapter migration.
3. Split `battle_view.js` by responsibility (render loop, HUD, postmatch,
   recovery) behind explicit boundaries; use frame/screenshot comparison first.
4. Reconcile legacy and managed room-control paths only after mapping all call
   sites; keep the legacy path until managed rooms cover solo/bot flows.
5. Remove the guard exception only when the corresponding inventory update is
   intentional and the regression gate is green.

## Why not now

The approval covers the decision, but the safe implementation prerequisite
(browser regression coverage beyond the two-client movement path) is missing.
Proceeding with a wholesale refactor would risk UI regressions without a
detector; the guard plus this plan is the conservative first increment.
