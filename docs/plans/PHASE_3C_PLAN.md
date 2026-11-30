# Phase 3C plan — extensibility and scale (approved scope)

**Status: APPROVED 2026-11-30. 3C.1 committed/pushed (`17276e07`); 3C.2 first
increments implemented (HB-13 composition guard + plan, HB-16 dev-only timing
metadata + wire decision) and uncommitted; full HB-13 refactor and any HB-16 wire
change remain decision-gated/not started.** No gameplay or protocol change is
authorized without the decisions below. **Date:** 2026-11-30.
**Baseline:** commit `17276e07` (`main`) plus the 3C.2 worktree.

## 1. Scope from the hardening backlog

| Item | Scope | Decision in this plan |
| --- | --- | --- |
| HB-12 (P2) | Unified gameplay registries/tank parity | **3C.1:** source-derived parity guard for the three tank registries; no registry-unification refactor |
| HB-13 (P2) | Client composition cleanup (9-layer transport chain, `BattleView` split, dual room protocols) | **3C.2, deferred** — L/high-risk refactor; requires browser regression coverage and its own approval |
| HB-14 remainder (P2) | Connection cap/load notes, per-handler drain deadlines, broader reconnect/load scenarios | **3C.1:** bounded handler drain + measured load notes; connection cap and load scenario remain deferred |
| HB-15 (P2) | Lobby template robustness, client payload/caching strategy | **3C.1:** measured payload/catalog budget and caching strategy proposal; no behavior change |
| HB-16 (P3) | Battle-frame timing metadata (protocol change) | **Decision-gated, not implemented** — needs compatibility/rollout approval |
| HB-17 (P3) | Accepted local-only constraints recorded | **3C.1:** [accepted constraints](../ACCEPTED_CONSTRAINTS.md) |

## 2. 3C.1 — implemented low-risk increments

1. **HB-12 parity guard.** `dev/tank_parity.py` compares
   `battle_runtime.SUPPORTED_TANKS`, `battle_runtime.tank_action_classes()` and
   the browser `NATIVE_TANK_IDS`; committed JSON inventory
   [`TANK_REGISTRY.json`](../knowledge/gameplay/TANK_REGISTRY.json). Current
   counts are 91/91/91. `npm run tank:check` fails on drift; tests seed both a
   missing-ID and a count mismatch. Tank addition remains a multi-site edit (the
   unification refactor is deliberately not part of the approved low-risk slice).
2. **HB-14 drain deadline.** `server/sixcube_server.py` now joins each handler
   with `DRAIN_DEADLINE_SECONDS = 25.0` at shutdown, records
   `cleanup_errors` when the deadline is exceeded and lets the existing H1 outer
   join fail loudly instead of waiting forever. Connection-cap behavior is
   unchanged; [load notes](../audits/LIFECYCLE_LOAD_NOTES.md) record the thread/
   socket math and why a cap needs a load test first.
3. **HB-15 payload budget.** [PAYLOAD_BUDGET.md](../audits/PAYLOAD_BUDGET.md)
   records measured payload/catalog sizes, proposed budgets, caching strategy and
   the existing `TIME_WAIT` anomaly; no client behavior changes.
4. **HB-17 constraints record.** [ACCEPTED_CONSTRAINTS.md](../ACCEPTED_CONSTRAINTS.md)
   records local-only token/cookie, asset provenance, single-process and save
   model constraints as accepted with review triggers.

## 3. 3C.2 — client composition refactor (first increment; full refactor not authorized)

HB-13 is a large semantic refactor (transport chain, `BattleView`, dual room
protocols). 3C.2 first increment: `dev/client_composition.py` +
`CLIENT_COMPOSITION.json` guard the measured chain (9 classes), `battle_view.js`
size/methods/imports and both room-control families; the check fails on
unplanned composition changes. The full refactor plan/preconditions are in
[CLIENT_COMPOSITION_REFACTOR.md](CLIENT_COMPOSITION_REFACTOR.md); no client code
is changed until browser regression coverage exists and the refactor is separately
approved.

## 4. HB-16 — protocol timing decision (dev increment, wire deferred)

Decision recorded in [PROTOCOL_TIMING_DECISION.md](PROTOCOL_TIMING_DECISION.md):
the dev-only protocol trace now carries `roomId`/`matchTick` (plus existing
timestamp/match IDs) for offline latency correlation. No wire field/message is
added; a versioned wire extension needs capability negotiation, validator/client
updates, rollout/rollback and before/after pacing evidence.

## 5. Gates and evidence

- 3C.1 tests: unit suite green; tank parity check PASS; protocol inventory and all
  earlier checks remain green.
- 3C.1 runtime: doctor/build:web/verify/movement gate set; verify covers H1
  graceful shutdown/restart; drain-deadline change is in that path.
- HB-12: parity check green on current protocol and seeded drift detected.
- HB-14 remainder: shutdown drain evidence from `verify` plus load notes; no cap
  change claimed.
- HB-15: measured payload/catalog budget recorded; no behavior change.
- HB-13/HB-16: no implementation; decision records above.

## 6. Approval checklist

- [x] 3C scope approved 2026-11-30 ("approve 3C")
- [x] HB-12 parity guard / HB-14 drain deadline / HB-15 budget / HB-17 record
- [x] 3C.1 commit/push executed (`17276e07`)
- [x] 3C.2 first increments implemented (composition guard, trace timing metadata)
- [ ] HB-13 full client composition refactor separately approved after regression coverage
- [ ] HB-16 wire timing extension decision approved (dev metadata done; wire deferred)
