# Repository Code Map

Use the listed entry point, then follow its collaborators. This map identifies likely source owners; it does not imply every branch or mechanic is covered by automated tests.

| Domain | Entry points and responsibilities | State/dependencies | Verification |
| --- | --- | --- | --- |
| HTTP login/session | `server/app.py:Handler` (`do_GET`, auth routes); `server/auth_store.py:Store.login`, `session_from_cookie`, `logout_cookie` | SQLite session rows; browser cookie/token | `npm run verify`; inspect isolated run artifacts |
| Browser composition and lobby | `www/html5/index.html`, `www/html5/app.js`, `www/html5/net.js` | DOM, AUTH/GATE/CHAT clients, room and profile UI | `npm run build:web`; `npm run verify` |
| WebSocket transport | `server/html5_bridge.py:handle_websocket`, `NativeGuard`, `SessionLease` | Authenticated role-specific bridge to fixed loopback TCP | `npm run verify`; source-level guard review |
| Sixcube framing and dispatch | `server/sixcube_server.py:_client_handler`, `_frame`, `_pop_frames` | Per TCP connection/session; dispatches login, lobby, gameplay and cleanup | `npm run verify`; no standalone tracked protocol suite in baseline |
| Rooms and lobby presence | `server/multiplayer_rooms.py:RoomHub`; `server/multiplayer_gate.py:MultiplayerGate.handle`, `poll` | Process-local seats, membership, readiness, reservations; SQLite profile state stays separate | `npm run verify` exercises the Phase 1 two-client route |
| Shared multiplayer match | `server/multiplayer_battle.py:BattleService`, `Match`, `_tick`, `_handle`, `_persist`, `disconnect`, `close` | One service worker serializes each shared match's input/tick/persistence; per-profile mailboxes | `npm run verify` covers the existing shared match smoke and shutdown/recovery |
| Solo/local battle and match entry | `server/sixcube_server.py` battle entry and C501/C503/C510/C514 handlers; `server/battle_entry.py:entry_packets` | Connection session and its `BattleArena` | Existing browser smoke covers shared multiplayer; broader solo modes need focused checks |
| Simulation and collision | `server/battle_runtime.py:BattleArena`, `TankActions`; `server/battle_map.py:BattleMap`; `server/combat_geometry.py` | Python authoritative actors, clocks, events, projectiles and geometry | No general tracked test suite; verify affected mode and native/Python parity |
| Tank/combat rules | `server/*_actions.py`, `server/combat_math.py`, `server/combat_protocol.py`, mode modules such as `server/pk_rules.py` | Server simulation; packet definitions are shared compatibility boundary | Trace action, packet schema, client reducer; run focused gameplay scenario |
| Client battle input/state/render | `www/html5/battle_input.js:BattleInput`; `combat_state.js:beginPredictedStep`, `applyCombatPacket`; `battle_view.js:BattleView` | Client input and presentation; server state remains authoritative | `npm run build:web`; for live behavior `npm run verify` where scenario applies |
| Packet codecs | `www/html5/sixcube.js`, `protocol.js`, `scene_protocol.js`, `combat_protocol.js`, feature `*_protocol.js`; matching server modules | Length-prefixed binary frames and role-aware protocol | Test both directions when schema changes; there is no general protocol test command in baseline |
| Persistence/checkpoint/recovery | `server/storage.py:connection`, `save_world`, `backup`; `server/battle_persistence.py:dump_arena`, `restore_arena`; `multiplayer_battle.py:_recover` | SQLite, profile context and versioned data-only arena checkpoint | Use isolated DB; `npm run verify` tests restart/recovery for its scenario |
| Native acceleration | `server/cpp_backend.py`; `server/native/` | Optional verified native geometry/checkpoint acceleration; Python fallback in auto mode | `npm run doctor`; inspect manifest/source parity when native code changes |
| Development harness | `package.json`, `dev/bootstrap.mjs` | Isolated DB copy, state directory, browser profiles, logs/screenshots/evidence | `npm run doctor`, `npm run build:web`, `npm run verify`, `npm run dev:stop` |
| Admin gift-mail UI | `server/admin_buff.py`, `server/admin_buff_launcher.py`, `www/admin/buff/` | Explicitly enabled loopback operator key and scoped sessions | Keep credentials private; inspect admin protections and use isolated DB |
| Assets and audio | `www/rez/`, `www/html5/assets_*`, `www/html5/battle_assets.js`, `m6_audio.js` | Packed resources, derived indexes and browser audio | Preserve exact bytes; check referenced assets in browser for visual/audio changes |

## Navigation notes

- `server/sixcube_server.py` is a large integration module. Find the dispatch path before editing; newer room/match flows are delegated to `MultiplayerGate` when that connection is managed.
- The shared `BattleService` path and the single-connection/solo arena path are distinct. Do not generalize a shared-room lifecycle rule to every mode without checking the caller.
- Feature modules under `www/html5/` and tank action modules under `server/` are numerous. Search for the specific handler/schema and inspect both producer and consumer rather than reading every module.
- There is no Godot scene tree. The client uses HTML/DOM and canvas layers.
