# PixiJS renderer spike — result

**Status:** spike EXECUTED, adapter ran behind a flag, **not accepted**; the
Pixi vendor, adapter, feature flag and dev-harness hooks were **removed during
cleanup** on 2026-12-02. This report is retained as evidence. Default renderer
remains unchanged. No commit; no dependency is approved for runtime.
**Date:** 2026-12-02. **Plan:** [COMBO_SPIKE_PLANS.md](plans/COMBO_SPIKE_PLANS.md).
**Evidence:** ignored run directories under `.artifacts/runs/`.

## What was built

- Vendored PixiJS 8.23.0 (MIT) in `www/html5/vendor_pixi/`; hashes in its README.
- `www/html5/pixi_surface.js`: adapter behind the `SpriteSurface` contract.
- `www/html5/pixi_spike.js` + `battle_view.js`: dynamic import and feature flag
  (`?pixi-spike=1` or `bb-renderer-spike=pixi`); default path never imports the
  Pixi bundle.
- `battle_view.js` calls optional `surface.flush()` after drawing.
- `dev/bootstrap.mjs`: only for `perf-browser-2`, `BB_PIXI_SPIKE=1` sets the URL
  flag; exception/console-error details are now captured in the browser event
  log (dev-only diagnostics).
- Adapter fixes after independent review: `dispose()` no longer destroys the
  reusable Application, matrix path folds `width/height` into the transform,
  frame-texture cache is quantized/capped, texture bytes are counted once,
  snapshot `preference` is back to `auto`, and scene-prep warmup is skipped
  because it blocked the main thread.

## What happened

1. First flag runs timed out before the two battle scenes; the captured
   behavior pointed at the async Pixi startup and a large synchronous
   `Texture.from` warmup inside scene preparation.
2. After making `dispose()` non-terminal and skipping the prep warmup, the
   scenario completed (`perf-browser-2` PASS).
3. The URL flag was needed because the localStorage bootstrap hook did not
   activate the adapter in the measured run; `?pixi-spike=1` now selects it.

## Measured pair (single pair, different packet counts)

| Metric | Default renderer `689e1450` | Pixi adapter `0fedc084` |
| --- | --- | --- |
| backend | WebGL (custom) | PixiJS(WebGL) |
| fps | 59.56 | 58.26 |
| frame p50 / p95 / p99 | 16.7 / 16.8 / 17.0 ms | 16.7 / 16.9 / 33.3 ms |
| long tasks | 0 | 1 |
| draw calls (adapter counter) | 102 | 126 |
| packets / frames in window | 1496 / 600 | 2187 / 590 |

The packet counts differ, so this is directional only. **No frame-time win is
demonstrated; p99 is worse.** The Pixi run also skipped texture warmup, which
can explain part of the tail regression and makes the texture/upload numbers
non-comparable.

## Known parity gaps (not accepted)

- `withColorMatrix` replays commands untinted and reports `applied:false`; SWF
  color matrix/tinted bodies are not equivalent.
- `bitmapSmoothing:false` is not implemented.
- Context restore only clears `lost`; no re-initialization/validation.
- Texture warmup is deliberately disabled for the spike, so first-use uploads
  can hitch during combat.
- `renderer.maxTextureSize` is absent from the vendored Pixi build; the adapter
  reports null and does not guard large textures.
- No in-combat screenshot parity run exists; the scenario still captures the
  lobby after the match.

## Verdict

**Do not adopt PixiJS as the renderer yet.** It is not faster on this workload,
has visual-parity gaps and a worse tail frame time. Keep the adapter behind the
explicit flag as an experiment only; the default custom renderer stays.

The next useful step is not more Pixi integration. Either:
1. borrow batching/allocation ideas into the custom `SpriteSurface`, or
2. revisit Pixi only after a trace proves draw submission is the dominant cost
   and after a budgeted warmup + color-matrix parity exist.

## Gates and state

- `perf-browser-2` PASS with default (`689e1450`) and with Pixi
  (`0fedc084`); earlier Pixi attempts failed/timeout and remain recorded.
- Default `build:web`/`verify` result is recorded in
  `.artifacts/pixi-default-gates.log`.
- Static parse of adapter/battle_view and client-composition check PASS.
- Nothing is committed; the adapter, vendor, flag and dev-harness hooks are
  worktree changes.
