# Tests — tracked characterization suite (Phase 3B.0–3B.3)

These are **characterization** tests: they pin the current behavior of small,
high-risk boundaries so later hardening work can show an exact before/after
diff. They do not claim gameplay, protocol, persistence, concurrency or browser
coverage beyond the listed files, and they are not a coverage percentage.

## Commands

```powershell
npm run test:unit       # Python + Node
npm run test:unit:py    # Python stdlib unittest only
npm run test:unit:node  # Node built-in test runner only
```

No package installation is needed: Python uses the bundled runtime
(`runtime/python/python.exe`) and Node uses the installed Node 24 runner.

## Scope

| File | Boundary |
| --- | --- |
| `tests/python/test_frames.py` | Sixcube frame encode/reassembly and policy-probe handling (`server/sixcube_server.py`) |
| `tests/python/test_combat_protocol.py` | Combat packet byte layouts and stop conversion (`server/combat_protocol.py`) |
| `tests/python/test_storage_guard.py` | SQLite schema-version guard, FK pragma, transaction and helpers (`server/storage.py`) — temp DBs only |
| `tests/python/test_checkpoint_codec.py` | Data-only checkpoint accept/reject behavior (`server/battle_persistence.py`) |
| `tests/python/test_http_security.py` | Asset-path confinement, TLS verification, JSON body bound, bind policy and loopback peer policy (`server/app.py`, `server/policy.py`, `server/sixcube_server.py`) — Phase 3B.1 |
| `tests/python/test_auth_hardening.py` | PBKDF2 storage and legacy upgrade, explicit provisioning, login throttling and test-account gate (`server/auth_store.py`) — Phase 3B.1, temp DBs only |
| `tests/python/test_framing_policy.py` | Strict framing parity: native/bridge reject lengths below 8 without byte-dropping, partial frames retained (`server/sixcube_server.py`, `server/html5_bridge.py`) — Phase 3B.2 |
| `tests/python/test_worker_resilience.py` | Bounded worker call timeout/cancellation, queue-full input visibility, failed-match retirement bound (`server/multiplayer_battle.py`) — Phase 3B.2 |
| `tests/python/test_lifecycle_grace.py` | Documented reconnect/loading/worker/failed-match bounds and hub grace default (`server/multiplayer_rooms.py`, `server/multiplayer_battle.py`) — Phase 3B.2 |
| `tests/python/test_protocol_inventory.py` | Source-derived protocol inventory matches the committed JSON, seeded dispatch/bridge-role drift is detected, client combat outbound IDs stay within GATE (`dev/protocol_inventory.py`) — Phase 3B.3 |
| `tests/python/test_tank_parity.py` | Three tank registries agree (91/91/91), seeded missing-ID and count drift are detected (`dev/tank_parity.py`) — Phase 3C |
| `tests/python/test_client_composition.py` | Transport-chain depth, BattleView size and dual room-control families match the committed composition inventory (`dev/client_composition.py`) — Phase 3C.2 |
| `tests/python/test_trace_metadata.py` | Dev protocol trace carries room ID and match tick without a wire change (`server/multiplayer_battle.py`) — Phase 3C.2/HB-16 |
| `tests/node/test_frames.test.mjs` | Browser stream handshake/frame parsing (`www/html5/sixcube.js`) |
| `tests/node/test_state_comparator.test.mjs` | Inspector identity/fallback/missing/tolerance semantics (`dev/inspector/state-comparator.mjs`) |

## Deliberate limits

- No server, browser, database file, network or `data/bangbang.sqlite3` access.
- Python tests import server modules read-only; any native-accelerator log lines
  on stderr are expected and do not affect results.
- Node imports the browser ES module via Node 24 syntax detection; a
  `MODULE_TYPELESS_PACKAGE_JSON` warning is expected.
- Full protocol/domain/concurrency/gameplay coverage remains a Phase 3B/3C gap
  tracked in `docs/audits/HARDENING_BACKLOG.md`.
- Browser-level mid-match disconnect/reconnect is not automated yet; Phase 3B.2
  covers the server-side bounds by unit tests and documents the gap.
- The Phase 3B.3 persistence benchmark measures write behavior but is not a
  correctness test; it runs only on demand (`npm run bench:persistence`).
