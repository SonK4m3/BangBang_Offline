# Layer solution research — external techniques and libraries

**Status:** research/reference only. No dependency is approved by this document,
no code changes are included, and no external source is a substitute for a
local measurement. Sources were checked on 2026-12-02 and remain external,
untrusted data; every candidate still needs the gate it lists.

**Companion:** [LAYER_SOLUTION_MAP.md](LAYER_SOLUTION_MAP.md) defines the
sublayer IDs; this file maps each ID to public techniques, libraries or papers
that could reduce its cost. The developer is open to libraries/frameworks, so
the "library option" column names candidates explicitly — but also names the
boundary that would change (wire, renderer, authority, packaging).
**Decision recommendation:** [OPTIMIZATION_COMBO.md](OPTIMIZATION_COMBO.md)
(PixiJS render + orjson spike + Playwright/py-spy measurement, keeping custom
wire/authority/UI).

## Research limits

- Search results are a menu, not evidence that a library works in this codebase.
- Most sources are browser/game-industry material; none were measured against
  BangBang's Sixcube frames, canvas fallback or SQLite checkpoints.
- Licenses, maintenance, Windows/offline packaging, bundle size and native
  determinism must be checked before adoption.
- "Borrow" means read the technique and implement it locally. "Adopt" means a
  new dependency or framework and therefore an architecture decision.

## Quick ranking of library candidates

| Candidate | Layer(s) | Why it could help | Boundary / first check |
| --- | --- | --- | --- |
| **PixiJS** | render submission, batching, culling | mature WebGL2 sprite batcher with batching, textures and scene graph | replaces custom sprite surface/effects; bundle + visual parity + Canvas2D fallback |
| **Phaser** | whole client game loop/render | integrated game loop, renderer, input, audio | much larger framework; would own scenes/input, not a drop-in |
| **Three.js / InstancedMesh** | sprite-like instancing | instanced draws for many quads | 3D-minded API; effects/layer semantics need a renderer rewrite |
| **Preact + signals / Lit / Solid** | HUD/lobby DOM | fine-grained reactive DOM without full rebuilds | build step or vendored runtime; must preserve current no-build ES modules |
| **Kaitai Struct** | wire schema/docs and parser generation | declarative binary schema, generated readers, tests | Sixcube compatibility; generated JS size; keep wire bytes unchanged |
| **orjson / msgpack** | checkpoint/world JSON | faster serialization/allocation for large structures | dependency approval; format/durability tests; Python fallback portability |
| **Colyseus / Nakama** | rooms, match state, fanout | room lifecycle and state sync framework | changes transport/protocol/room ownership; not compatible with Sixcube as-is |
| **Box2D / pybox2d / pymunk / Rapier** | broad phase and collision | proven dynamic trees/spatial queries | determinism, TOI, replay, native parity; rules change risk |
| **Howler.js / Tone.js** | audio playback | queue/loop/voice management | current Web Audio code already owns decode/warmup; duplicate scheduling risk |
| **Playwright / py-spy / pytest-benchmark** | measurement | repeatable browser/profile harness | dev-only dependencies; CI/offline cost; existing Edge CDP harness |

## 1. Presentation / render CPU

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| R-1 | Frame-loop allocation hygiene; use `requestAnimationFrame` timestamps, avoid per-frame arrays/sets | [MDN requestAnimationFrame](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame), [Gaffer: Fix Your Timestep](https://gafferongames.com/post/fix_your_timestep/) | borrow; no library needed | frame p95 + allocation count |
| R-2 | Frustum/spatial culling; cull before building draw lists | [PixiJS performance tips](https://pixijs.com/8.x/guides/concepts/performance-tips), [Three.js camera/frustum docs](https://threejs.org/docs/#api/en/cameras/Camera) | borrow; a renderer framework gives it for free only after a rewrite | visible count + frame p95 |
| R-3 | Reduce per-frame state changes; precompute sort/pose keys | [PixiJS performance tips](https://pixijs.com/8.x/guides/concepts/performance-tips), [sprite batching notes](https://github.com/raduacg/game-mechanics-optimizations/blob/main/41_2d_sprite_batching.md) | already partly implemented (FE-01); borrow remaining ideas | CPU self samples + frame p95 |
| R-4 | Cache resolved appearance/part data; data locality | [Game Programming Patterns: Data Locality](https://gameprogrammingpatterns.com/data-locality.html), [PixiJS performance tips](https://pixijs.com/8.x/guides/concepts/performance-tips) | borrow; keep invalidation by `lifeEpoch:transition.sequence` | appearance resolution ms + frame p95 |
| R-5 | Atlas batching/instancing; fewer texture/bind/state changes | [PixiJS performance tips](https://pixijs.com/8.x/guides/concepts/performance-tips), [Three.js InstancedMesh](https://threejs.org/docs/#api/en/objects/InstancedMesh), [MDN WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices) | **adopt candidate** (PixiJS/Phaser) or borrow batching into `SpriteSurface`; preserve layer/alpha/blend order | draw calls + draw ms + screenshot diff |
| R-6 | Avoid redundant overlay/text redraws; OffscreenCanvas/worker candidate | [MDN WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices), [MDN OffscreenCanvas](https://developer.mozilla.org/en-US/docs/Web/API/OffscreenCanvas) | borrow first; worker split not worth it until overlay cost is visible in a trace | overlay ms + long tasks |

## 2. Client state / UI

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| C-1 | Coalesce notifications to animation/UI cadence; avoid snapshot per packet | [MDN requestAnimationFrame](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame), [web.dev: optimize long tasks](https://web.dev/articles/optimize-long-tasks) | borrow (FE-03 coalescer already); next a visible-field gate | update self samples + render count |
| C-2 | Structural sharing/immutable updates or dirty flags in the reducer | [Immer docs](https://immerjs.github.io/immer/), [Redux immutable update patterns](https://redux.js.org/usage/structuring-reducers/immutable-update-patterns) | borrow; a full state library would own combat state — not a drop-in | reducer ms/packet + GC |
| C-3 | Snapshot interpolation/lag-compensated presentation | [Gaffer: Snapshot Interpolation](https://www.gafferongames.com/post/snapshot_interpolation/), [Valve: Lag Compensation](https://developer.valvesoftware.com/wiki/Lag_Compensation) | borrow; authority stays server-side (FE-01/FE-03) | frame p95 + correction smoothness |
| C-4 | Keyed/dirty DOM updates, signals, smaller reactive runtime | [Preact signals guide](https://preactjs.com/guide/v10/signals/), [Lit docs](https://lit.dev/docs/), [web.dev: optimize long tasks](https://web.dev/articles/optimize-long-tasks) | **adopt candidate** (Preact/signals or Lit) only if HUD DOM dominates a trace; current app is no-build vanilla ES modules | render ms + DOM mutations |
| C-5 | Optimistic/pending presentation, then reconcile with authority | [Valve: Source Multiplayer Networking](https://developer.valvesoftware.com/wiki/Source_Multiplayer_Networking), [Gaffer: Snapshot Interpolation](https://www.gafferongames.com/post/snapshot_interpolation/) | borrow; pending skill feedback already coded, correction indicator still needs design | press→feedback ms + clear time |

## 3. Wire / parser / bridge

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| W-1 | Typed-array cursor parsing; avoid copies; measure allocations | [MDN DataView](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/DataView), [Kaitai Struct](https://kaitai.io/), [Chrome WebSocketStream/backpressure](https://developer.chrome.com/docs/capabilities/web-apis/websocketstream) | borrow (FE-02 cursor done); Kaitai only if schema/docs gain | MB/s + allocation |
| W-2 | Declarative binary schema; generated parser | [Kaitai Struct](https://kaitai.io/), [binary-parser](https://github.com/Keichi/binary-parser) | **adopt candidate** for tests/docs only; wire bytes must not change | parse correctness + bundle size |
| W-3 | Batch dispatch/decode; avoid duplicate work; consider fixed-schema decoder | [Kaitai Struct](https://kaitai.io/), [FlatBuffers docs](https://flatbuffers.dev/) | borrow; FlatBuffers/Protobuf are not Sixcube-compatible replacements | dispatch p95 + task count |
| W-4 | Bridge write coalescing/backpressure | [Chrome WebSocketStream](https://developer.chrome.com/docs/capabilities/web-apis/websocketstream), [Node net noDelay](https://nodejs.org/api/net.html#socketsetnodelay) | borrow; Python server bridge is custom | receive p95 + bytes + order |

## 4. Authority / simulation

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| A-1 | Fixed-step input command queue with backpressure | [Gaffer: Fix Your Timestep](https://gafferongames.com/post/fix_your_timestep/), [Colyseus FAQ](https://docs.colyseus.io/faq) | borrow; preserve ordered barriers | enqueue→tick p95 + accepted count |
| A-2 | Fixed timestep/accumulator and tick budget instrumentation | [Gaffer: Fix Your Timestep](https://gafferongames.com/post/fix_your_timestep/) | borrow; current 20 ms tick is already fixed-step | tick p50/p95/p99 + overrun |
| A-3 | Data-oriented authoring/ECS candidate | [Game Programming Patterns: Data Locality](https://gameprogrammingpatterns.com/data-locality.html), [Bevy ECS docs](https://bevyengine.org/learn/), [EnTT](https://github.com/skypjack/entt) | **adopt candidate only after profile**; replacing arena objects is a rules/replay risk | rule ms/tick + GC |
| A-4 | Dynamic-tree/spatial-hash broad phase; narrow phase unchanged | [Box2D dynamic tree](https://box2d.org/documentation/group__tree.html), [Rapier collision docs](https://www.rapier.rs/docs/user_guides/javascript/advanced_collision_detection/), [interest management survey](https://dl.acm.org/doi/10.1145/2535417) | borrow broad-phase candidate sets; adopt Box2D/Rapier only with determinism/replay/native-parity plan | candidate count + collision ms + replay hits |
| A-5 | Interest management / schema-based state replication | [ACM survey: Interest management for distributed virtual environments](https://dl.acm.org/doi/10.1145/2535417), [Colyseus docs](https://docs.colyseus.io/) | borrow filtering ideas; adopting Colyseus/Nakama changes room/transport | encode/fanout ms + bytes |

## 5. Network / fanout

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| N-1 | Viewer/exclude/relevance filtering; interest management | [ACM interest management survey](https://dl.acm.org/doi/10.1145/2535417), [Colyseus docs](https://docs.colyseus.io/) | borrow (filter flag coded); full interest manager needs a relevance model | fanout ms + per-recipient bytes |
| N-2 | Mailbox backpressure and resync | [Chrome WebSocket backpressure](https://developer.chrome.com/docs/capabilities/web-apis/websocketstream), [Colyseus FAQ](https://docs.colyseus.io/faq) | borrow; overflow→resync path must be reviewed before widening fanout | queue latency + resync count |
| N-3 | Skip empty recipients; precompute recipient sets | [interest management survey](https://dl.acm.org/doi/10.1145/2535417) | already coded; no library needed | fanout ms |
| N-4 | Socket write batching, `TCP_NODELAY`, avoid Nagle stalls | [Node net noDelay](https://nodejs.org/api/net.html#socketsetnodelay), [Chrome WebSocketStream](https://developer.chrome.com/docs/capabilities/web-apis/websocketstream) | borrow; current loopback TCP already low-latency | write ms + RTT |

## 6. Durability / SQLite

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| D-1 | Dirty tracking to avoid re-extracting unchanged arenas; sampling profiler | [py-spy](https://pypi.org/project/py-spy/), [cProfile docs](https://docs.python.org/3/library/profile.html) | borrow; no library for arena-specific extraction | extraction ms + allocation |
| D-2 | Faster JSON (orjson) or binary serialization (msgpack/Protobuf) | [orjson PyPI](https://pypi.org/project/orjson/), [msgpack-python](https://github.com/msgpack/msgpack-python), [FlatBuffers](https://flatbuffers.dev/) | **adopt candidate** for encode only after format/durability tests; native `encode_checkpoint_graph` already exists | encode p95 + decode/restore diff |
| D-3 | Dirty/revision-based world encode; batch statements | [sqlite3 executemany docs](https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor.executemany), [orjson](https://pypi.org/project/orjson/) | borrow (executemany coded); revision tracking needs state ownership | encode ms + world rows |
| D-4 | WAL, transaction batching, prepare/executemany | [SQLite WAL](https://www.sqlite.org/wal.html), [SQLite transactions](https://www.sqlite.org/lang_transaction.html), [sqlite3 docs](https://docs.python.org/3/library/sqlite3.html) | borrow; current durability contract is fixed (no reduced synchronous mode) | lock wait + commit p95/p99 |
| D-5 | WAL-aware backup/recovery; backup API | [SQLite WAL](https://www.sqlite.org/wal.html), [litestream](https://github.com/benbjohnson/litestream) | borrow/tooling; verify restore/replay, no schema change | restore ms + state diff |

## 7. Assets / audio

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| S-1 | Immutable/versioned HTTP caching, gzip/304 | [MDN HTTP caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Caching), [web.dev HTTP cache](https://web.dev/articles/http-cache) | already implemented and committed; no new library | cold bytes + 304 count |
| S-2 | Budgeted decode/warmup, texture upload batching | [MDN WebGL best practices](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices), [PixiJS performance tips](https://pixijs.com/8.x/guides/concepts/performance-tips) | borrow; measure first-load spike before changing warmup | warmup ms + frame p95 |
| S-3 | Resource lookup caching/memoization | [Game Programming Patterns: Data Locality](https://gameprogrammingpatterns.com/data-locality.html) | borrow; keep cache invalidation tied to catalog/logical id | lookup ms |
| S-4 | Web Audio node/voice reuse, loop management | [MDN Web Audio best practices](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices), [Howler.js docs](https://howlerjs.com/) | borrow (loop cleanup coded); adopting Howler/Tone duplicates existing decode/warmup | audio sample ms + loop count |

## 8. Ops / testing

| ID | Technique / library option | Public source | Fit for BangBang | First metric |
| --- | --- | --- | --- | --- |
| O-1 | Microbenchmarks with warmup/percentiles | [pytest-benchmark](https://pytest-benchmark.readthedocs.io/en/stable/), [py-spy](https://pypi.org/project/py-spy/) | dev-only adopt candidate; current harness is custom | spread + p95 |
| O-2 | Chrome tracing/performance and browser automation | [Chrome DevTools performance reference](https://developer.chrome.com/docs/devtools/performance/reference), [Playwright docs](https://playwright.dev/docs/) | **adopt candidate** Playwright if Edge CDP harness becomes insufficient | frame p95 + long tasks |
| O-3 | Burst benchmark and failure taxonomy | [Gaffer fixed timestep](https://gafferongames.com/post/fix_your_timestep/), [pytest-benchmark](https://pytest-benchmark.readthedocs.io/en/stable/) | borrow; existing `perf-burst-10` must be run A/B | tick/lock/commit p95 |
| O-4 | Staging/telemetry evidence | [Docker docs](https://docs.docker.com/), [Railway docs](https://docs.railway.com/) | blocked on access; no code change now | timeline per stage |

## 9. Multi-room / hosting (design only)

| Technique | Public source | Boundary |
| --- | --- | --- |
| Interest management and room state frameworks | [ACM survey](https://dl.acm.org/doi/10.1145/2535417), [Colyseus docs](https://docs.colyseus.io/), [Nakama authoritative multiplayer](https://heroiclabs.com/docs/nakama/concepts/multiplayer/authoritative/) | changes room/transport ownership; needs fairness, reconnect, SQLite writer contention and recovery design |

## What to do with this research

1. Pick a sublayer ID and a metric from
   [LAYER_SOLUTION_MAP.md](LAYER_SOLUTION_MAP.md); do not start from a library.
2. For "borrow" rows, implement locally and measure.
3. For "adopt candidate" rows, first write a one-page spike decision: license,
   Windows/offline packaging, bundle/binary size, protocol compatibility,
   determinism/replay and rollback. A library passing its own benchmark is not
   a decision.
4. Record the result per sublayer; a neutral result means revert that sublayer,
   not the whole layer.

The strongest near-term candidates, if the developer wants to spend dependency
budget: **PixiJS or a local batcher for R-5**, **Preact signals/Lit for C-4**,
**orjson/msgpack for D-2** and **Playwright/pytest-benchmark for O-1/O-2**.
Authority (A-3/A-4) and room frameworks (Colyseus/Nakama) remain architecture
decisions, not drop-in optimizations.
