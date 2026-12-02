# Next three client optimizations — input options, HUD text, robo bindings

**Status:** IMPLEMENTED and measured. Worktree only; no commit in this round.
**Date:** 2026-12-02. **Baseline profile:** `40ad2e44` (7,205 samples, 12.78 s).
**After profile:** `cffb2d23` (7,204 samples, 12.73 s).

## 1. `nativeInputOptions` cache

`www/html5/battle_input.js` now rebuilds the key mapping, collision map, quickcast
set and JSON signature only when `client.state.meta.settings` is a new object.
M8 meta updates replace the settings object; gameplay input ticks reuse the
cached options. Signature comparison/release-on-change behavior is preserved.

| Profile function | Before `40ad2e44` | After `cffb2d23` |
| --- | ---: | ---: |
| `nativeInputOptions` | 66 (0.92%) | **absent from the sampled profile** |

## 2. HUD field text gate

`www/html5/battle_view.js` gained a small `setFieldText` helper backed by a
`WeakMap`: repeated 80 ms HUD ticks now skip DOM `textContent` writes when the
text is unchanged. It is applied to the team count, spectator status, scores,
clock, tank name, HP/MP, self status, skill name/timer/charge, target, KDA,
asset status, loading text and transient message. `title`/`hidden`/style writes
that carry real state changes are unchanged.

The profile does not name a DOM write function, so this is verified as a
no-regression/low-risk change, not as a measured CPU win. `frame` self samples
fell 289 → 222 and `drawActor` 153 → 120, but packet mix differed (881 → 1,606),
so that is not attributed solely to this change.

## 3. Robo HUD image-binding cache

`www/html5/m7_robo_hud.js` now remembers the last usable `{name, dimensions,
asset}` binding per image node in a `WeakMap`. Repeated HUD updates with the same
binding skip asset resolution, `src`, `width`/`height` and `hidden` writes.
Unusable/missing bindings are not cached, so lazy asset availability can still
resolve later; a different name/dimensions recomputes.

| Profile function | Before | After |
| --- | ---: | ---: |
| `bindImage` | 28 (0.39%) | **3 (0.04%)** |
| `nameTexture` | 24 (0.33%) | 16 (0.22%) |
| `screenImage` | 25 (0.35%) | 15 (0.21%) |

## Verification

| Gate | Result |
| --- | --- |
| Unit | PASS — 95 Python + 20 Node |
| Client composition | PASS |
| `build:web` | PASS — `f63c3986-8488-499a-9574-b77b1e46a962` |
| `verify` | PASS 15/15 — `4fbea82c-b570-4603-bff2-f13e4e11f94d` |
| `perf-browser-2` | PASS — `cffb2d23-4fb7-4214-81a1-a8765ce3f917` |

## Caveats

- Input-options cache assumes `meta.settings` is replaced, not mutated in place.
  That is what `applyMetaPacket` does for `playerOptionsUpdated`; a future
  in-place writer must invalidate `inputOptionsSettings`.
- HUD text cache assumes no other code writes those same node text contents. If
  a future overlay mutates them directly, clear `fieldText` for that node or use
  the helper there too.
- Robo binding cache is image-node/name scoped; catalog identity changes while a
  battle is live would need explicit invalidation. Assets are immutable during a
  match today.
- The successful perf run had a different packet mix (881 → 1,606) and lower fps
  (58.28 → 56.52, p95 unchanged 16.8, p99 16.9 → 33.3); treat frame metrics as
  noisy and judge the three changes by their named profile deltas.

## Next

Remaining candidates are now server packet presentation, authority rule
profiling, and lower-priority asset/audio startup work. No commit/push in this
round.
