# Best-option combo — decision note

**Decision:** adopt a **thin production + strong measurement** combo:
**PixiJS for the render submission layer**, **orjson only as a measured
persistence spike**, and **Playwright + py-spy/pytest-benchmark for evidence**.
Keep the custom Sixcube parser, input/prediction, UI coalescing, SQLite WAL and
the Python authoritative simulation. Do **not** adopt Colyseus, Nakama, Phaser,
Box2D/Rapier or a frontend framework in this combo.

**Approved:** 2026-12-02 for spike planning only. No dependency is installed,
vendored or committed. Execution plans: [COMBO_SPIKE_PLANS.md](COMBO_SPIKE_PLANS.md).

**Vendored (spike-only):** PixiJS was vendored for the spike and has been
**removed** after the negative result; orjson is now vendored and committed.
Playwright remains unvendored.
**Pixi spike result:** adapter ran behind `?pixi-spike=1`, but no frame-time win
and worse p99; not accepted and cleaned up — see [PIXI_SPIKE_REPORT.md](../PIXI_SPIKE_REPORT.md).

**Status:** recommendation only. No dependency is approved, pinned or installed;
no code/test was run for this note. Existing layer work is still uncommitted and
unverified.

## The combo

| Slot | Choice | Role | Why this one | What is rejected |
| --- | --- | --- | --- | --- |
| Render | **PixiJS** behind a `SpriteSurface`/`BattleView` adapter | batched WebGL2 sprite submission, texture/atlas batching, culling | Player-visible bottleneck is draw submission; PixiJS is a mature, renderer-only library with documented [performance guidance](https://pixijs.com/8.x/guides/concepts/performance-tips). It does not own gameplay or Sixcube. | Phaser/Three.js as full-stack/full-scene owners; custom batching stays the fallback if the Pixi spike fails. |
| Persistence | **orjson spike**, with the existing native C++ encoder retained | faster encode/allocation for large JSON checkpoint/world payloads | Drop-in JSON bytes on the existing SQLite path; no protocol or schema change. Smallest server-side dependency with measurable encode p95. | msgpack/Protobuf/FlatBuffers (format change), PostgreSQL/Redis (architecture change). |
| Measurement | **Playwright** for browser runs + **py-spy** and **pytest-benchmark** for Python | repeatable traces, flame graphs, percentile benchmarks | Without stable evidence the rest of the stack cannot be accepted; these are dev-only and not shipped in the offline package. | Ad-hoc one-off timing; custom harness only. |
| Keep | Custom Sixcube parser, M4 snapshot coalescing, pending input, pose cache, SQLite WAL, Python authority | already-owned layers | FE-01..03 and P1/P2 code already targets these; replacing them would trade a measured local win for an unmeasured rewrite. | Colyseus/Nakama room+transport, Box2D/Rapier physics, custom action queues rewritten by a framework. |
| Deferred | Preact/signals or Lit (HUD), Kaitai (schema/tests), Howler/Tone (audio) | lower expected payoff until a trace names the HUD/audio/parser hotspot | FE-03 coalescing already cuts per-packet UI work; Kaitai is documentation/test value, not a runtime win; audio already owns decode/warmup. | Adding UI/audio libraries “just in case”. |

## Why this is the best risk-adjusted option

1. **One library owns the biggest visual layer; nothing owns gameplay.** PixiJS
   is a renderer, so the authoritative rules, packet bytes and SQLite durability
   stay exactly where they are. Phaser or a room framework would own input,
   scenes or transport and turn an optimization into a rewrite.
2. **The server change is one narrow, reversible dependency.** orjson changes
   only JSON encoding, not schema, commit order or packet format. If its type
   coverage or Windows bundling is poor, the native encoder + stdlib JSON path
   remains.
3. **UI libraries do not pay for themselves yet.** FE-03 already batches
   active-scene snapshots and renders the HUD at 80 ms; the pending-skill state
   is presentation-only. Preact/Lit should be adopted only if a trace shows
   DOM/render cost dominating after those changes.
4. **Physics/room frameworks are excluded deliberately.** Box2D/Rapier alter
   determinism, TOI and replay/native-parity; Colyseus/Nakama alter the room,
   transport and recovery model. Those need their own design decision, not a
   performance combo.
5. **Measurement is part of the combo, not an afterthought.** The current
   browser attempts already disagree with each other; without Playwright/py-spy
   evidence the render and persistence spikes cannot be compared reliably.

## Adoption order and gates

| Step | Work | Acceptance | Rollback |
| --- | --- | --- | --- |
| 0 | Re-run current gates before changing anything: `test:unit`, `build:web`, `verify`, `perf-browser-2` | all pass on the current tree | fix/revert the existing unverified slices first |
| 1 | PixiJS spike behind a feature flag for one render surface; keep Canvas2D fallback | draw calls/frame p95 improve beyond spread, screenshot parity for effects/layers/alpha, no gameplay diff | flag off; keep custom batcher |
| 2 | orjson spike on the checkpoint/world `_json` paths | encode p95/allocation down; restore/replay/state diff identical; Windows offline packaging works | remove dependency; native encoder + stdlib JSON |
| 3 | Playwright + py-spy/pytest-benchmark scripts for the official A/B matrix | same workload, three interleaved runs, failed runs recorded | dev-only revert |
| 4 | Preact signals/Lit only if step 1–3 traces show HUD/DOM still dominant | render ms + DOM mutation count improve beyond spread | keep current DOM code |
| 5 | Collision/room framework only after a collision-dominant profile and design approval | replay/hit/TOI parity, fairness/reconnect/recovery evidence | separate branch/decision |

## Dependency review checklist (before install)

- License and attribution compatible with the offline package; pin exact version.
- Windows + bundled CPython/py wheel or JS vendor file; no network at runtime.
- Bundle/binary size and startup cost.
- PixiJS: visual parity for SWF-derived effects, color matrices, clipping,
  layer/alpha order and Canvas2D fallback.
- orjson: `Decimal`, `Shield`, bytes/typing coverage; no silent representation
  change; invalid-input behavior.
- Playwright: browser download/CI cost; existing Edge CDP harness may be enough.
- Maintenance activity, security advisories and a one-commit rollback.

## Evidence status

- This note changes no code and runs no test.
- FE-01/02/03 and P1/P2 code exist in the worktree but are **unverified**;
  browser attempts after the pending-input edit failed (`f9453ace`,
  `98625a0b`). Do not start a Pixi/orjson spike until those gates are clean.
- Source research and alternatives: [LAYER_SOLUTION_RESEARCH.md](LAYER_SOLUTION_RESEARCH.md);
  sublayer IDs and metrics: [LAYER_SOLUTION_MAP.md](LAYER_SOLUTION_MAP.md).

## One-line answer

**Best combo:** PixiJS for render submission, orjson as a measured server-encode
spike, Playwright + py-spy/pytest-benchmark for evidence; keep the custom
Sixcube/authority/UI/DOM path. This buys the largest player-visible and encode
wins without changing wire, determinism, room ownership or recovery.
