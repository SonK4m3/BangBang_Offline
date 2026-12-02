# Optimization round — appearance cache, body commands, dirty worlds

**Status:** IMPLEMENTED and measured. All three candidates are kept in the
worktree; no commit was made in this round.
**Date:** 2026-12-02. **Baseline profile:** `bdd41543` (7,386 self samples,
12.87 s). **After profile:** `40ad2e44` (7,205 samples, 12.78 s).

## 1. Appearance / resource lookup cache

`www/html5/battle_view.js` now keeps frame-scoped caches:
`appearanceOf(actor, state)`, `sequenceOf(resource, options)` and
`mapNpcTemplate(object)`. They are cleared at the start of every rendered frame,
so no actor/resource/catalog mutation can leak across frames. `actorAppearance`
calls in draw/sort/body-timeline cleanup and the `resourceSequence` calls in
NPC/buff/projectile/link/portal draws go through the caches; `SceneItemRenderer`
uses the sequence cache too.

| Profile function | Before `bdd41543` | After `40ad2e44` |
| --- | ---: | ---: |
| `actorAppearance` | 108 (1.46%) | 48 (0.67%) |
| `resourceSequence` | 128 (1.73%) | 77 (1.07%) |
| `drawNpc` | 104 | 86 |
| `drawActor` self | 85 | 122 (host/profile variance; not a regression claim) |
| frame p95 / p99 | 16.8 / 33.3 ms | 16.8 / 16.9 ms |
| fps / long tasks | 57.55 / 4 | 58.28 / 1 |

The packet mix differed (905 vs 881), so this is directional. One earlier perf
run `d3e71472` failed before these caches were settled (few combat packets); the
successful retry is recorded, not hidden.

## 2. Body-command / effect allocation

`www/html5/combat_state.js` now:
- shares retained body-command histories when a sample appends nothing
  (`withBodyCommand`), and shallow-copies only on actual retention instead of
  `structuredClone`;
- uses sorted binary insertion for the common append path instead of push+sort;
- keeps effect `position` payloads to `{x,y}` (drained consumers read only the
  sampled point), avoiding deep clones of up to 128 command entries per
  fire/skill/HP/death/buff event;
- avoids the extra bullet clone in `projectileRemoved`/`projectileBlow`.

Ordering/dedupe/64-entry trim semantics are unchanged; the independent
implementation report includes a 60,000-case randomized append comparison
against the old push+sort path. No JS consumer of effect positions reads the
removed command arrays.

| Profile function | Before | After |
| --- | ---: | ---: |
| `pushEffect` | 165 (2.23%) | 32 (0.44%) |
| `sampleBodyCommands` | 144 (1.95%) | 21 (0.29%) |
| `retainBodyCommands` | 67 (0.91%) | 0 |
| `bodyCommandOrder` | 44 (0.60%) | 6 (0.08%) |

`containsBodyCommand` appears at 99 samples after the refactor (explicit loop
replacing a closure), so the net win is smaller than the sum above but still
clearly positive in the profile and in the browser run (long tasks 4 → 1).

## 3. Dirty-world checkpoint encode

`server/multiplayer_battle.py` now tracks per-identity dirty markers and a
50-checkpoint full-audit countdown. Ordinary checkpoints encode only dirty
world states; settlement and the periodic audit encode all non-left worlds. The
old encoded-string comparison is retained, and dirty markers are cleared only
after a successful commit. A full re-encode every ~1 s bounds any future missed
mutation site; no schema/save/recovery change, and the existing `world_json` cache
remains the source of committed bytes.

Two interleaved isolated 10-player burst pairs, pre-change vs dirty change:

| Metric | Pair 1 pre → dirty | Pair 2 pre → dirty |
| --- | ---: | ---: |
| tick Hz | 45.26 → 48.13 | 47.39 → 48.20 |
| cycles >20 ms | 22 → 4 | 7 → 5 |
| persist p50 / p95 (ms) | 5.27 / 9.67 → 4.94 / 6.58 | 5.29 / 8.28 → 4.77 / 6.37 |
| commit p50 / p95 (ms) | 1.91 / 2.72 → 1.89 / 2.34 | 1.94 / 2.53 → 1.85 / 2.31 |
| commit→fanout p50 / p95 | 6.48 / 16.08 → 6.04 / 9.82 | 6.61 / 12.15 → 5.75 / 9.90 |

Both pairs PASS. The win is the persist/world-encode window and its tail; SQLite
commit itself moves only slightly. `checkpointMs` wraps `dump_arena`, not the
world JSON encode, so do not read this as a checkpoint-extraction win.

## Verification

| Gate | Result |
| --- | --- |
| Unit | PASS — 95 Python + 20 Node |
| Client composition | PASS |
| `build:web` | PASS — run `fb01ee71-8360-4039-98d0-089020f01bda` |
| `verify` | PASS 15/15 — run `b002356c-43bf-494f-92d7-f42ca224fdf5` |
| `perf-browser-2` | PASS — `40ad2e44-7ff6-4c22-827e-b966d44e83fc`; earlier failed run `d3e71472` recorded |
| Isolated dirty A/B | 2/2 PASS — `.artifacts/p1-{pre-,}dirty-burst*.json` |

## Residual risks

- Body-effect positions intentionally lose body-command arrays; a future
  out-of-repo consumer could notice. Revert only the `effectPosition(...)` call
  sites if that becomes a requirement.
- Appearance/resource caches are frame-scoped and rely on “no mutation during a
  rendered frame”; a future renderer that mutates actor/resource state mid-frame
  must invalidate them.
- Dirty invalidation is audit-bounded, not wall-clock-bounded: an idle room that
  never persists cannot be stale until its next persist, and a future missed
  mutation is corrected within 50 successful persists.
- One browser failure was observed before the successful profile; the reports
  retain both runs.

## Next

No commit/push in this round. The next decision is whether to commit this
optimization set, or continue with the remaining lower-priority candidates
(`nativeInputOptions`, HUD field writes, robo HUD caches, server packet
presentation).
