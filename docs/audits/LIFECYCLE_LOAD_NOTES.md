# Lifecycle load notes — connection/thread model and shutdown drain (Phase 3C / HB-14 remainder)

**Status: measured/recorded 2026-11-30.** No connection cap or load-test change
is implemented in 3C.1.

## Current model (source evidence)

- One native TCP handler thread per connection in `sixcube_server._serve`; the
  HTML5 bridge adds one HTTP handler + one `from_native` relay per WebSocket
  (`html5_bridge.py`). A login opens three native roles (AUTH closes after login),
  leaving roughly two live native handlers plus two WebSocket relays per browser
  (`net.js`; `DEBT-15`, `ARCH-15`).
- No concurrent-client cap is enforced; `sock.listen(32)` is the OS backlog, not
  a policy limit. Each GATE connection owns a SQLite connection and polls at
  ~10 Hz (`multiplayer_gate.py`), so per-client cost grows with load.
- Shutdown previously joined native handlers without a deadline. 3C.1 adds
  `DRAIN_DEADLINE_SECONDS = 25.0` per handler: a stuck handler is logged, recorded
  in `cleanup_errors` and the existing H1 outer join still fails loudly. This is
  a bounded-shutdown change, not a behavior change for healthy clients.

## Measured context

- Phase 3A performance baseline: doctor/build:web/verify/movement timing on a
  loaded host, including `TIME_WAIT`/shutdown anomalies; see
  `docs/audits/PERFORMANCE_BASELINE.md`.
- 3B.2/3B.3 gate runs show browser scenario duration is highly host-load
  sensitive (movement 66–213 s across runs); no load generator exists.
- Connection/thread counts above are source-derived; no live concurrent-client
  load test has been run.

## Decisions

1. Do **not** add a hard client cap without a reproducible load test; an
   arbitrary cap could reject legitimate local clients during login while doing
   nothing for the real single-machine limit.
2. The drain deadline is the 3C.1 safety change; it turns an unbounded shutdown
   wait into a recorded cleanup error.
3. A load scenario (N concurrent local clients, measured thread/memory/latency,
   bounded shutdown) is the next prerequisite before any cap or scale work; it
   needs its own harness and host budget.
4. Cross-process/multi-instance scaling remains out of scope (see
   `ACCEPTED_CONSTRAINTS.md`).

## Evidence

- `server/sixcube_server.py:DRAIN_DEADLINE_SECONDS`, `_serve` drain loop.
- `npm run verify` graceful-shutdown/cleanup checks (see Phase 3C report).
- Findings: `DEBT-15`, `ARCH-15`, `DEBT-16` in
  `docs/audits/TECHNICAL_DEBT.md` / `ARCHITECTURE_AUDIT.md`.
