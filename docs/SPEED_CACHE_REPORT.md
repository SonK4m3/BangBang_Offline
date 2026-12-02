# Speed cache spike — result

**Status:** prototype implemented, profiled, **A/B did not improve the tick**;
**reverted**. No code from this spike is in the tree.
**Date:** 2026-12-02. **Baseline:** `9aa066dd` (server micro round).
**Evidence:** `.artifacts/speed-pre-burst.json`, `.artifacts/speed-cache-burst.json`,
`.artifacts/speed-cache-profile.log`.

## What was prototyped

- `BattleArena.buff_revision` incremented on every active-buff add/remove/death
  cleanup, plus `gundam_actions._clear_marks` and World Boss respawn cleanup.
- `TankActions._speed` memoized with:
  - key `(buff_revision, stats.iSpeed, dracula_ritual/caocao_hostage/noel_box/dora_travel flags)`;
  - a validity window ending at the earliest owner buff expiry or the next
    `fTimeEffectValA`/`iCoolTime` sampling boundary;
  - uncached fallback that preserves the old body.
- Fixed-time `_speed` caching was rejected first: the 15 s profile showed 8,850
  of 8,888 calls missed because event timestamps differ every tick.

## CPU profile

With the validity-window cache, cProfile saw:

| Function | Calls | Cum. |
| --- | ---: | ---: |
| `_speed` (cache wrapper) | 9,293 | 0.067 s |
| `_speed_uncached` | **147** | 0.009 s |
| `_speed_valid_until` | 147 | 0.002 s |

So the cache hit rate was ~98.4% and the speed computation disappeared from the
top profile list. That is a real CPU reduction in isolation.

## End-to-end A/B (10-player burst, 15 s)

| Metric | pre-speed `9aa066dd` | speed cache | Change |
| --- | ---: | ---: | ---: |
| tick Hz | 48.33 | 47.65 | −1.4% |
| cycles >20 ms | 4 | 6 | +2 |
| room tick p50 / p95 | 0.95 / 3.87 ms | 0.88 / 4.13 ms | p50 −7%, p95 +7% |
| persist p50 / p95 | 5.15 / 7.70 ms | 5.84 / 8.24 ms | worse |
| commit→fanout p50 / p95 | 6.40 / 11.05 ms | 7.02 / 11.81 ms | worse |
| SQLite commit p50 / p95 | 1.90 / 2.46 ms | 2.02 / 2.63 ms | worse |

Both runs PASS. The differences are within host noise, but there is no positive
tick/persist signal to justify the extra invalidation surface.

## Verdict

**Rejected and reverted.** The cache is effective at the function level but does
not move the end-to-end burst, which is dominated by checkpoint/persist/SQLite
and other authority work. Keeping a cache with buff-revision semantics and a
time-validity window adds risk without a measured win.

## If revisited

- Profile a scenario where `_speed`/`sync_speed` dominates (many buffs, low
  persistence) instead of the 10-player dirty burst.
- Prefer a narrower cache: memoize `buff_types(now)`/`table_row` lookups rather
  than the whole speed value.
- Keep `buff_revision` as a general buff-change signal only if another feature
  uses it.
