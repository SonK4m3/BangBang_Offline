# Core Scenario Message Catalog

This is a verified partial catalog for navigation, not a complete Sixcube protocol specification. Numeric IDs are decimal. C2S means client-to-server; S2C means server-to-client. Field details are only listed where the matching encoder/decoder and handler were inspected.

| Scenario | Direction / message | Meaning and evidence |
| --- | --- | --- |
| Browser login | HTTP request/response, not a Sixcube game packet | `server/app.py:Handler` auth/session routes and `auth_store.Store`; do not describe Phase 1 browser login as Godot or native engine auth. |
| HTML5 transport | WebSocket `/html5/ws?role=AUTH|GATE|CHAT` | `server/html5_bridge.py:handle_websocket`, `NativeGuard`; maps browser roles to separate fixed-loopback TCP connections. |
| Legacy game authentication | AUTH C51/C52 and GATE C52/C61 handshakes | `server/sixcube_server.py:_client_handler` role-specific branches; exact payload variants are role-dependent. |
| Managed room control | GATE C600 create, C601 join, C602 room operation, C610 ready/selection start, C215 tank selection, C614 lock | `MultiplayerGate.handle` decodes/validates and calls `RoomHub`; room replies/notices use the extension request/reply constants 60006/60007 in `multiplayer_rooms.py`. This path is an existing repository extension. |
| Match load and entry | C605 load progress, C552 battle enter | Both bind progress/entry to the current scene/profile in `MultiplayerGate.handle`; shared entry uses `BattleService.entry`. Legacy entry has corresponding branches in `sixcube_server.py`. |
| Movement | GATE C501 movement request → S1564 scene update movement vector; S1554 stop/snap | Client encoder `combat_protocol.js:encodeMoveForward`; server dispatch in `MultiplayerGate`/`BattleService` or legacy `_client_handler`; S1564 codec in `scene_protocol.js`. C501 layout: `u16 startX, u16 startY, u8 direction, u32 sceneId`. |
| Skill/fire input | GATE C503 use skill; C510 auto-bullet response; C514 cached aim | Encoders in `www/html5/combat_protocol.js`; shared worker validates message and minimum payload shape, then authoritative action handler processes it. Not every tank implements every message. |
| Battle exit | C509 exit, C512 surrender/settings path; C613 finished-match exit | Shared path validates active status/scene/finished state in `MultiplayerGate.handle`; legacy handler has separate validation/settlement. |
| Match snapshot/state | S1550 self actor, S1551 other actors, S1552 scene actor add, S1564 scene update | Layouts are decoded by `www/html5/scene_protocol.js`; combat state reduction in `combat_state.js`. |
| Return to lobby | S1707 exit player and S1017 back to main on legacy path; room extension reply/snapshot on managed path | See `server/sixcube_server.py` exit branch and `multiplayer_gate.py`/`multiplayer_rooms.py`. Paths differ by mode. |

## Protocol change procedure

For any added/changed message, identify direction, role, framing, exact field layout, encoder, decoder, bridge allowlist/body validation and authoritative handler. Preserve ordering and trailing-byte rules where documented. Add focused compatibility tests if available; the baseline has no general protocol test suite. Verify the actual flow with a scoped live scenario. Do not invent IDs/layouts from this catalog.
