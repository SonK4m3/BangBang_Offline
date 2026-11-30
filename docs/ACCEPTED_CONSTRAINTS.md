# Accepted local-only constraints (Phase 3C / HB-17)

**Status: accepted 2026-11-30.** These are deliberate constraints of the
supported package, not silent defects. Revisit only if the product moves beyond
single-machine local play. Source evidence: `docs/audits/ARCHITECTURE_AUDIT.md`,
`docs/audits/TECHNICAL_DEBT.md`.

## Accepted constraints

1. **Loopback-only support.** The packaged launcher binds `127.0.0.1` and uses
   `--html5-local`; `README.md` states LAN/hosted play is unresolved (secure
   browser context, trusted HTTPS, deployment hardening). Do not claim LAN
   support by changing a bind flag. See `docs/NETWORKING.md`.
2. **Local token/cookie model.** The native game token is 32-bit, in-memory, 1 h
   TTL, copied to the browser; the HTTP session cookie lacks `Secure` because the
   supported origin is HTTP loopback (DEBT-18). Acceptable only inside the
   loopback constraint; any exposed deployment requires a new auth/cookie design.
3. **Asset provenance ledger absent.** There is no repository-wide rights ledger
   for original art/audio/SWF/packed data (`DEBT-07`; `.gitignore` excludes a
   provenance directory). Redistribution must be decided by the owner before
   publishing beyond the current local package; do not treat the bundled assets
   as licensed for redistribution by this record.
4. **Single-process, in-memory rooms.** Room membership, shared-worker state and
   the 120 s reconnect grace are process-local (`multiplayer_rooms.py`,
   `multiplayer_battle.py`). No multi-instance/clustering support is claimed;
   restart recovery relies on SQLite checkpoints.
5. **SQLite save model.** `data/bangbang.sqlite3` is a single-file save with WAL;
   there is no async persistence queue or reduced-sync mode. Durability decisions
   follow `storage.py`; see `PERSISTENCE_MEASUREMENTS.md` for measured write cost.
6. **No CI/external toolchain.** Verification is the repository gates
   (`doctor`, `build:web`, `verify`, movement scenario, `npm run test:unit`);
   no pytest, extra packages or system Python are required.
7. **Phase 2C process gap.** The autonomous workflow phase is not implemented
   (see `docs/reviews/PHASE_2C_REVIEW.md`); this is accepted as process debt until
   a replacement is scoped.

## Review triggers

Revisit this record when any of the following becomes a real requirement:
supported LAN/hosted play, multi-instance deployment, asset redistribution,
external CI/release automation, or a new network protocol/timing feature.
Unrelated hardening should not "fix" these constraints opportunistically.
