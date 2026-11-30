# Networking

## As-is transport

The packaged launcher starts HTTP on an available `127.0.0.1` port and a native Sixcube TCP server on an available loopback port (normally 49119). The HTML5 client loads from the same HTTP origin, logs in over HTTP, and opens `/html5/ws?role=AUTH|GATE|CHAT`. Each WebSocket maps to a fixed loopback TCP connection; the client cannot select an arbitrary TCP destination. TCP listener code accepts sockets and creates a handler thread for each.

The legacy binary protocol uses length-prefixed frames. A WebSocket message is not itself a protocol frame: `www/html5/sixcube.js` reassembles the stream and `server/html5_bridge.py` parses and relays WebSocket frames. AUTH, GATE and CHAT are separate logical roles/connections. GATE carries most lobby, character, inventory, room and battle traffic. Message IDs and payload codecs are distributed across `protocol*.js`, `*_protocol.py`, `sixcube_server.py`, and feature modules.

## Identity, authority and validation

- HTTP login stores sessions in SQLite. The WebSocket bridge checks the cookie, same-origin request, requested role, WebSocket version, and the session lease; it rechecks session validity while the connection is active.
- `NativeGuard` applies role/message allowlists and payload/ownership validation at the WebSocket boundary. Native handlers still validate character ownership, current room/match state, game rules and transactions. The browser is a renderer/input client, not the authority for rewards, inventory, combat outcomes or account state.
- The local admin-buff API has a separate generated operator key and sessions; source checks the actual peer is loopback, restricts Host/Origin, requires CSRF protection for mutations and uses preview/confirm operations.
- Use parameterized SQLite queries and domain transaction helpers when adding persistence. Preserve idempotency/receipt and preview/confirm patterns in economy/admin operations.

## Network scope and limitations

The supported package is single-machine local play. The launcher explicitly binds loopback and uses `--html5-local`; the README explains that changing bind to `0.0.0.0` is insufficient for LAN because the client uses secure-context browser APIs and the packaged mode does not provide trusted HTTPS. `server/app.py` has broader defaults when run directly, so use explicit loopback settings for local development. Existing room coordination code does not by itself make the packaged distribution a supported LAN deployment.

## Protocol change checklist

The [core scenario message catalog](knowledge/protocol/MESSAGE_CATALOG.md) and [state synchronization flow](knowledge/protocol/STATE_SYNCHRONIZATION.md) provide scoped source navigation; neither is an exhaustive protocol specification.

1. Find the message ID, encoder/decoder and server handler on both sides.
2. Check `NativeGuard` role/message and payload validation where the request crosses WebSocket.
3. Verify account/character ownership and match/room phase in the authoritative handler.
4. Preserve frame boundaries, ordering, transaction/idempotency rules, and disconnect behavior.
5. Add reproducible protocol-level tests before relying on manual play; no tracked protocol test suite currently exists.
