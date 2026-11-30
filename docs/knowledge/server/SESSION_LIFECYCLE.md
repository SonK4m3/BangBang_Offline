# Session and Connection Lifecycle

## Login and WebSocket roles

The browser's HTTP routes in `server/app.py:Handler` use `auth_store.Store` for login/session data in SQLite. The HTML5 bridge accepts `/html5/ws?role=AUTH|GATE|CHAT`; `SessionLease` verifies session/token/profile association, while `NativeGuard` validates framing, role-specific message allowlists and supported payload shapes. The bridge connects to a fixed loopback Sixcube TCP listener rather than accepting a client-selected destination. Each role uses its own logical connection.

## Native TCP handling

`server/sixcube_server.py:_serve` accepts TCP clients and starts a per-connection `_client_handler` thread. The handler discovers AUTH/GATE/CHAT role from the protocol handshake, owns transient session and connection state, and processes incoming length-prefixed frames. Managed room traffic is delegated to `MultiplayerGate`; legacy/single-player flows remain in the handler. Handler cleanup closes its SQLite context/sockets and performs the correct room/match disconnect path. Review its `finally` block before changing cleanup.

## Disconnect, reconnect, shutdown

- Managed multiplayer presence and reconnect grace are coordinated by `RoomHub` and `BattleService`; they are process-local and are not a distributed session registry.
- Shared battle input and checkpoint work is serialized on the service worker. Disconnect and leave can change durable match state; follow `BattleService._disconnect`, `_leave`, `_persist` and room detach callers.
- Phase 1 development shutdown passes a stop event through `app.main`, drains the TCP listener and handlers, closes the shared battle worker, propagates cleanup errors, and only then emits the runner's drain marker. The runner expects clean process/port exit; forced cleanup is a failed graceful shutdown.
- Use `npm run verify` to reproduce the documented lifecycle and same-isolated-database recovery scenario. Do not use the bundled SQLite database for experiments.

Current runtime facts are described in `docs/NETWORKING.md` and `docs/PHASE_1_1_STABILIZATION.md`; those reports only establish their recorded scenarios.
