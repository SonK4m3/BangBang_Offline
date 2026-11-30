# State Synchronization

## Shared match path

1. A browser sends a framed input over its authenticated GATE WebSocket.
2. `html5_bridge.NativeGuard` enforces role/message/payload boundaries and relays to the fixed local TCP connection.
3. The Sixcube GATE handler resolves the authenticated profile and delegates managed-room input to `MultiplayerGate`; `BattleService.submit_input` queues approved message IDs and payloads.
4. The single `BattleService` worker checks match phase, connection/entry membership, basic payload bounds, and serializes each shared-room input/tick against the room's `BattleArena`.
5. Authoritative packet effects are committed/persisted as required, then queued to the relevant participant mailboxes and drained by their GATE handlers.
6. Browser decoders in `scene_protocol.js` / `combat_protocol.js` produce typed events. `combat_state.js:applyCombatPacket` and related reducers update observed state; `BattleView` renders/interpolates it.

## Prediction versus observation

The browser may predict one local movement step in `beginPredictedStep`, but the authoritative server processes C501 and emits its accepted movement state. Other clients observe server movement packets, not the remote client's private prediction. On correction/snap/stop, packet reducers replace or cancel local animation. Prediction diagnostics in client state are observability aids, not proof of accepted server coordinates.

## What this document does not claim

- It does not describe every packet or every feature-specific synchronization rule.
- HTTP login, AUTH/GATE/CHAT role binding, room control and battle packet updates have distinct message paths.
- Client interpolation timing and server tick cadence vary by code path and mode; inspect the actual reducers and worker loop before tuning.
- A smoke-test match proves only the scenario and evidence recorded in `docs/PHASE_1_1_STABILIZATION.md`.
