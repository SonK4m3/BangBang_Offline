# Combo spike plans — PixiJS, orjson, measurement

**Status:** approved direction, planning + spike history (2026-12-02).
PixiJS 8.23.0 was vendored under `www/html5/vendor_pixi/` for the spike and has
since been **removed** after the negative result; it is not imported by the
default renderer and is not an approved runtime dependency. The Pixi adapter was
exercised and **not accepted**: see [PIXI_SPIKE_REPORT.md](../PIXI_SPIKE_REPORT.md).
The combo decision is [OPTIMIZATION_COMBO.md](OPTIMIZATION_COMBO.md).

**Vendored state:** `pixi.min.mjs` upstream SHA256
`80c1bfa2…21bd9`, vendored SHA256 `fdc2bc34…9a92aa` (source-map trailer removed,
map not vendored). `LICENSE`, `README.md` and `package.json` are alongside it.
orjson and the measurement tools are **not** downloaded or pinned yet.

**Adapter state:** `www/html5/pixi_surface.js` and the `?pixi-spike=1` /
`bb-renderer-spike=pixi` selector are written; `battle_view.js` dynamically
imports Pixi only when the flag is on and calls the optional `surface.flush()`
after drawing. The adapter runs, but the measured pair shows no frame-time win
and a worse p99; it is **not accepted** (color-matrix/bitmap-smoothing/context
gaps remain). Do not enable it as the default renderer.

**Batching borrow result:** attempted in the custom renderer and reverted after
a worse p99 — [BATCHING_SPIKE_REPORT.md](../BATCHING_SPIKE_REPORT.md).

**orjson spike result:** positive encode-path measurement and all gates pass;
the codec is optional with stdlib fallback — [ORJSON_SPIKE_REPORT.md](../ORJSON_SPIKE_REPORT.md).

**Order:** gates first → PixiJS render spike → orjson encode spike → measurement
harness. Each spike is independently reverted; a failed spike does not authorize
the next one. Existing unverified worktree slices must pass their gates before
any dependency is introduced.

## Spike 1 — PixiJS render submission (R-5 and adjacent R-2/R-6)

### Hypothesis

Replacing the custom WebGL sprite submission path behind
`SpriteSurface`/`BattleView` with a PixiJS batcher reduces draw-call overhead and
frame p95 without changing draw order, effects, alpha, color filters, Canvas2D
fallback or gameplay. If the hypothesis fails, keep the custom renderer and
borrow only its batching ideas.

### Boundary

- **In:** one renderer adapter used by `BattleView`/`BattleEffects`/robo HUD;
  sprite quads, texture atlasing behavior, batching, transforms, alpha, color
  matrix, culling calls, texture lifecycle, Canvas2D fallback selection.
- **Out:** combat state, `visualPosition`, Sixcube, input/prediction, HUD DOM,
  server, wire, SQLite, dependencies beyond PixiJS.
- **Feature flag:** renderer preference (for example `bb-renderer=pixi-spike`)
  plus environment switch; default remains current renderer until accepted.
  The spike must not become the default just because it builds.

### Required surface contract

`BattleView` and its modules currently rely on these `SpriteSurface` members:
`canvas`, `gl`, `backend`, `lost`, `drawCalls`, `textureBytes`, `pixelRatio`,
`maxTextureSize`, `prepareTextures`, `draw`, `drawTransformed`,
`withTransform`, `withColorMatrix`, `texture`, `releaseTexture`, `clear`,
`resize`, `dispose`, `snapshot`. The adapter must match each one, including the
`draw` options (`sx/sy/sw/sh/x/y/width/height/rotation/alpha/pivot`-style
options used by `drawSequence`) and `drawTransformed` for the color-filter
fallback. If an exact match is impossible, stop and document the gap; do not
fork every caller.

### Design sketch

1. Vendor a pinned PixiJS build next to `www/html5` (offline path, no runtime
   CDN), with license/attribution and a recorded version/hash.
2. `PixiSurface` owns a `PIXI.Application` or `Renderer` + `Container` sized to
   the existing canvas; reuse decoded `HTMLImageElement`s via
   `PIXI.Texture.from(image)`; keep one texture cache keyed by image.
3. Pool/update sprites instead of creating one per draw where possible; batch
   compatible sprites by texture/state; preserve the existing draw-call counter
   and backend/snapshot shape.
4. Implement `withColorMatrix` with a Pixi filter equivalent to the current
   `m72_sprite_filters` output; if parity is not exact, fall back to the current
   filter path or flag the spike blocked rather than shipping a visual change.
5. Keep the existing Canvas2D renderer as the fallback when WebGL2/Pixi startup
   fails; do not remove the custom WebGL path until the spike is accepted.
6. Preserve `releaseTexture` on image eviction and full `dispose` on scene exit;
   check context loss/restore and `lost` state.
7. On every frame, clear and submit through the same layer order used today
   (`map-base`, below-actors, items, actors, projectiles, above-actors, HUD);
   verify by screenshot, not by reading code.

### Steps

1. Record current gate state; if it is not clean, stop and fix that first.
2. License/security/size check; pin PixiJS version and vendor it.
3. Add the adapter and flag behind a dev-only path; no caller changes beyond
   selecting the surface.
4. Run one scene with idle, light and heavy effects; compare draw calls, frame
   p50/p95/p99, draw ms, long tasks, texture/upload stats and startup time
   against the current renderer on the same machine.
5. Capture matched screenshots for layer order, effects, alpha, color matrix,
   clipping/fog, HUD overlays and Canvas2D fallback; inspect them at 100% and
   against the current renderer.
6. Run `test:unit`, `build:web`, `verify`, `perf-browser-2`; add an in-combat
   screenshot step if the existing scenario still captures only the lobby.
7. Write the spike report with run IDs and a keep/borrow/revert decision.

### Acceptance

- Draw calls and frame p95 improve beyond run-to-run spread on the same
  workload; no draw ms/long-task regression.
- Visual parity for every layer/effect/alpha/filter case; no gameplay or
  Sixcube/wire diff.
- Startup, bundle size and memory are within an agreed budget; offline
  packaging works.
- Rollback is one flag/module revert; no schema or protocol change.

### Risks and stop conditions

| Risk | Mitigation / stop |
| --- | --- |
| Pixi color filters cannot match SWF-derived matrices/clipping | stop and keep the custom filter path; do not ship approximate visuals |
| Pixi owns input/renderer lifecycle and conflicts with `BattleInput` | adapter-only; no Pixi interaction/event system |
| Larger bundle/startup on a local offline package | measure before/after; reject if the startup cost outweighs frame win |
| WebGL context loss/restore differs | test loss/restore; keep Canvas2D fallback |
| Unverified existing renderer changes mask the signal | run current gates and a clean baseline first |

## Spike 2 — orjson encode

### Hypothesis

Replacing stdlib JSON on the server's checkpoint/world encode path reduces encode
p95 and allocation inside/around the SQLite transaction without changing bytes
semantics, schema, settlement or recovery.

### Boundary

- **In:** the `_json`/canonical/world serialization path in
  `multiplayer_battle.py` and `battle_persistence.encode` where stdlib JSON is
  actually used; type-coverage audit; Windows/offline packaging of the wheel or
  a vendored extension.
- **Out:** format change, msgpack/Protobuf, SQLite pragmas/WAL durability,
  schema/migration, wire protocol.

### Steps

1. Enumerate every value type reaching `_json`/`json.dumps` (Decimal, Shield,
   bytes, bool/int, dict/list, UUID?); record unsupported cases.
2. Add a thin encode helper that uses orjson when available and falls back to
   stdlib; keep separators/ensure_ascii semantics as close as possible.
3. Benchmark encode p50/p95, allocation, and the full checkpoint window before/
   after; compare `json.loads`/decode and restore state exactly.
4. Gate: `test:unit`, `verify` (restart/recovery/settlement), plus a dedicated
   restore/state-diff test; verify Windows bundling and Python 3.13.15.
5. Report keep/revert; if Decimal/bytes coverage or packaging fails, keep the
   native C++ encoder and stdlib JSON path.

## Spike 3 — measurement harness

### Goal

Make the render/server spikes comparable before trusting either: Playwright for
repeatable browser runs (or keep Edge CDP if it already proves equivalent),
py-spy for Python flame graphs, pytest-benchmark for encode/tick microbenchmarks.

### Steps

1. Add a dev-only harness recipe (not shipped in `www/`) with fixed scene,
   renderer, viewport and input script; three interleaved runs.
2. Capture frame p50/p95/p99, long tasks, draw calls, encode p95, tick/lock/commit
   p95, GC/heap and clean/cleanup status; record failed runs.
3. Add an in-combat screenshot/pending-cast check separate from the lobby
   screenshot.
4. Decide whether Playwright adds value over the existing Edge CDP harness; keep
   the smaller tool if it does.
5. Do not gate the game release on dev-only dependencies; they are measurement
   tools, not runtime dependencies.

## Decision matrix

| Spike | Keep if | Revert/borrow if | Do not proceed if |
| --- | --- | --- | --- |
| PixiJS | frame/draw calls improve beyond spread + visual parity + packaging OK | parity or startup fails; borrow batching ideas into custom surface | current gates are still red/unverified |
| orjson | encode p95 improves + restore/state diff identical + Windows packaging OK | type coverage or packaging fails; keep native+stdlib | format change would be required |
| measurement | same-workload A/B is repeatable and failed runs are classified | simpler existing harness is sufficient | it changes the measured workload |

## Open questions

1. Is PixiJS allowed to become the default renderer after parity, or must the
   custom WebGL path stay as the first option?
2. What is the acceptable bundle/startup budget for the offline package?
3. Is orjson allowed a vendored Windows wheel, or must dependencies stay
   stdlib-only for the shipped runtime?
4. Which scene/renderer is the official Pixi comparison target (WebGL2 first,
   Canvas2D fallback separately)?
5. Playwright vs the existing Edge CDP harness — which becomes authoritative?

## Evidence status

- This document is planning only; no dependency is installed and no test was run.
- The worktree still contains unverified FE/P1/P2 slices from earlier rounds;
  run their gates before starting Spike 1.
