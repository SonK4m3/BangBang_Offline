# Protocol contract inventory and drift check (Phase 3B.3 / HB-07)

**Status:** implemented 2026-11-30. **No production behavior change.**
**Generator/checker:** `dev/protocol_inventory.py` · **Committed inventory:**
[`PROTOCOL_INVENTORY.json`](PROTOCOL_INVENTORY.json)

## What it does

The inventory is derived from current source, not hand-maintained:

| Source | Extracted contract |
| --- | --- |
| `server/sixcube_server.py` | dispatch comparisons (`mid == ...`, `mid in (...)`) and native server-emitted frames (`_frame(...)`) |
| `server/html5_bridge.py` | role/message allowlists (`AUTH`, `GATE`, `CHAT`) and bridge dispatch/validation comparisons |
| `www/html5/combat_protocol.js` | client outbound frame IDs (`encodeFrame`/`frame`) and decoder `case` labels |
| `www/html5/m8133*_protocol.js` | economy/rooms/mail/shop request IDs (`encodeFrame(CONSTANT)`) |

The JSON file records, per source, the message IDs and the source lines where
they were found. It is intentionally an inventory, not a schema registry or a
code generator.

## Commands

```powershell
npm run inventory:check   # fail when source differs from the committed inventory
npm run inventory:write   # review + rewrite the committed inventory
```

A drift failure lists added/removed IDs per source (and per bridge role). Any
change to dispatch, bridge allowlists, client encoders/decoders or protocol
module constants therefore requires an explicit review and inventory update.
Code generation remains a separate, later decision.

## Parity rules currently enforced

1. Source-derived inventory must exactly match the committed JSON.
2. Every client combat outbound ID (`501, 503, 510, 514, 613`) must be accepted by
   the bridge GATE role.
3. Bridge roles and native server emit inventories must be non-empty.

Current derived counts (2026-11-30): native dispatch 58 IDs, native emit 23 IDs;
bridge dispatch 80 IDs; bridge roles AUTH 2 / CHAT 2 / GATE 82; client combat
outbound 5 / inbound 28; economy/rooms/mail/shop outbound 1 each.

## Evidence

- `npm run inventory:check` → `inventory check PASS`.
- `tests/python/test_protocol_inventory.py` → committed inventory matches source;
  a seeded dispatch drift and a seeded bridge-role drift are both detected; client
  combat outbound IDs are within GATE.
- Both-endpoint codec tests: `tests/python/test_frames.py`,
  `tests/python/test_combat_protocol.py`, `tests/node/test_frames.test.mjs`.
- 3B.3 adds no runtime code; fresh verify/movement attempts on a loaded host
  failed with CDP/roster timeouts, so the applicable runtime evidence for the
  unchanged runtime is the 3B.2 gate set (verify `9c3491fb…` PASS, movement
  `5e745a03…` PASS). See `docs/PHASE_3B_3_REPORT.md` §6.

## Limitations

- Extraction is static/pattern-based for JavaScript (documented patterns), so a
  new encoding style may need a small extractor extension; the drift check then
  fails and forces the update.
- Not all legacy messages are catalogued; the inventory reflects IDs found in the
  listed source files only. Unscoped protocol areas stay in `MESSAGE_CATALOG.md`
  as before.
- No wire behavior is generated or changed by this tool.
