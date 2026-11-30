# Match Lifecycle

## Managed multiplayer room path (as-is)

1. A GATE connection is authenticated and `_client_handler` creates/uses a `MultiplayerGate` for managed room messages.
2. `MultiplayerGate.handle` routes room create/join/ready/team/selection/lock requests to process-local `RoomHub` (`server/multiplayer_rooms.py`). Room phase, membership and seat revisions live in the hub; each connection retains its own session state.
3. Once selection/ready conditions are met, `MultiplayerGate._start_claim` snapshots the selected human state and starts a match through `BattleService.start`. A match has its own identity, arena, phase, clock, connected/entered sets and per-profile mailboxes.
4. Client load progress (605) and battle enter (552) are correlated to the connection's current scene. `BattleService.entry` builds the entering client's authoritative snapshot. The worker opens the shared input barrier only after the room is ready.
5. Each authenticated participant submits allowed input through `BattleService.submit_input`; `_handle` checks that profile belongs to an active, connected, entered match, checks message and basic payload length/slot constraints, then the shared worker advances the room once and serializes its inputs/tick. Full game rules remain in the arena/action code.
6. Committed packets are published to per-profile queues and drained/presented by the GATE owner. A client leave request (509/512/613 path) is checked against match/scene/finished status; `MultiplayerGate._leave` coordinates detach/forfeit and return to lobby.
7. Disconnect enters the reconnect/grace policy in `RoomHub`/`BattleService`. On process shutdown, the GATE handlers drain, the app closes the shared service and its worker, and unfinished matches are recovered from persisted state on restart.

Primary source: `server/multiplayer_gate.py:MultiplayerGate.handle`, `_start_claim`, `_leave`, `disconnect`; `server/multiplayer_rooms.py:RoomHub`; `server/multiplayer_battle.py:BattleService.start`, `_start`, `_loaded`, `_entry`, `_tick`, `_handle`, `_disconnect`, `_leave`, `_recover`, `close`.

## Solo/local path is different

The legacy GATE handler can create `BattleArena` directly and store it in that connection's `session_state['battle']['actions']`. It processes load/entry, messages and checkpoints in `server/sixcube_server.py:_client_handler`. Do not assume the shared worker/reconnect behavior applies to solo PvE, world boss, or every legacy mode.

## Grace and timeout bounds (Phase 3B.2)

| Bound | Value | Source | Effect |
| --- | --- | --- | --- |
| Room-hub reconnect grace | 120 s | `server/multiplayer_rooms.py:RECONNECT_SECONDS` | A disconnected seat can reconnect before the room reports `peer_grace_expired`. |
| Battle disconnect grace | 120 s | `server/multiplayer_battle.py:DISCONNECT_GRACE` | Offline participants get the same grace before detach/forfeit handling. |
| Loading barrier timeout | 20 s | `server/multiplayer_battle.py:LOADING_TIMEOUT` | A room that never finishes loading opens the barrier instead of waiting forever. |
| Synchronous worker call | 30 s | `server/multiplayer_battle.py:COMMAND_TIMEOUT_SECONDS` | A GATE thread waiting on the shared worker fails instead of blocking indefinitely; a timed-out queued command is marked cancelled. |
| Failed-match retirement | 30 s after first tick/persist error | `server/multiplayer_battle.py:FAILED_MATCH_RETIRE_SECONDS` | A match stuck in a storage/tick error is abandoned with a lobby notice rather than refusing input forever. |

`/html5/ws` GATE reconnects are represented by a new authenticated WebSocket plus `RoomHub` seat reconnect; the server-side grace logic is covered by constants/unit tests, but a browser-level mid-match disconnect/reconnect scenario is **not** automated yet (Phase 3B.2 gap; candidate for 3B.3/3C).

## Evidence and caveats

The Phase 1 `npm run verify` scenario covers two authenticated browser clients through room join, match entry, remote movement observation, guest exit, server drain and same-DB restart/recovery on an isolated copy. It does not verify all match modes, all disconnect timings, ranked settlement, combat, or every recovery edge case.
