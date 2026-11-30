# State Ownership

Ownership below is derived from the current implementation. It distinguishes authoritative state from client presentation and durable state; it is not a proposal for future architecture.

| State | Owner/source of truth | Client or persistence role | Evidence and boundary |
| --- | --- | --- | --- |
| Login/session identity | Server `auth_store.Store` and SQLite session rows | Browser presents cookie/token; bridge validates the lease | `server/auth_store.py:Store`; `server/html5_bridge.py:SessionLease`, `NativeGuard` |
| Lobby/room membership and seat/readiness | Process-local `multiplayer_rooms.RoomHub` for managed rooms; legacy/single-player paths also maintain connection session state | Client displays snapshots/notices and submits requests | `server/multiplayer_rooms.py:RoomHub`; `server/multiplayer_gate.py:handle`, `poll` |
| Shared match phase, clock, actor state and simulation | `multiplayer_battle.BattleService` worker owns the `Match`/`BattleArena` and serializes input/ticks | Browser receives packets and renders; it cannot settle outcomes | `server/multiplayer_battle.py:_run`, `_execute`, `_tick`, `_handle`, `_fanout` |
| Solo/local match state | The owning GATE connection's `session_state['battle']['actions']` (`BattleArena`) | Browser receives packets and may predict local movement presentation | `server/sixcube_server.py:_client_handler`; `server/battle_runtime.py:BattleArena.handle` |
| Player movement input | Browser `BattleInput` captures keys/pointer; server validates/applies movement | Browser may predict one local step for presentation; snapshots/stops reconcile | `www/html5/battle_input.js`; `combat_state.js:beginPredictedStep`, `handleMove`; `server/battle_runtime.py:TankActions` |
| Actor coordinates, collision, damage, combat outcome | Server arena/action rules; shared rooms are serialized by `BattleService` | Client interpolates packet-derived motion and displays effects | `server/battle_runtime.py:TankActions.handle`, `BattleArena.handle`; `server/battle_map.py:BattleMap.walk_end`; `server/combat_protocol.py`; `www/html5/combat_state.js` |
| Camera, canvas drawing, HUD and sound | Browser presentation | Derived from client state and view controls; not persisted as match authority | `www/html5/battle_view.js`, `sprite_surface.js`, `m6_audio.js` |
| Account, inventory, progression and world persistence | SQLite through domain/storage transaction code | Browser requests/actions and displays replies | `server/storage.py:connection`, `save_world`; domain stores and `server/sixcube_server.py` handlers |
| Arena checkpoint | Server serializes a data-only versioned representation; shared match worker owns live shared-room checkpoint writes | Checkpoint is restored by server recovery; clients do not write it | `server/battle_persistence.py:dump_arena`, `restore_arena`; `multiplayer_battle.py:_persist`, `_recover`; `sixcube_server.py:checkpoint` |
| Native acceleration result | Optional C++ helpers may compute selected geometry/encoding; Python orchestration and rules own behavior | Client does not call the native component | `server/cpp_backend.py`; `server/native/` |

## Movement boundary

For a local predicted step, the browser checks a candidate against its local geometry and animates a 24-pixel step, then sends C501 movement input. That prediction is provisional: it does not authorize the move. The server's `TankActions`/map geometry clamps and clips movement and publishes authoritative movement data; packet reducers animate observed positions. Client geometry can reject a move locally, but server collision/rules decide the accepted result. Exact behavior varies by mode and action; inspect the actual handler when changing a mechanic.

## Scope caveats

- Managed multiplayer rooms and solo/local battle flows use different coordination paths.
- The room hub and shared battle service are process-local, not a distributed authority or database-backed matchmaking service.
- A checkpoint is persisted server data, not a live client snapshot API.
