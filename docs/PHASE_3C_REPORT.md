# Phase 3C report — extensibility and scale (3C.1)

**Status: 3C.1 IMPLEMENTED, GATED, COMMITTED AND PUSHED (`17276e07`); 3C.2
(HB-13) and HB-16 are decision-gated and NOT started.** No gameplay or protocol
change. **Date:** 2026-11-30.
**Baseline:** commit `17276e07` (`main`), on top of `ba5891a7` plus the 3C.1
change set.
**Plan:** [`PHASE_3C_PLAN.md`](plans/PHASE_3C_PLAN.md).

## 1. Executive summary

| Item | Result | Evidence |
| --- | --- | --- |
| HB-12 — tank registry parity | Source-derived guard for `SUPPORTED_TANKS`, `tank_action_classes()` and browser `NATIVE_TANK_IDS`; current **91/91/91**, `npm run tank:check` PASS; seeded missing-ID and count drift detected. No registry-unification refactor. | `dev/tank_parity.py`, `docs/knowledge/gameplay/TANK_REGISTRY.json`, `tests/python/test_tank_parity.py` |
| HB-14 remainder — lifecycle/load | Bounded per-handler shutdown drain (`DRAIN_DEADLINE_SECONDS = 25.0`) records a cleanup error instead of waiting forever; connection/thread model and no-cap decision documented. Browser mid-match reconnect scenario remains a gap (3B.2). | `server/sixcube_server.py`, `docs/audits/LIFECYCLE_LOAD_NOTES.md`, lifecycle test pin |
| HB-15 — payload/caching budget | Measured payload/catalog inventory and proposed budgets/caching strategy; no client behavior change. | `docs/audits/PAYLOAD_BUDGET.md` |
| HB-17 — accepted constraints | Local-only token/cookie, asset provenance, single-process, save model and no-CI constraints recorded with review triggers. | `docs/ACCEPTED_CONSTRAINTS.md` |
| HB-13 — client composition | Deferred (3C.2), decision-gated: refactor plan/prerequisites recorded; **no code changed**. | `PHASE_3C_PLAN.md` §3 |
| HB-16 — frame timing metadata | Deferred, decision-gated: protocol-change options and rollout prerequisites recorded; **no protocol change**. | `PHASE_3C_PLAN.md` §4 |

## 2. Scope and constraints honored

Changed: `server/sixcube_server.py` (bounded drain only), `dev/tank_parity.py`,
`tests/`, `package.json` (`tank:check`/`tank:write`), docs. Preserved: gameplay,
wire protocol, authoritative state, SQLite schema, H1 shutdown checks, bundled
save, zero dependencies. HB-13/HB-16 intentionally have no implementation.

## 3. HB-12 — tank registry parity guard

- Three registries compared: `battle_runtime.SUPPORTED_TANKS` (91),
  `battle_runtime.tank_action_classes()` (91) and
  `m6_control_contract.NATIVE_TANK_IDS` (91).
- Committed inventory `docs/knowledge/gameplay/TANK_REGISTRY.json`
  (5,245 B); `npm run tank:check` prints counts and exits non-zero on drift.
- Tests: current parity green; seeded client-ID addition detected; seeded count
  reduction detected.
- Limitation: this is a drift guard, not the registry-unification refactor;
  adding a tank still touches multiple sites (documented in the plan).

## 4. HB-14 remainder — drain deadline and load notes

- `server/sixcube_server.py`: each native handler is joined with
  `DRAIN_DEADLINE_SECONDS = 25.0`; if still alive, an error is logged and
  `cleanup_errors` gets `handler drain deadline exceeded`, so the existing H1
  outer join fails loudly instead of hanging. Healthy shutdown behavior is
  unchanged (verify PASS; exit observation 6 ms in movement cleanup).
- `docs/audits/LIFECYCLE_LOAD_NOTES.md`: source-derived thread/socket model,
  per-client cost, why no hard cap is added without a load test, and the next
  prerequisite (load scenario). Stress/browser reconnect scenario still absent.

## 5. HB-15 — measured payload/catalog budget

- `www/html5`: 6,465 files / 2,248,848,762 B (~2.25 GB); 149 JSON catalogs /
  254,995,177 B (~243.2 MiB); largest JSON `m81314_assets_catalog.json`
  63,376,471 B; largest non-JSON `lobby_platform_*.webp` 45,073,444 B.
- Proposed budgets: total ≤ current 2.25 GB/6,465 files; catalogs ≤ 250 MiB with
  no single catalog above 63.4 MB; explicit budget note for growth. Caching
  strategy (content-hash long cache for immutable assets, revalidated HTML/JS,
  no-store only for API) recorded as a proposal, **not implemented**.

## 6. HB-17 — accepted constraints

`docs/ACCEPTED_CONSTRAINTS.md` records loopback-only support, local token/cookie
model, missing asset-provenance ledger, single-process rooms, SQLite save model,
no external CI, and the Phase 2C process gap. These are accepted, not defects to
"fix" opportunistically; review triggers are listed.

## 7. Tests and gates

Unit: `npm run test:unit` → **59 Python tests OK** and **13 Node tests pass**
(72 total), exit 0. `npm run inventory:check` PASS; `npm run tank:check` PASS.

| Gate | Run ID | Result | Duration | Note |
| --- | --- | --- | --- | --- |
| doctor | `679bda68-f2cf-49db-b4d1-adeaad9f5316` | PASS | 1,260 ms | 381 host processes |
| build:web | `a749dc91-7224-4e6e-b889-7dc37508f17c` | PASS | 3,681 ms | server peak 71,524 KiB |
| verify | `de069553-1806-4380-872f-798bcd6a0e0b` | PASS | 86,474 ms | H1 graceful shutdown, restart and same-save recovery; server peak 104,364 KiB, restart 77,940 KiB |
| movement-replication | `93ea1c19-e363-4e0a-b8cf-ade41ccd077b` | PASS | 61,846 ms | 14/14 checks incl. trace/worker/movement/shutdown/cleanup; peak 105,516 KiB |

All gates passed on the first attempt in this run set; no retries were needed.
The drain deadline's timeout branch was not force-triggered (healthy path only);
the pin test covers the configured bound.

## 8. Remaining decisions and blockers

1. **Commit** — executed and pushed: `17276e07` on `main` (no tag); 3C.1 is no
   longer uncommitted.
2. **HB-13 client composition refactor (3C.2)** — needs separate approval and
   browser regression coverage; not started.
3. **HB-16 protocol timing metadata** — decision-gated; no protocol change made.
4. **HB-14 load scenario / browser reconnect scenario** — still absent; load test
   is the prerequisite before any connection cap.
5. **HB-11 deferral** and **Phase 2C disposition** remain open developer decisions.

## 9. Rollback and compatibility notes

- Only runtime change is the bounded handler join; rollback restores unbounded
  joins. No wire, schema, save-format or dependency change.
- The tank parity guard is dev-only; inventory JSON must be regenerated together
  with an intentional registry change.
- Accepted constraints and payload/load documents are decision records; removing
  them has no runtime effect.

## 10. Evidence ledger

Commands: `npm run test:unit`; `npm run inventory:check`; `npm run tank:check`;
`npm run doctor`; `npm run build:web`; `npm run verify`; movement-replication
scenario. Artifacts under `.artifacts/runs/<id>/report.json`,
`.artifacts/phase3c-gates.log` (ignored). `data/bangbang.sqlite3` mtime unchanged
(2026-11-27); the change set was committed and pushed as `17276e07` after
explicit developer approval (no tag).
