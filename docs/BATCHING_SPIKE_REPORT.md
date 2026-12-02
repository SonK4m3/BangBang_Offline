# Borrowed batching spike — result

**Status:** tried, measured, **reverted**. The custom `SpriteSurface` is back to
its immediate WebGL submission path; no batching code remains in the worktree.
**Date:** 2026-12-02. **Context:** follow-up to
[PIXI_SPIKE_REPORT.md](PIXI_SPIKE_REPORT.md), where PixiJS was not accepted.

## What was tried

Borrowed batching into the existing custom renderer instead of adopting Pixi:

- deferred quads in a dynamic vertex buffer, flushed on texture / additive /
  nearest-filter / alpha change or when the 1024-quad batch filled;
- kept draw order because every compatibility change flushes first;
- added temporary flush hooks in `m72_sprite_filters.js` for the color-filter
  FBO path;
- added a `batchFlushes` diagnostic to the renderer snapshot.

The change was made behind the default renderer (no flag); it was reverted with
`git checkout -- www/html5/sprite_surface.js www/html5/m72_sprite_filters.js`
after the measurement below.

## Measured pair

`perf-browser-2`, same machine and scenario; packet workloads differ slightly, so
this is directional.

| Metric | Immediate renderer `689e1450` | Batched renderer `65b25900` |
| --- | --- | --- |
| fps | 59.56 | 56.60 |
| frame p50 / p95 / p99 | 16.7 / 16.8 / 17.0 ms | 16.7 / 16.9 / 49.9 ms |
| long tasks | 0 | 6 |
| draw calls (last frame) | 102 | 171 |
| `spriteDraws` p50 | 114 | 162 |
| packets / frames | 1496 / 600 | 1490 / 572 |

**No win.** The custom renderer uses one texture per image and interleaves
bodies, cannons, effects and map crops, so the texture key changes on nearly
every quad; the batch flushes immediately and adds vertex-copy/subarray overhead.
The p99 regression is not acceptable.

## Gates during the experiment

- `npm run test:unit` PASS (92 Python + 20 Node).
- `npm run build:web` PASS (`dea8b8ad`).
- `perf-browser-2` PASS (`65b25900`) but metrics above.
- `npm run verify` PASS 15/15 (`dc89c176`).

After revert, the changed files are byte-identical to the committed versions; the
previously recorded default gates still apply. The temporary `batchFlushes`
diagnostic is gone with the revert.

## Verdict

Borrowing batching into the immediate renderer does not pay off on this workload.
Do not re-attempt without one of:

1. a real texture atlas so consecutive quads share a texture, or
2. a trace proving draw submission dominates after the existing pose/culling
   work, plus a batching design that preserves every filter/blend boundary.

Keep the custom renderer as-is. Next option from the combo is the **orjson
encode spike** or a **budgeted warmup/measurement pass**, not another batching
attempt.
