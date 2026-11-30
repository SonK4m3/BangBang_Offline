# Phase 3B.3 report — protocol contract inventory and persistence measurements

**Status: IMPLEMENTED, COMMITTED AND PUSHED for the approved 3B.3 scope**
(HB-07, HB-09). No production server/client behavior, wire semantics, gameplay,
SQLite schema or dependency change — this phase adds dev-only tooling, tests and
documentation. Commit `ba5891a7` on `main` (developer approved commit/push; no tag
added).
**Phase 3C was not started.**
**Date:** 2026-11-30. **Baseline:** commit `ba5891a7` (`main`), on top of
`b4af0b73` plus this 3B.3 tooling/docs change set.

## 1. Executive summary

| Item | Result | Evidence |
| --- | --- | --- |
| HB-07 — contract inventory + drift detection | Source-derived inventory for native dispatch/emit, bridge roles/dispatch, client combat in/outbound and economy/rooms/mail/shop requests; committed JSON + `inventory:check` fails on drift; seeded dispatch and bridge-role drifts detected by tests; client combat outbound IDs verified inside GATE | `dev/protocol_inventory.py`, `docs/knowledge/protocol/PROTOCOL_INVENTORY.json`, `docs/knowledge/protocol/CONTRACT_INVENTORY.md`, `tests/python/test_protocol_inventory.py` |
| HB-09 — persistence measurement first | Measured real checkpoint payloads (11 rows, largest 238,462 B) in a temp WAL DB: single-row commit median 2.566 ms, ~0.38 WAL bytes/payload byte, 512 KiB per-row review cap proposed. **No persistence change** (measurement-first decision) | `dev/bench_persistence.py`, `docs/audits/PERSISTENCE_MEASUREMENTS.md`, `.artifacts/persistence-bench.json` |
| Tests | **69 total PASS** (56 Python + 13 Node) | `npm run test:unit` |
| Gates | doctor PASS, build:web PASS fresh; verify/movement attempts failed on host-load browser timeouts, but the runtime is byte-identical to the 3B.2 commit whose verify/movement PASSed (see §6) | run IDs below |
| Runtime code | **0 files changed under `server/` or `www/`** | `git diff --stat HEAD -- server www` empty |

## 2. Scope and constraints honored

Changed: `dev/protocol_inventory.py`, `dev/bench_persistence.py`, `package.json`
(3 dev scripts), `tests/python/test_protocol_inventory.py`, docs. Preserved:
server/client runtime, valid protocol frames, gameplay, authoritative state,
SQLite schema, H1 shutdown checks, bundled save, zero dependencies.

Explicit non-goals kept: no protocol code generation (later separate decision),
no persistence batching/WAL tuning or schema migration (3C), no HB-11 refactor,
no Phase 3C work.

## 3. HB-07 — protocol contract inventory and drift check

- `dev/protocol_inventory.py` derives the contract from source with Python AST
  (server dispatch comparisons, `_frame` emits, bridge allowlists/dispatch) and
  documented JavaScript patterns (client `encodeFrame`/`frame`, decoder `case`
  labels, economy/rooms/mail/shop request constants).
- Committed inventory: `docs/knowledge/protocol/PROTOCOL_INVENTORY.json`
  (12,038 B). Current counts: native dispatch 58 IDs, native emit 23; bridge
  dispatch 80, bridge roles AUTH 2 / CHAT 2 / GATE 82; client combat outbound 5 /
  inbound 28; four request modules 1 outbound each.
- `npm run inventory:check` → **PASS**. Any change to these sources fails the
  check with added/removed ID details; `npm run inventory:write` is the reviewed
  update path. Code generation is deliberately not included.
- Parity rules: inventory must match source; client combat outbound IDs
  (`501, 503, 510, 514, 613`) must be accepted by bridge GATE; role/emit
  inventories must be non-empty.
- Tests `tests/python/test_protocol_inventory.py`: current check green, seeded
  dispatch drift detected, seeded bridge-role drift detected, client outbound
  within GATE. Both-endpoint codec tests remain `test_frames.py`,
  `test_combat_protocol.py`, Node frame tests.
- Documentation: `docs/knowledge/protocol/CONTRACT_INVENTORY.md`, knowledge index
  and development guide updated.

## 4. HB-09 — persistence measurement (no behavior change)

Method: read-only copy of the 11 real `multiplayer_matches` payloads from the
bundled save into a temporary WAL + `synchronous=FULL` SQLite DB, then upsert with
the same single-transaction pattern as `_persist_many`; 1/5/10 rooms per commit,
30 writes per bucket, 3 repetitions.

Measured: state rows 36,746–49,009 B (total 488,946 B); arena blobs
116,048–189,453 B (total 1,511,334 B); combined per row 160,406–238,462 B
(median 172,010 B). Single-row commit median 2.566 ms (mean 2.690, p95 3.197);
5-room batches ~1.7–2.3 ms/row; 10-room batches ~1.0–1.4 ms/row; WAL growth
~0.38 bytes per payload byte; checkpoint truncate 3.6–8.1 ms.

Proposed 512 KiB per-row review cap and no code change; any batching/serialization
tuning needs its own before/after evidence and approval. Full method/results:
`docs/audits/PERSISTENCE_MEASUREMENTS.md`; raw JSON is ignored under
`.artifacts/persistence-bench.json`.

## 5. Tests

`npm run test:unit` → **56 Python tests OK** (includes 4 new inventory tests) and
**13 Node tests pass**, exit 0 — 69 total. Inventory drift tests and existing
both-endpoint codec tests cover the HB-07 gate. The persistence benchmark is a
measurement tool, not a correctness test.

## 6. Runtime gates and runtime-diff reasoning

| Gate | Run ID | Result | Duration | Note |
| --- | --- | --- | --- | --- |
| doctor | `17dc16c5-bf75-4297-b57a-0f74473e7e23` | PASS | 3,958 ms | 404 host processes |
| build:web | `aa1d5ab4-8710-4958-8410-2e9d77dee9dd` | PASS | 12,196 ms | host already slow |
| verify attempt | `d9d9d75b-e544-4869-9964-d6939d2c41d6` | FAIL | 921,121 ms | `client-2 CDP timeout: Runtime.evaluate`; graceful shutdown/cleanup PASS |
| movement attempt | `103b0d84-f883-4abc-b114-845b9460ef18` | FAIL | 2,013,285 ms | `Timed out: host sees guest roster entry`; cleanup FAIL (client-2); leftovers cleaned manually |

No file under `server/` or `www/` changed in this phase (`git diff --stat HEAD --
server www` is empty), so the runtime behavior of this worktree is byte-identical
to commit `b4af0b73`. The 3B.3 attempts ran on a host with ~400 processes and were
extremely slow (15 and 33 minutes) with browser CDP/roster timeouts; this is the
same host-load flake class recorded in 3B.1/3B.2, not a 3B.3 code path (3B.3 adds
no runtime code).

**Applicable runtime evidence for the unchanged runtime** remains the 3B.2 gate
set on the same runtime: verify `9c3491fb-ca72-494b-ab8e-8a7821cfc6ff` PASS
(142,703 ms, includes restart + same-save recovery) and movement
`5e745a03-0fc3-4de9-9a8d-838969bd5a81` PASS (122,879 ms, 14/14 checks).
A fresh settled-host rerun is recommended before any release decision; it is not
claimed as a 3B.3 fresh PASS.

## 7. Remaining blockers and decisions

1. **Commit** — executed and pushed: `ba5891a7` on `main` (no tag); the tooling,
   tests and docs are no longer uncommitted.
2. **Runtime gate hygiene** — 3B.3 fresh verify/movement attempts are host-load
   failures; rerun on a settled host (or accept the carried-forward evidence for
   the byte-identical runtime).
3. **HB-14 browser reconnect scenario** — still deferred (3B.2 gap).
4. **HB-11 deferral** (P1) and **Phase 2C disposition** remain open developer
   decisions.
5. **Phase 3C** (extensibility/scale: HB-12/13/14-remainder/15/16/17) has not
   started and needs its own approval.

## 8. Rollback and compatibility notes

- 3B.3 adds no runtime code: rollback is deleting the new dev scripts/tests/docs
  and package scripts; no data or protocol risk.
- Inventory JSON is generated; commit it with the source change that alters it.
- Persistence measurements are observational; no DB file or schema changed.

## 9. Evidence ledger

Commands: `npm run test:unit`; `npm run inventory:check`;
`npm run inventory:write`; `npm run bench:persistence`; `npm run doctor`;
`npm run build:web`; failed `npm run verify` / movement attempts recorded above.
Artifacts: `.artifacts/persistence-bench.json`, `.artifacts/phase3b3-gates.log`,
`.artifacts/runs/<id>/report.json` (ignored). `data/bangbang.sqlite3` mtime
unchanged (2026-11-27); the change set was committed and pushed as `ba5891a7`
after explicit developer approval (no tag).
