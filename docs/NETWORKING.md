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

The supported package is single-machine local play. The launcher explicitly binds loopback and uses `--html5-local`; the README explains that changing bind to `0.0.0.0` is insufficient for LAN because the client uses secure-context browser APIs and the packaged mode does not provide trusted HTTPS. `server/app.py` now defaults to loopback and requires `--allow-non-loopback` for any broader bind (Phase 3B.1), so use that explicit opt-in only for local development experiments. Existing room coordination code does not by itself make the packaged distribution a supported LAN deployment.

## Framing and malformed-input policy (Phase 3B.2)

Canonical native frame: **u16 length (8..65535) + u16 message id + u32 flags + payload**. The Flash policy request (`<policy-file-request/>\x00`) is the only accepted non-frame request.

- `server/sixcube_server.py:_pop_frames` rejects a length below 8 with `ValueError`; it keeps a partial frame buffered and never deletes bytes to resynchronize. The per-connection handler closes the connection through its normal cleanup path.
- `server/html5_bridge.py:NativeGuard.feed` performs the same length check at the WebSocket boundary and raises `WebSocketError` before role/payload validation.
- `www/html5/sixcube.js` rejects lengths outside 8..65535 and buffer overflow; Node tests pin those cases.
- Debug packet logging (`_dump`) tolerates arbitrary recv chunk boundaries; malformed-stream rejection belongs to the reassembled parser, not the logger.

The parser policy is intentionally strict: valid frames and protocol semantics are unchanged, but malformed lengths no longer trigger silent byte-dropping/resynchronization. Tests: `tests/python/test_frames.py`, `tests/python/test_framing_policy.py`, `tests/node/test_frames.test.mjs`.

## Protocol change checklist

The [core scenario message catalog](knowledge/protocol/MESSAGE_CATALOG.md) and [state synchronization flow](knowledge/protocol/STATE_SYNCHRONIZATION.md) provide scoped source navigation; neither is an exhaustive protocol specification.

1. Find the message ID, encoder/decoder and server handler on both sides.
2. Check `NativeGuard` role/message and payload validation where the request crosses WebSocket.
3. Verify account/character ownership and match/room phase in the authoritative handler.
4. Preserve frame boundaries, ordering, transaction/idempotency rules, and disconnect behavior.
5. Add reproducible protocol-level tests before relying on manual play; the tracked Phase 3B.0/3B.2 suite covers framing, combat packet bytes, checkpoint codec and state-comparator contracts, but not all messages or live flows.
