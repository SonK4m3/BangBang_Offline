# Architecture

## As-is architecture

For task-oriented source navigation and ownership, see [the codebase knowledge index](knowledge/INDEX.md), [code map](knowledge/CODE_MAP.md), [state ownership](knowledge/STATE_OWNERSHIP.md) and [system invariants](knowledge/SYSTEM_INVARIANTS.md).

The JavaScript ES module client uses DOM UI, WebGL or Canvas2D for battle rendering, and Web Audio for sound. Python 3.13 runs the standard-library HTTP server, the WebSocket relay, and the Sixcube TCP listener. SQLite holds persistent data. Optional C++ binaries accelerate geometry and snapshot encoding. The Python server owns simulation and room state. The browser submits input, renders authoritative packets, and predicts selected local movement for presentation. No Godot project or engine is present.

```mermaid
flowchart TD
  Bat[Choi_Ngay.bat] --> Launcher[portable_launcher.py]
  Launcher --> App[app.py: HTTP server and startup]
  Browser[www/html5 client] -->|HTTP, login, assets| App
  Browser -->|WebSocket AUTH / GATE / CHAT| Bridge[html5_bridge.py]
  App -->|static/API routes| WWW[www/ and admin routes]
  Bridge <-->|binary relay over loopback| TCP[sixcube_server.py]
  TCP --> Handler[_client_handler per TCP connection]
  Handler --> Features[account, inventory, mail, guild, modes, bots]
  Handler -->|managed GATE| Gate[multiplayer_gate.py]
  Gate --> Hub[multiplayer_rooms.py: RoomHub]
  Gate -->|shared room| Worker[multiplayer_battle.py: BattleService]
  Worker --> Arena[battle_runtime.py: BattleArena]
  Handler -->|legacy or solo path| Arena
  Arena --> TankActions[tank-specific *_actions.py]
  Handler --> Storage[storage.py + battle_persistence.py]
  Storage --> DB[(data/bangbang.sqlite3)]
  Arena -. optional geometry/checkpoint acceleration .-> CPP[cpp_backend.py + server/native]
```

GitNexus confirms `Handler.do_GET` calls `html5_bridge.handle_websocket` and that `app.main` initializes storage, characters, guilds, offline mail, boss state, and starts the side servers. It does not produce a static call path from `app.main` to `_client_handler`: the actual boundary is socket accept plus per-client thread creation in `sixcube_server.py`.

### Components and entry points

- **Package boot:** `Choi_Ngay.bat` → `server/portable_launcher.py:main()` → `server/app.py:main()`.
- **HTTP edge:** `server/app.py` subclasses `SimpleHTTPRequestHandler`. It serves static files, `/api/login`/session routes, bot setup endpoints, protocol-compatible HTTP endpoints, `/health`, and `/api/admin/*`.
- **Browser transport:** `www/html5/app.js` composes the page; `www/html5/net.js` opens native-role WebSockets and parses the binary stream. `server/html5_bridge.py` checks session/origin/role and frame rules, then relays to a fixed loopback TCP destination; it does not implement game rules.
- **Native protocol server:** `server/sixcube_server.py` accepts TCP connections, starts one handler thread per connection, keeps connection/session state, dispatches protocol messages, and emits game packets.
- **Room and match coordination:** `server/multiplayer_gate.py` coordinates room presence/readiness and shared multiplayer state. Feature modules are called from the native protocol handler.
- **Gameplay:** `server/battle_runtime.py` owns `BattleArena`; maps, combat math/protocol, participants, modes, and tank-specific `*_actions.py` split supporting logic.
- **Persistence:** `server/storage.py` selects the SQLite database and profile context; domain modules persist inventory, accounts, mail, guilds, modes and progression. `server/battle_persistence.py` encodes/restores arena snapshots.
- **Acceleration:** `server/cpp_backend.py` verifies source/build hashes and ABI before loading native geometry/checkpoint code. Python is the fallback in `auto` mode; combat decisions remain in Python.

### Web UI structure instead of scenes

There is no engine scene tree. `www/html5/index.html` defines DOM panels and two canvases (`battle-canvas`, `battle-overlay`). `app.js` controls lobby/room/selection UI, `battle_view.js` owns battle presentation and input/render collaborators, and feature modules under `www/html5/` provide protocol, state, account, guild, PvE, assets, effects and UI behavior. `sprite_surface.js` prefers WebGL and falls back to Canvas2D. Ruffle 0.7.1 is vendored for SWF compatibility, not as a Godot plugin.

## To-be architecture — proposal only

No target architecture is implemented or approved. A low-risk direction for future development would retain the wire protocol and SQLite behavior while introducing explicit seams around transport, protocol dispatch, domain use cases, and storage. First characterize current packet behavior with tests; then extract cohesive subsystems from `sixcube_server.py` behind stable interfaces. Keep authoritative gameplay and validation on the server. Do not migrate engines, databases, or networking until product scope and compatibility requirements are decided.
