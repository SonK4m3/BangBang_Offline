# Movement and Prediction

## Client input and presentation

- `www/html5/battle_input.js:BattleInput` captures keyboard/pointer actions and maintains the active local input context.
- `www/html5/combat_state.js:beginPredictedStep` predicts a single local 24-pixel step only when the local actor/control state and client geometry allow it. It records a predicted motion and emits data for the C501 encoder in `www/html5/combat_protocol.js:encodeMoveForward`.
- `visualPosition`, `handleMove` and `applyCombatPacket` in `combat_state.js`, plus `battle_view.js`, interpolate packet-derived positions and render them. Client prediction is not the match authority.

## Server acceptance

- C501 arrives on an authenticated GATE connection. For shared rooms `MultiplayerGate.handle` submits only allowed input to `BattleService.submit_input`; `BattleService._handle` checks match membership/phase, entered/connected status and input shape before queuing it.
- The legacy path in `server/sixcube_server.py:_client_handler` routes C501/C503/C510/C514 to the connection's `BattleArena` action handler.
- `TankActions.handle` handles ordinary C501 walking: it validates the scene/origin/direction/control state, computes a 24-pixel candidate, and calls `BattleMap.walk_end` (grid/water checks) before changing authoritative position. `move_destination` is used by other forced/tank-specific movement paths; do not assume it is the ordinary C501 walker. Exact control/action rules vary by buff, tank, map and mode.
- Scene update messages include movement vectors in S1564; `combat_state.js:handleMove` consumes them. S1554 stop messages are decoded by `scene_protocol.js` and cancel/replace client motion. These are server observations, not client-authored final positions.

## Change checklist

1. Identify whether the task is input capture, predicted presentation, server movement, map collision or a specific tank ability.
2. Trace both shared-room and solo/local path if the code is used by both.
3. Preserve server-side collision and control checks; do not trust client coordinates or local prediction as accepted state.
4. Check packet producer, encoder/decoder, reducer and renderer when changing movement representation.
5. Run `npm run build:web`; use `npm run verify` for its covered two-client synchronization path. A passing smoke does not establish all maps, tank skills or collision edge cases.
