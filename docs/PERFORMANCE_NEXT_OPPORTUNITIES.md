# Remaining optimization opportunities by layer

**Status:** analysis only. No code changes in this document.
**Date:** 2026-12-02. **Evidence:** latest default-renderer `perf-browser-2`
profile `bdd41543` (12.87 s, 7,386 self samples) and the P1 burst A/B pair in
[P1_AB_REPORT.md](P1_AB_REPORT.md). Percentages below are CPU-profile self-sample
shares, not wall-clock promises.

**Update 2026-12-02:** candidates 1–3 below were implemented and measured; see
[PERFORMANCE_OPT3_REPORT.md](PERFORMANCE_OPT3_REPORT.md). The lower-priority
input-options, HUD-text and robo-binding items were also implemented in
[PERFORMANCE_NEXT3_REPORT.md](PERFORMANCE_NEXT3_REPORT.md). Server packet
presentation was profiled negative; authority hotspots are ranked in
[SERVER_PROFILE_REPORT.md](SERVER_PROFILE_REPORT.md), including the round-2
read-only template-row and map-object sorting micros. Candidate statuses in the
table are historical; speed/buff caches, bot-AI decisions and deeper authority
work remain open.

## What is already done or rejected

- FE-02 parser cursor: done and measured; `SixcubeStream.push` is no longer a
  top profile entry.
- FE-01 pose cache: done; `visualPosition` fell from the old 322 samples to 92 in
  this profile.
- FE-03 snapshot/HUD coalescing: done; per-packet `M4.update` is no longer a top
  allocation source, though `m3/m4.snapshot` still appears.
- P1 orjson + writer batching: measured in the isolated burst; checkpoint/
  persist/fanout improve, SQLite commit p95 does not.
- **Do not repeat:** Pixi renderer (rejected, no frame win), borrowed batching
  (reverted, worse p99), parser cursor (done), collision broad phase (no
  collision-dominant profile yet).

## Ranked candidates

| Rank | Layer / ID | Candidate | Current evidence | First metric | Risk |
| ---: | --- | --- | --- | --- | --- |
| 1 | Client state — C-2/R-4 | Cache `actorAppearance` and `resourceSequence` results per actor/resource while the presentation key is unchanged | `actorAppearance` 108 samples (1.46%), `resourceSequence` 128 (1.73%), `drawNpc` 104, `mapNpcTemplate` 39 | CPU self samples + frame p95; allocation count if measurable | low–medium |
| 2 | Client state — C-2 | Reduce per-packet body-command/effect allocations in `pushEffect`, `sampleBodyCommands`, `retainBodyCommands`, `bodyCommandOrder` | 165 (2.23%), 144 (1.95%), 67 (0.91%), 44 (0.60%) respectively | CPU self samples + GC/long tasks | medium (body presentation semantics) |
| 3 | Durability — D-3 | Skip world JSON encode for players whose state did not change (revision/dirty counter), instead of encoding every world then comparing strings | checkpoint p50 4.07 ms, persist 7.09 ms; `_encode_checkpoint_state` encodes every world before comparing `match.world_json` | `checkpointMs`, `persistMs`, encode bytes per tick | medium–high (state ownership/invalidation) |
| 4 | Client UI — C-1/C-4 | Finish the visible-change gate for value updates and cache HUD field writes; `m3.snapshot` 77 + `m4.snapshot` 34 | 1.5% self samples; FE-03 coalescing is in place | snapshot/render count + render ms | low–medium |
| 5 | Input — C-5/R-1 | Cache `nativeInputOptions` per settings signature and avoid rebuilding option maps every input tick | 60 samples (0.81%) | input tick ms + self samples | low |
| 6 | Renderer — R-1/R-4 | Remove remaining per-frame array/set churn (actor/npc arrays, link buffers) and cache resolved NPC template/appearance | `frame` 183 (2.48%), anonymous battle_view 101; FE-01 already removed pose/sort work | frame p95 + allocation | low–medium |
| 7 | Robo/native HUD — R-6 | Cache `bindImage`/`nameTexture`/`screenImage` and DOM/text updates per HUD field instead of per frame | 32/28/22 plus m7 HUD ~86; map-specific | HUD frame ms + long tasks | medium |
| 8 | Network/fanout — N-2/N-3 | Cache/pool per-viewer packet presentation for unchanged viewer/cosmetic state; instrument mailbox write wait | commit→fanout p50 8.97 ms; commit p50 1.98 ms | fanout ms + per-recipient bytes | medium |
| 9 | Authority — A-3/A-5 | Profile per-rule/tick allocation and packet construction; consider stable packet reuse for identical recipients | room tick p50 1.46 ms, p95 7.16 ms; collision contact is not dominant (`actorContactMs` p50 0.0013 ms) | rule ms/tick + GC | medium |
| 10 | Assets/audio — S-2/S-4 | Budgeted warmup and audio-voice reuse | not visible in combat profile; startup only | warmup/upload ms + first-frame hitch | low priority |

## Top three experiments

### 1. Appearance/resource lookup cache (C-2/R-4)

`actorAppearance(catalog, actor, state)` scans `actor.buffPresentation.changes` on
every call; `resourceSequence(store, resource, options)` rebuilds a descriptor and
frame array for plain images. Both are pure given the same inputs and are called
from draw paths (`drawNpc`, `drawActor`, `drawPart`, `drawLinkBuffs`).

Proposed experiment:
1. Cache `actorAppearance` in `BattleView` keyed by
   `objectId:lifeEpoch:transition.sequence` (or the exact appearance key used by
   the existing `bodyTimelines` invalidation).
2. Cache `resourceSequence` by resource object identity + `kind` + exhibit id;
   invalidate when the resource store evicts/reloads or the catalog changes.
3. Measure browser CPU profile, frame p95, and `drawNpc/drawActor` self samples;
   compare against `bdd41543` on the same scene. Rollback is one cache.

### 2. Body-command/effect allocation reduction (C-2)

The profile now shows `pushEffect` (2.23%), `sampleBodyCommands` (1.95%),
`retainBodyCommands` (0.91%) and `bodyCommandOrder` (0.60%) ahead of the renderer
helpers. These are presentation-state copies/allocation per packet/frame.

Proposed experiment:
- Instrument call counts and array lengths first; do not change semantics.
- Reuse command arrays and avoid the `[...(actor.bodyFacingCommands ?? [])]` copies
  where the downstream consumer only reads.
- Replace repeated `sort` in `appendBodyCommand` with an insertion/merge for the
  common one-command append if measurements justify it.
- Verify exact body animation/order against the current run and
  `tests/node/test_state_comparator`/browser combat, then measure.

### 3. Dirty-world checkpoint encode (D-3)

The P1 A/B shows the remaining server cost is checkpoint/persist, not SQLite
commit. `_encode_checkpoint_state` currently builds `_serialization_view(state)`
and encodes every non-left world, then compares the encoded string with
`match.world_json` to find changed worlds. For idle or unchanged players this is
pure waste.

Proposed experiment:
1. Add a low-cost per-state revision/dirty marker at the point where battle state
   mutates (or derive from an existing serial/event sequence if one exists).
2. Skip `_json(_serialization_view(state))` for unchanged players; keep the
   encoded-string comparison as a safety check behind a debug mode.
3. Measure `checkpointMs/persistMs` in the isolated burst and verify
   restart/recovery plus `world_json` equality after mixed updates.
4. Reject if invalidation is incomplete or any recovery test changes.

## Why not the obvious alternatives

- **Collision broad phase:** contact cost is tiny in the measured profile
  (`actorContactMs` p50 0.0013 ms, p95 0.0067 ms). Defer until a summon/projectile
  profile shows collision dominance and replay/hit parity fixtures exist.
- **More renderer batching/Pixi:** both failed measured experiments; no atlas
  means texture changes flush immediately.
- **SQLite synchronous/WAL tuning:** P1 shows commit p95 is not improved by
  encode work; changing the durability contract is out of scope.
- **Parser/pose/notification:** already optimized; no remaining top-profile
  evidence.

## Recommended next order

1. **Appearance/resource caches** — smallest risk, addresses ~3% self samples.
2. **Body-command/effect allocation** — next largest client cluster, medium risk.
3. **Dirty-world checkpoint encode** — largest remaining server cluster, needs
   state-ownership design.
4. Low-risk leftovers: input-options cache, HUD field writes, robo HUD caches.
