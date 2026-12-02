# Layer solution map — sublayer decomposition

**Status:** analysis/planning only. No code, wire, schema or gameplay change in
this document. It is the level-2 breakdown of the
[layer map](../audits/PERFORMANCE_LAYER_MAP.html) and feeds the
[FE slice plan](FE_SLICES_PLAN.md) and the
[optimization backlog](../audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md).
**External research menu:** [LAYER_SOLUTION_RESEARCH.md](LAYER_SOLUTION_RESEARCH.md)
maps every ID to public articles, papers, docs and candidate libraries.

**Why decompose further:** a layer-level number (e.g. "render is 10 ms") can hide
different owners, clocks and rollback paths. A sublayer is useful only when it
has its own input/output boundary, its own measurement, and a change that can be
reverted without touching the layer above or below.

## Reading the tables

| Column | Meaning |
| --- | --- |
| ID | Stable solution-candidate id (`R-1`, `C-2`, `N-3`, ...). |
| Sublayer | Smallest owned step with a clear input and output. |
| Cost evidence | What is already known, or "unmeasured" where only code analysis exists. |
| Candidate solution | Local change that could reduce cost without moving authority. |
| First metric | What the harness must measure before the change is accepted. |
| Status | Implemented / measured / planned / deferred / needs design. |

No candidate is approved by this map. "Optimal" here means measured-better under
the same workload, not the theoretically smallest code.

## 1. Presentation / render CPU

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| R-1 | Frame setup: `BattleView.frame`, scene reset, per-frame maps/sets | cleanup of `liveBuffKeys` coded; unmeasured | avoid spread/flatMap allocations (done), skip dead maps when result frozen | frame p95 + allocation count | coded, unverified |
| R-2 | Entity selection/culling: `battleActorEntities`, `visibleToSelf`, NPC filters | unmeasured | cache visibility per timestamp; avoid rebuilding actor arrays when the combat state did not change | visible count + frame p95 | planned |
| R-3 | Sort/pose: `sortWeight`, `visualPosition` comparator | FE-01 CPU profiles: `visualPosition` share 3.88→1.91% / 4.41→1.28%; `sortWeight` 54→11 / 33→6 | per-frame pose cache + precomputed sort keys (done); keep stable order | frame p95/p99 + CPU self samples | coded, partial evidence |
| R-4 | Appearance/part resolution: `actorAppearance`, catalog lookups, transition key | unmeasured | cache resolved appearance keyed by `objectId:lifeEpoch:transition.sequence` | resolved-count + frame p95 | planned |
| R-5 | Sprite submission: `drawPart`, `drawSequence`, `SpriteSurface.draw` | draw calls ~97–110 in 10 s window; per-sprite state changes unmeasured | atlas-compatible batching/instancing, avoid texture/bind/alpha churn; keep layer order | draw calls + draw ms + visual diff | needs trace |
| R-6 | Effects/overlays/minimap: `BattleEffects`, `drawOverlays`, minimap | 17 long tasks baseline; effect counts vary | cache screen-space text/minimap only when state/now visible change; not first | overlay ms | planned |

**Boundary:** R-3 must not change draw order (`weight → y → x → objectId`); R-5
must not merge layers or effects with different blend/alpha semantics.

## 2. Client state / UI

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| C-1 | Packet notification: `LobbyConnection.receive/update`, `M4.update` | pre-change CPU: `update` self 1258 samples; FE-03 coalescer reduces to ~45 | 80 ms snapshot coalescing (done); next: visible-field change gate for value updates | update self samples + render count | coded, partially measured |
| C-2 | Combat reducer: `applyCombatPacket`, actor/effect queues | unmeasured | avoid rebuilding arrays per packet; reuse immutable packets when unchanged | reducer ms per packet | planned |
| C-3 | Visual state: `visualPosition`, motion queues, body commands | FE-01 measured | reuse per-frame pose (done); cache projectile position per frame | per-frame calls + frame p95 | coded/partial |
| C-4 | HUD/DOM: `app.render`, panels, `BattleView.update` | FE-03 renders at 80 ms in scene; lobby path unmeasured | keyed DOM writes, dirty-field render, move packet-log off the render path | render ms + DOM mutation count | planned |
| C-5 | Input feedback: `BattleInput` skill pending | pending coded, unverified; browser runs failed | pending label (done); optional correction indicator and direction buffering need design | press→feedback ms + clear time | pending unverified |

**Boundary:** phase/error/connection transitions stay immediate; no pending
marker may imply server success; prediction is presentation only.

## 3. Wire / parser / bridge

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| W-1 | Chunk intake: `SixcubeStream.push`, buffer append | benchmark: many-64k 90–135 ms → 0.5–1.0 ms; tiny/partial within noise | cursor + one tail compaction (done) | MB/s + frame copy bytes | coded, measured |
| W-2 | Frame validation/reassembly | tests 20 Node | keep copies; clarify ownership if zero-copy views are introduced | callback order + raw/payload lifetime | measured contract |
| W-3 | Payload decode/dispatch: `decodeCombatPacket`, role handlers | `packetDispatchMs` p50 ~1.2 ms before coalescing | batch dispatch on idle slices; avoid duplicate decode; reject budget | dispatch p95 + task count | planned |
| W-4 | HTTP/WS bridge → TCP roles: `html5_bridge`, `sixcube_server` | `receiveMs` p50 ~7–20 ms across noisy runs | coalesce small bridge writes; keep role/order allowlists | receive p95 + bytes + ordering | needs trace |

**Boundary:** W-2 is where a zero-copy policy would cross an ownership boundary;
measure with split/coalesced frames and callback-retention tests first.

## 4. Authority / simulation

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| A-1 | Input ingress: `submit_input`, command queue (max 2048) | queue overflow path exists; latency unmeasured | coalesce repeated move intents safely; keep ordered barriers | enqueue→tick p95 + accepted count | planned |
| A-2 | Tick scheduling: `TICK_SECONDS=.02`, worker loop | baseline tick median 2.68 ms / 18.3 Hz observed pre-fix; unmeasured now | per-command budget, skip idle maps, deadline accounting | tick cycle p50/p95/p99 + overruns | needs measurement |
| A-3 | Arena rules: actions, buffs, summons, projectiles | unmeasured | per-tick allocation reduction, immutable packet reuse | rule ms/tick + GC | planned |
| A-4 | Collision/TOI: `rect_contact`, `actor_contact`, bullet target loops | **no collision-dominant profile** | spatial hash/window candidate set only; preserve contact/TOI/tie-break | candidate count + collision ms + replay/hit diff | deferred |
| A-5 | Packet/effect generation: `scene`, `apply_bonuses`, settlement | burst median 2.68 ms room tick pre-fix | batch stable packets, immutable bytes for identical recipients | encode/fanout ms + byte count | planned |

**Boundary:** A-4 must not change the accepted hit set, contact time, proxy
rectangles or replay after restore; otherwise it is a rules change, not an
optimization.

## 5. Network / fanout

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| N-1 | Snapshot filtering: `for_viewer`, `viewers`/`exclude` | filter flag precomputed in `_fanout`; unmeasured | precompute "has filters" once per batch (done); reuse per recipient | fanout ms + per-recipient bytes | coded, unverified |
| N-2 | Mailbox/queue: `_queue_for`, byte accounting, resync | queue bytes threshold exists; slow-reader path unmeasured | batch writes, cap accounting; review overflow→resync before changing | queue latency + resync count | planned |
| N-3 | Recipients: `_fanout` connected/left/initialized | empty early returns coded | skip empty recipients (done); avoid rebuilding recipient set | fanout ms | coded, unverified |
| N-4 | GATE/socket write: bridge write, TCP flags | RTT noisy; unmeasured write cost | write batching, keep TCP_NODELAY | socket write ms + RTT | needs trace |

**Boundary:** N-2's overflow→resync path is explicitly reviewed before widening
fanout; do not trade memory for a stale client.

## 6. Durability / SQLite

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| D-1 | Arena extraction: `dump_arena` | pre-fix persistence median 23.84 ms burst; unmeasured after patch | dirty flags to skip unchanged world extraction | encode ms + allocation | needs measurement |
| D-2 | JSON graph encode: `encode`, native/Python fallback | native path exists; fallback cost unmeasured | reuse stable subgraphs only with invalidation; no format change | encode p95 | needs design |
| D-3 | Member/world encode: `_serialization_view`, `_json` | `executemany`/clock batching coded | revision/dirty tracking to avoid re-encode unchanged worlds | encode ms + world rows | planned |
| D-4 | SQLite transaction: `BEGIN IMMEDIATE`, INSERT/UPDATE, commit | writer lock occupancy; unmeasured after P1 | batch world rows (done); keep commit-before-fanout; no sync/WAL change | lock wait + commit p95/p99 | coded, unverified |
| D-5 | Recovery: checkpoint decode/restore | verify passes before later slices | measure restore separately; no speculative format change | restore ms + state diff | planned |

**Boundary:** durability contract and settlement ordering are fixed. A format or
schema change needs a separate migration/rollback design.

## 7. Assets / audio

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| S-1 | Catalog/cache fetch | gzip/caching committed; cold 154.6→46.5 MB measured | keep no change; verify cache policy if adding assets | cold bytes + 304 count | measured |
| S-2 | Decode/warmup: `prepareTextures`, `prepareScene` | texture warmup ~2.3 s, uploads ~4.3 s in one profile; GPU budget unmeasured | priority prewarm, decode dedupe, budget by frame | warmup ms + upload ms + frame p95 | needs trace |
| S-3 | Resource lookup: `resourceSequence`, `drawnResources` | unmeasured | cache by logical/sequence id; keep invalidation visible | lookup ms | planned |
| S-4 | Audio playback/loops: `NativeBattleAudio` | `keepLoops` Set allocation removed; voice count unmeasured | reuse voices, avoid stop/start churn | audio sample ms + loop count | coded/unverified |

**Boundary:** asset/audio changes must preserve first-play sync and the decoded
buffer cache; do not trade a cold-start win for a mid-match hitch.

## 8. Ops / testing / staging

| ID | Sublayer | Cost evidence | Candidate solution | First metric | Status |
| --- | --- | --- | --- | --- | --- |
| O-1 | Benchmark harness | parser bench + perf scenarios exist | add per-stage probes and stable A/B matrix | run IDs + spread | partial |
| O-2 | Browser trace | `perf-browser-2` noisy; screenshots lobby-only; pending two failed runs | in-combat screenshot/pending assertion; interleaved runs | frame p95 + pending seen/cleared | needs work |
| O-3 | Server burst | `perf-burst-10` exists; pre-fix Linux numbers only | run local A/B after P1/P2; keep failure evidence | tick/lock/commit p95 | needs run |
| O-4 | Staging/Railway | access/evidence not available | collect image digest, volume, bridge, RTT, browser | timeline per stage | blocked |

## 9. Multi-room / hosting (design only)

Multi-room worker placement, protocol/format changes and replica scaling remain
architecture decisions, not sublayer tweaks. Preconditions: per-room ownership,
fairness, reconnect routing, SQLite writer contention and recovery semantics.

## Solution-selection loop

1. Pick one sublayer ID and one metric; capture baseline with the committed
   harness (three runs where practical, spread recorded).
2. Apply the smallest local change; keep the field set, draw order, wire bytes,
   commit ordering and recovery behavior fixed.
3. Re-run the same workload; accept only if the target beats run-to-run spread
   and no secondary metric regresses.
4. If neutral, revert the sublayer change independently; do not bundle it with a
   later slice.
5. Record the result and the failed runs; a retry PASS does not erase a failure.

## Recommended next waves

| Wave | IDs | Why now | Precondition |
| --- | --- | --- | --- |
| 1 — local, low-risk | C-1, C-4, R-1/R-4, N-1/N-3, D-4, S-4 | already coded or small; no protocol change | re-run the gates first |
| 2 — trace-driven | R-5, C-2, A-2/A-3, W-3/W-4, S-2 | need a trace naming the sublayer before touching it | stable browser/server traces |
| 3 — design/access | A-4, D-2, O-3/O-4, multi-room | rules/recovery/access implications | profile + design approval + staging |

The immediate implementation order remains FE-02 → FE-01 → FE-03 → P1/P2; this
map is the menu for choosing the *next* local solution inside those layers, not
an authorization to implement all of them.
