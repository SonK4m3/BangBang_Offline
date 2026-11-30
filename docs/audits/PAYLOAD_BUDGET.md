# Client payload and caching budget (Phase 3C / HB-15)

**Status: measured 2026-11-30; no behavior change.** This is a budget record and
proposal, not an implemented caching change.

## Measured inventory (read-only scan)

| Metric | Measured value |
| --- | --- |
| Files under `www/html5` | 6,465 |
| Total payload | 2,248,848,762 B (~2,144.7 MiB / 2.25 GB decimal) |
| JSON catalogs | 149 files, 254,995,177 B (~243.2 MiB) |
| Largest single JSON | `m81314_assets_catalog.json` — 63,376,471 B (~60.4 MiB) |
| Largest non-JSON | `assets_m82/lobby_platform_392ad7935ac1.webp` — 45,073,444 B |
| Top catalogs | `m81314_assets_catalog.json` 63.4 MB, `m6_asset_catalog.json` 45.6 MB, `m5_asset_catalog.json` 30.6 MB, `m7_robo_ui_catalog.json` 18.1 MB, `m4_asset_catalog.json` 16.2 MB |

This matches the Phase 3A finding (DEBT-17: ~2.25 GB payload, ~255 MB catalogs).
`TIME_WAIT` churn and the shutdown-window anomalies remain as recorded in
`docs/audits/PERFORMANCE_BASELINE.md` (proposed gates); no new network measurement
is introduced here.

## Proposed budgets

- **Distribution payload:** keep at or below the current 2.25 GB total and 6,465
  files; any growth needs an explicit budget note in this file (and a reason, e.g.
  new asset pack) rather than an unrecorded commit.
- **Catalog JSON:** keep at or below 250 MiB total and no single catalog above the
  current 63.4 MB maximum; a new catalog above 10 MB requires a lazy/index plan.
- **Startup-critical payload:** lobby/template path should remain independent of
  assets outside the current template set; missing-template fallback stays
  observable (existing behavior).

## Caching strategy proposal (not implemented)

- Content-hashed immutable assets under `assets*`/`vendor*` can use long-lived
  cache headers; mutable HTML/JS entry points should stay revalidated.
- The five largest catalogs are loaded on demand today; adding an index/lazy
  manifest would reduce peak parse cost. Evaluate with a measured before/after
  load trace; do not add a cache layer without that evidence.
- Keep `no-store` only for API/session/mutation responses; static assets should
  not inherit it. Verify with `build:web` and the browser flow if changed.

## Decision

No client payload/caching code changes in 3C.1. The budget above is the baseline
for a deliberate follow-up (3C.2/3C.3 or later); any change needs measured
before/after evidence and must preserve the existing lobby fallback behavior.
