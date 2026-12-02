# Server next — tick profile and packet-presentation check

**Status:** profiling analysis + one small, verified authority micro-cache.
No commit in this round.
**Date:** 2026-12-02. **Tool:** `dev/profile_battle_tick.py` (cProfile around
`BattleService._tick`). **Artifacts:** `.artifacts/tick-profile.prof`,
`.artifacts/server-profile-final.log`.

## Method

```powershell
runtime\python\python.exe -I -B -X utf8 dev\profile_battle_tick.py --seconds 15 --top 25
```

10-player isolated burst, temp database only. The run returned `PASS`; cProfile
inflates absolute timings, includes lazy imports on the first tick, and the host
was loaded during this run (`tickHz` 33.86), so use this for **ranking**, not
capacity. The ordinary bench/A-B remains the acceptance metric.

## What the profile says

Top cumulative functions in the profiled tick (**7.331 s** total, 3.71 M calls):

| Function | Calls | Cum. |
| --- | ---: | ---: |
| `battle_runtime._event` | 941 | 1.837 s |
| `battle_runtime._flight` | 899 | 1.768 s |
| `battle_runtime.TankActions.update` | 7,692 | 1.425 s |
| `battle_runtime._map_tick` | 374 | 1.225 s |
| `map_objects.tick` | 374 | 1.180 s |
| `battle_runtime.sync_speed` | 6,464 | 1.159 s |
| `bot_ai.tick` | 371 | 0.937 s |
| `combat_data.table_row` | 1,974 | 0.680 s |
| `map_objects.fire_turret` | 2,244 | 0.664 s |
| `battle_runtime._speed` | 7,230 | 0.663 s |
| `battle_runtime.alive` | 258,505 | 0.599 s |

Import/table warmup is included (`combat_data._rows` 0.593 s,
`storage.template_rows` 0.507 s); those are one-time startup costs, not tick
work.

## Packet presentation is not the bottleneck

From the accepted dirty-world burst (`.artifacts/p1-dirty-burst2.json`):

- `publishMs` p50 **0.0115 ms**, p95 **0.4998 ms**.
- `presentRecipientMs` p50 **0.0348 ms** across **950** calls (~33 ms over 15 s).
- `preFanoutPackets` sum **622**, `preFanoutBytes` sum **27,485** over 15 s.
- `sqliteCommitMs` p50 **1.85 ms**; `persistMs` p50 **4.77 ms**.

So packet presentation/fanout is already below 1 ms at p95; do **not** spend a
optimization slice there. Authority rules and their repeated stat/speed scans are
the remaining server cost.

## Small verified change: cache static `human()` ownership

`server/battle_participants.py:human()` is called from packet filtering, hint
sync and targeting. NPC/human ownership is fixed when the actor enters the
arena, so the result is cached on the actor on first use; per-tick state such as
`alive`/HP is deliberately not cached.

Profile after the cache: `human` 123,247 calls, **0.077 s self**; the prior
profile had 137,863 calls / 0.171 s self (different host load, so compare
per-call direction, not absolute).

**Gates:** unit PASS (95 Python + 20 Node); `verify` PASS 15/15
`214308c4-2d68-45e7-bde2-4202afd30ea0`. No browser perf rerun for this
server-only helper; normal bench/A-B is the next measurement.

## Round 2 — low-risk authority micros

- `combat_data.table_row_readonly()` returns the cached template row without a
  per-call dict copy. It is used only on proven read-only paths: `attr_bonus`,
  `_speed`, `cleanse`, `blocked` charm lookup, `skill_sealed`, and map-object
  construction/turret/enhancement reads. Mutating callers keep `table_row()`.
- `map_objects.tick()` sorts the living-tank list once per tick and reuses it
  for repair and drop scans instead of sorting again per box/item.
- These are allocation/copy reductions, not a claimed tick-time win; the same
  `verify` timing check is the acceptance gate.

**Round 2 gates:** unit PASS (95 Python + 20 Node); `verify` PASS 15/15
`10b81119-ef02-491f-b04b-0f0ffda5d208`. The first verify attempt timed out on
“two loaded battle scenes” (`7995112f`), then a clean rerun passed; no server
exception was logged, so it is recorded as a host/timing flake, not a proven
regression. The profile rerun was also on a loaded host (`tickHz` 30.89), so it
is not used as an acceptance measurement.

## Next server candidates (ranked)

1. **Speed/buff revision cache (A-3):** `_speed` + `sync_speed` + `update` cluster
   is the largest coherent authority cost. Cache the resolved speed until the
   actor's buff/effect revision changes, or memoize `buff_types(now)` per event
   time. Needs exact buff mutation invalidation and A/B.
2. **`alive`/target scan reduction:** 258k property calls (0.599 s self). Do not
   cache HP; instead reduce repeated scans in `_flight`/targeting or cache the
   static `in_room` part with an explicit invalidator.
3. **Map-object/turret tick:** `map_objects.tick` + `fire_turret` ~1.8 s cum.
   Profile target selection/LOS separately; map replay fixtures required.
4. **Bot AI tick:** 0.937 s cum; profile one bot decision path before changing.
5. **Hint sync:** 0.204 s cum; an attempted early-skip was reverted because the
   isolated bench still entered the per-player path and showed no measurable win.
   Revisit only with a shared-room fixture that proves the flag off/on cases.

## Tooling

[`dev/profile_battle_tick.py`](../dev/profile_battle_tick.py) is reusable:
`--players`, `--pattern`, `--seconds`, `--top`, `--stats`. It profiles only the
worker `_tick`, so it does not mix in listener/HTTP threads.

## Next action

Implement candidate 1 behind a measured A/B; do not touch fanout/presentation.
