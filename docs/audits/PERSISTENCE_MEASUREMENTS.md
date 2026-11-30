# Persistence measurements (Phase 3B.3 / HB-09)

**Status: MEASURED — no persistence behavior change.** **Date:** 2026-11-30.
**Baseline:** commit `b4af0b73` (`main`) plus the 3B.3 measurement tooling.
**Tool:** [`dev/bench_persistence.py`](../../dev/bench_persistence.py) →
`npm run bench:persistence` (bundled Python, no dependencies).

## Why

HB-09 is measurement-first: the shared worker commits checkpoint rows while it
also advances matches, and the Phase 3A audit flagged write amplification/commit
cadence as a risk. No tuning, batching or schema change is made until measured
cost is available and a bounded change can be justified.

## Method

- Read-only open of the bundled save (`data/bangbang.sqlite3?mode=ro`); the 11
  existing `multiplayer_matches` rows are the payload corpus. The save is never
  written by the tool.
- The tool creates a **temporary** SQLite database under `.artifacts/` with WAL +
  `synchronous=FULL`, the production `multiplayer_matches` schema and the real
  `state`/`arena` blobs, then rewrites rows with the same single-transaction
  pattern as `BattleService._persist_many` (upsert; no async queue, no reduced
  synchronous mode).
- Buckets: 1, 5 and 10 rooms per commit; 30 row writes per bucket; 3 repetitions.
  Reports batch latency (median/p95/max), per-row cost, WAL bytes / payload bytes
  and `wal_checkpoint(TRUNCATE)` time. Raw JSON:
  `.artifacts/persistence-bench.json` (ignored).

## Dataset (measured 2026-11-30)

| Payload | Min | Median | Max | Total |
| --- | ---: | ---: | ---: | ---: |
| `state` JSON (B) | 36,746 | — | 49,009 | 488,946 |
| `arena` blob (B) | 116,048 | — | 189,453 | 1,511,334 |
| combined per row (B) | 160,406 | 172,010 | **238,462** | 2,000,280 |

## Results (3 repetitions)

| Rooms per commit | Batch median (ms) | ms per row | WAL / payload | Checkpoint TRUNCATE (ms) |
| ---: | --- | --- | --- | --- |
| 1 | 2.566 / 3.197 / 2.306 | 3.586 / 3.407 / 2.906 | 0.388 | 4.217 / 8.064 / 3.576 |
| 5 | 8.726 / 5.761 / 8.312 | 2.254 / 1.653 / 2.286 | 0.378 | 5.714 / 5.774 / 5.268 |
| 10 | 16.070 / 10.623 / 10.126 | 1.395 / 1.203 / 1.015 | 0.378 | 5.379 / 5.269 / 5.567 |

Single-row aggregate over repetitions: median **2.566 ms**, mean 2.690 ms,
p95 3.197 ms. Batching one room per commit costs roughly 2.6–3.2 ms for a
~172 KiB median checkpoint; 5-room batches amortize to ~1.7–2.3 ms/row and
10-room batches to ~1.0–1.4 ms/row. Measured WAL growth is ~0.38 bytes per
payload byte in this upsert workload; checkpoint truncate stays in the
single-digit milliseconds at this dataset size.

## Proposed bound (not enforced by code yet)

- **Checkpoint payload cap: 512 KiB per row** (`state` + `arena`), ~2.15× the
  largest currently observed row (238,462 B). This is a review threshold for
  future instrumentation, not a runtime rejection rule.
- Revisit batching/serialization only if measured row cost or WAL growth exceeds
  the budget on representative data; schema-migration ownership stays with the
  HB-14 remainder in Phase 3C.

## Decision and evidence

- **No persistence change in 3B.3.** Measurement-first scope is complete; any
  batching/WAL tuning needs its own before/after evidence and approval.
- "Before/after": the same workload was measured three times with no code change;
  the variance above is the baseline envelope. Because no behavior changed, the
  after state equals the before state by construction.
- Runtime gates: this phase changes no runtime code. Fresh 3B.3 verify/movement
  attempts on a loaded host failed with browser CDP/roster timeouts; the
  applicable runtime evidence for the byte-identical runtime is the 3B.2 gate set
  (verify `9c3491fb…` PASS including restart + same-save recovery, movement
  `5e745a03…` PASS). See `docs/PHASE_3B_3_REPORT.md` §6. The bundled save mtime is
  unchanged.
