# Gameplay

## Current behavior (as-is)

The player opens the HTML client, logs in, synchronizes a character and garage, then uses lobby/room UI to select a tank or enter a match. Current server code includes bot practice/configuration, multiplayer room coordination, PvE, world-boss activity, ranked-match support and many tank-specific combat abilities. Exact modes and availability depend on the native protocol handlers and map/configuration tables; the README describes the supported player flow.

## Runtime model

Detailed flow references: [match lifecycle](knowledge/gameplay/MATCH_LIFECYCLE.md) and [movement/prediction](knowledge/gameplay/MOVEMENT.md).

- The GATE connection's `_client_handler` owns its session state, current room/battle, selected character, and per-connection inboxes. It processes protocol messages and calls periodic work such as room polling, activity synchronization, battle ticks, and persistence checkpoints.
- `BattleArena` in `server/battle_runtime.py` holds combat actors, map geometry, projectiles, event ordering and outcomes. Tank-specific behavior is delegated to action classes loaded by `tank_action_classes()`; bot behavior is divided among `bot_*` modules.
- `server/battle_entry.py` builds entry/snapshot packets. `server/battle_persistence.py` serializes and restores arena state. `server/battle_map.py`, `battle_levels.py`, combat math/protocol modules and mode modules supply supporting rules.
- The browser client parses authoritative packets into state and renders them through `BattleView`, canvas drawing, HUD and effects/audio collaborators. Input is sent as protocol messages. Timers and animation frames in JavaScript are presentation/transport machinery; they do not replace the server's match rules or settlement.
- `www/html5/index.html` is a DOM layout with panels and canvases, not a set of Godot scenes/nodes. There is no player/entity node hierarchy to inspect.

## Where to start changing behavior

| Change | Starting points |
| --- | --- |
| Tank skill/combat rule | `server/*_actions.py`, then `battle_runtime.py`, combat protocol/math and packet encoding |
| Map collision or movement | `battle_map.py`, `combat_geometry.py`, `battle_runtime.py`; check native accelerator parity |
| Bot practice | `bot_setup.py`, `bot_ai*.py`, `bot_policy.py`, `server/sixcube_server.py` |
| Match entry/restore | `battle_entry.py`, `battle_persistence.py`, `_client_handler` in `sixcube_server.py` |
| Battle visuals/input/audio | `www/html5/battle_view.js`, `battle_input.js`, `battle_assets.js`, `m6_audio.js`, and focused feature modules |
| Lobby, garage or account UX | `www/html5/app.js`, `m8_*` and `m81*` through `m813*` feature modules; pair with the server protocol handler |

Treat packet IDs and payload layouts as compatibility contracts. When a mechanic changes, trace both the authoritative server behavior and the corresponding client interpretation; do not infer a feature from UI controls alone.
