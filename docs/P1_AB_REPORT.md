# P1 tick/lock A/B — isolated BattleService burst

**Status:** measured; the current `orjson + writer batching` tree is faster on
the isolated 10-player burst path. Report only; no code changed for this
measurement.
**Date:** 2026-12-02. **Baseline:** `7100c5be` (pre-orjson/pre-executemany).
**Current:** `e949dad6` (orjson codec + P1/P2 persistence/fanout code).

## Method

Same machine, same Python runtime and isolated SQLite directory, sequential
interleaved pairs. Baseline was checked out detached for each baseline run and
`main` restored for each current run. No browser, listener, or live save was
used; the bundled save was not written.

```powershell
runtime\python\python.exe -I -B -X utf8 dev\bench_battle.py --players 10 `
  --pattern burst --seconds 15 --probes full --output .artifacts\p1-<side>-burst.json
```

Both runs returned `PASS`; the bench creates a fresh temporary database per
invocation. Pair 1 and pair 2 are two independent 15 s bursts.

## Results

### Pair 1 — quiet host

| Metric | Baseline `7100c5be` | Current `e949dad6` | Change |
| --- | ---: | ---: | ---: |
| tick Hz | 42.57 | 44.30 | +4.1% |
| cycles over 20 ms | 65 | 35 | −46% |
| persist p50 / p95 (ms) | 11.14 / 17.41 | 7.09 / 12.75 | −36% / −27% |
| checkpoint p50 / p95 (ms) | 7.32 / 12.84 | 4.07 / 8.12 | −44% / −37% |
| commit→fanout p50 / p95 | 13.35 / 23.11 | 8.97 / 20.22 | −33% / −12% |
| command wait p50 (ms) | 2.20 | 0.24 | −89% |
| SQLite commit p50 / p95 | 2.04 / 2.94 | 1.98 / 3.32 | −3% / +13% |
| room tick p50 / p95 | 1.52 / 7.99 | 1.46 / 7.16 | −4% / −10% |

### Pair 2 — loaded host (both sides slower)

| Metric | Baseline `7100c5be` | Current `e949dad6` | Change |
| --- | ---: | ---: | ---: |
| tick Hz | 31.71 | 34.93 | +10.2% |
| cycles over 20 ms | 266 | 138 | −48% |
| persist p50 / p95 (ms) | 16.93 / 36.69 | 10.35 / 30.48 | −39% / −17% |
| checkpoint p50 / p95 (ms) | 12.06 / 30.12 | 6.37 / 19.71 | −47% / −35% |
| commit→fanout p50 / p95 | 20.81 / 56.56 | 13.76 / 48.74 | −34% / −14% |
| command wait p50 (ms) | 2.53 | 0.35 | −86% |
| SQLite commit p50 / p95 | 2.15 / 7.04 | 2.21 / 8.48 | +3% / +20% |
| room tick p50 / p95 | 2.71 / 20.90 | 2.40 / 21.43 | −11% / +3% |

## Interpretation

- The direction is consistent across both pairs: checkpoint encode, persistence
  window, commit→fanout and command wait all improve, and over-20 ms cycles drop
  by roughly half.
- SQLite commit itself does not improve (p50 flat; p95 slightly worse). That is
  expected for this change: orjson reduces encode work and `executemany`
  removes per-row dispatch, not the commit fsync debt. The improvement is in the
  surrounding checkpoint/persist window, not the durability primitive.
- Host load moved substantially between pairs (pair 2 is slower on both sides),
  so absolute numbers are not a capacity target. The relative result repeats.
- This is an isolated 10-player burst, not Railway/staging and not a browser
  end-to-end latency test. `inputToOwnMailboxMs` remains noisy and is not used as
  the acceptance metric.

## Verdict

The current `orjson + P1/P2` server tree is **provisionally accepted** on the
isolated tick/persist path. Continue monitoring SQLite commit p95 and run a
staging/browser end-to-end pair before using this as a deployment capacity claim.

Artifacts: `.artifacts/p1-baseline-burst.json`, `.artifacts/p1-current-burst.json`,
`.artifacts/p1-baseline-burst2.json`, `.artifacts/p1-current-burst2.json`.
