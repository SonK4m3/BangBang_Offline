# Phase 3B.2 report — worker backpressure, framing policy and lifecycle bounds

**Status: IMPLEMENTED, COMMITTED AND PUSHED for the approved 3B.2 scope**
(HB-04, HB-08, HB-14 server-side slice). No gameplay, protocol semantics, SQLite
schema or dependency change. Commit `b4af0b73` on `main` (developer approved
commit/push; no tag added).
**Phase 3B.3 was not started.**
**Date:** 2026-11-30. **Baseline:** commit `b4af0b73` (`main`), on top of
`12d79ef4` plus this 3B.2 change set.

## 1. Executive summary

| Item | Change | Evidence |
| --- | --- | --- |
| HB-04 — bounded worker behavior | `_call` now waits at most 30 s and marks a timed-out queued command cancelled; a waiting GATE thread fails instead of blocking forever. Queue-full player input is logged and surfaced to the client through the existing tip packet. A match stuck in a tick/storage error is retired after 30 s with a lobby notice instead of refusing input forever. | `server/multiplayer_battle.py`, `server/multiplayer_gate.py`; `tests/python/test_worker_resilience.py` |
| HB-08 — one framing policy | Native `_pop_frames` now rejects lengths below 8 with `ValueError`, keeps partial frames buffered and never deletes bytes to resynchronize; the HTML5 bridge and browser parser already enforced the same 8..65535 bound. The Flash policy probe remains the only non-frame request. Documented in `docs/NETWORKING.md`. | `server/sixcube_server.py`; `tests/python/test_frames.py`, `tests/python/test_framing_policy.py`, Node frame tests |
| HB-14 — lifecycle bounds | Reconnect/loading/worker/failed-match bounds are documented in one table and pinned by unit tests; server-side grace logic is covered. A browser-level mid-match disconnect/reconnect scenario is **not automated** in 3B.2 (documented gap). | `docs/knowledge/gameplay/MATCH_LIFECYCLE.md`; `tests/python/test_lifecycle_grace.py` |
| Tests | **65 total PASS** (52 Python + 13 Node); 12 new Python tests in 3 files plus updated strict-frame tests | `npm run test:unit` |
| Runtime gates | doctor PASS, build:web PASS, verify PASS, movement-replication PASS — all first attempt | run IDs below |

## 2. Scope and constraints honored

Changed: `server/multiplayer_battle.py`, `server/multiplayer_gate.py`,
`server/sixcube_server.py`, `tests/`, `docs/`. Preserved: valid wire-frame
semantics, gameplay rules, authoritative state, commit-before-fanout ordering,
H1 shutdown checks, bundled save, zero new dependencies.

Explicit non-goals kept: no handler-seam refactor (HB-11 deferred), no
inventory/drift work (HB-07), no persistence measurement change (HB-09), no
remaining connection-cap/load/drain deadline work (HB-14 remainder belongs to
3C).

## 3. HB-04 — bounded worker calls, queue visibility, failed-match retirement

- `COMMAND_TIMEOUT_SECONDS = 30.0`. `BattleService._call` waits with
  `done.wait(timeout)`, marks a per-command `cancelled` event on timeout and
  raises a retry message. `_execute` skips a cancelled command that has not
  started; the drain path clears pending waiters on shutdown.
- Timeout semantics are documented in the code: a command already executing
  when the caller times out may still complete, so callers must treat the
  timeout as an unknown outcome. In-flight work is never killed (preserves the
  previous "single worker completes the command" ordering guarantee).
- `_execute` accepts both 4-tuple input messages and 5-tuple synchronous
  commands, so `submit_input` overhead is unchanged.
- `MultiplayerGate.handle`: when `submit_input` returns `False` (queue full or
  invalid payload), it logs a warning and sends an existing tip packet
  (`_tip(REQUEST, ...)`); no new message type is introduced.
- `Match.error_since` + `FAILED_MATCH_RETIRE_SECONDS = 30.0` +
  `failed_match_expired()`/`_retire_failed_matches()`: a match that stays in a
  tick/resnapshot/persist error for 30 s is abandoned via the existing
  `_abandon` path (lobby notice, phase `abandoned`, membership/mailbox cleanup).
- Tests: `tests/python/test_worker_resilience.py` — timeout/cancel marker,
  cancelled-command skip, normal execution, queue-full `submit_input`, retire
  boundary. No worker thread or database is started.

## 4. HB-08 — strict, shared framing policy

- Canonical native frame: u16 length (8..65535), u16 message id, u32 flags,
  payload. The Flash policy request is the only accepted non-frame request.
- `sixcube_server._pop_frames`: length below 8 raises `ValueError`; partial
  frames stay buffered; invalid input no longer triggers one-byte-at-a-time
  resynchronization. The per-connection handler catches through its existing
  `except/finally` path and cleans up normally.
- `_dump` (debug packet logging) tolerates arbitrary recv chunk boundaries by
  catching the parser error; the real parser operates on the reassembled stream.
- `html5_bridge.NativeGuard.feed` and `www/html5/sixcube.js` already rejected
  short lengths; the new parity tests pin that all three parsers agree and that
  partial frames are retained.
- Valid frames and message semantics are unchanged. The Phase 3B.0
  characterization tests that pinned silent byte-dropping were updated to pin
  the new explicit-rejection policy, with the change called out in the test
  docstring.
- Docs: `docs/NETWORKING.md` framing/malformed-input section; protocol checklist
  no longer claims no tracked protocol tests exist.

## 5. HB-14 — lifecycle coverage slice

- Documented a single table of bounds in
  `docs/knowledge/gameplay/MATCH_LIFECYCLE.md`: room-hub reconnect grace 120 s,
  battle disconnect grace 120 s, loading barrier 20 s, synchronous worker call
  30 s, failed-match retirement 30 s after first tick/persist error.
- `tests/python/test_lifecycle_grace.py` pins those values, their ordering
  constraints, and the `RoomHub` default grace.
- Not done (explicit gap): a browser-level mid-match disconnect/reconnect
  scenario. The two-client runner already experienced host-load browser
  flakes, and there is no socket-level reconnect hook in the harness to force
  the state deterministically. Recorded in `MATCH_LIFECYCLE.md`,
  `KNOWN_LIMITATIONS.md`, `tests/README.md`; candidate for 3B.3/3C.

## 6. Verification

Unit: `npm run test:unit` → **52 Python tests OK** and **13 Node tests pass**,
exit 0 (65 total; includes strict-frame, worker-resilience and lifecycle tests).

| Gate | Run ID | Result | Duration | Host context |
| --- | --- | --- | --- | --- |
| doctor | `b9cbf5e0-7e49-4241-84de-a31b5901644d` | PASS | 1,315 ms | 373 processes, ~14.7 GiB free |
| build:web | `ec07670b-8203-481e-ab3f-36a59bac3e47` | PASS | 6,078 ms | server peak 72,168 KiB |
| verify | `9c3491fb-ca72-494b-ab8e-8a7821cfc6ff` | PASS | 142,703 ms | all checks incl. same-save recovery/graceful shutdown/cleanup; server peak 105,476 KiB, restart 77,700 KiB |
| movement-replication | `5e745a03-0fc3-4de9-9a8d-838969bd5a81` | PASS | 122,879 ms | 14/14 checks incl. trace, worker movement, shutdown, cleanup; server peak 103,632 KiB |

All gates passed on the first attempt in this run set; no failure needed a retry
this time. The browser gates remain sensitive to host load (recorded in the
3B.1 report), but no failure occurred here.

## 7. Remaining blockers and decisions

1. **Commit** — executed and pushed: `b4af0b73` on `main` (no tag); the changes
   are no longer uncommitted.
2. **HB-14 browser reconnect scenario** — deferred with the reason above; no
   server-side behavior is blocked by it.
3. **HB-11 deferral** (P1) and **Phase 2C disposition** remain open developer
   decisions.
4. **3B.3** (HB-07 inventory/drift, HB-09 measurement-first persistence) has not
   started and needs its own approval.

## 8. Rollback and compatibility notes

- Valid frame behavior is unchanged; only malformed-length handling is stricter.
  Rollback restores the old silent resynchronization and unbounded worker wait.
- No schema, checkpoint or save-format change. `data/bangbang.sqlite3` was not
  touched by tests; gate runs use isolated copies.
- Worker timeout changes only the caller's wait bound; the single-worker
  commit-before-fanout ordering is preserved.

## 9. Evidence ledger

Commands: `npm run test:unit`; `npm run doctor`; `npm run build:web`;
`npm run verify`; `BB_HTTP_START=24947 BB_NATIVE_START=52442 npm run --silent
scenario:run -- movement-replication`. Artifacts under
`.artifacts/runs/<id>/report.json`; logs `.artifacts/phase3b2-*.log` (ignored).
No production save was touched; bundled `data/bangbang.sqlite3` mtime unchanged;
the change set was committed and pushed as `b4af0b73` after explicit developer
approval (no tag).
