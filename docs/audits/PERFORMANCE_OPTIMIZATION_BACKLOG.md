# Phase 3E performance optimization backlog

All items are proposals for developer approval. Benefits and effort are estimates for sequencing. Establish target-device and Railway limits before accepting an implementation.

The current review starts with source inspection. The [architecture review](PERFORMANCE_CODE_REVIEW.md) maps candidates to the existing runtime, adds UI and asset work, and orders the first implementation slices. P0 below is deployment verification once that phase starts.

| Order | Candidate | Expected benefit and trade-offs | Effort | Regression risk and gate | Dependencies or decision |
| --- | --- | --- | --- | --- | --- |
| P0 | Confirm the reported incident on the same Railway image and volume, with a private matched 5v5 replay and one real viewer. | Identifies which local bottlenecks survive on the hosted path and whether the two symptoms share a cause. Adds a staging service and a separate driver workload. | 1–2 days given access | Low. Verify stage isolation, capture overhead and timestamps. | Service and deployment identity, isolated volume and accounts, incident window, map/tanks/sequence, target device and region. |
| P1 | Profile and reduce checkpoint/state construction and JSON allocations. Inspect stable canonical membership and repeated per-world JSON before changing code. | Lower worker CPU and critical-path variance every active tick. Reuse requires reliable invalidation and parity for mutable state. | 2–5 days | Medium/high. Compare restored graph identity, snapshots, settlement, reconnect, crash points and H1. Keep transaction and version semantics. | Separate arena extraction, graph encoding, canonical/member JSON and SQL execution in P0. Review save representation before design approval. |
| P1 | Characterize synchronous storage stalls and reduce data written per durable transaction. Benchmark the existing WAL settings on a disposable equivalent volume. | Lower tails when row size, writer occupancy or WAL checkpoint stalls account for the delay. Smaller writes add bookkeeping. | 2–5 days for experiment | High. Verify atomic settlement, killed-process recovery and publish-after-commit. Preserve synchronous durability. | Actual volume path/type, journal/synchronous settings, I/O data, failure-injection approval in staging. |
| P2 | Hoist recipient-independent packet presentation and frame encoding out of the per-viewer loop where bytes are identical. Keep private, team and cosmetic variants explicit. | Reduces worker and GATE CPU when many viewers receive the same event. Cache keys and lifetime need review. Payload traffic may stay the same. | 2–4 days | Medium/high. Compare native frames byte-for-byte across roles, cosmetics, reconnect, observer and settlement; preserve ordering. | Phase breakdown at ten sockets and packet group comparisons. |
| P2 | Measure browser hot paths with GPU-backed clients, then reduce measured per-frame sprite/actor work. Consider batching compatible atlas/blend runs and reuse of per-frame visual positions. | Less CPU submission and state churn if renderer traces show it. Layer-order, blending, clipping and color-matrix passes constrain batching. | 3–7 days | Medium/high. Compare captures for WebGL and Canvas2D across effects, skins and HUD. Check input latency and memory. | Representative 10-player browser trace and target GPU/driver. |
| P2 | Profile receive chunks, frame dispatch and audio warm/cold behavior. Reuse parser storage or derived state only if packet or allocation traces show pressure. | Lower main-thread packet/GC work. Buffer lifetime and mutability add complexity. Benefits depend on the actual traffic mix. | 2–4 days | Medium. Test split/coalesced frames, order, reconnect and audio timing. | 10-player profiles with packets, heap and audio events correlated to frame spikes. |
| P3 | Evaluate a collision broad phase or reduce repetitive contact work for high-projectile skill compositions. | Fewer candidate tests across many actors or summons. Index maintenance can cost more at small counts. | 3–6 days | High. Preserve TOI, tie breaking, proxy rectangles, native parity, dynamic allies and checkpoint/replay determinism. | Collision-dominant profile from a representative composition. |
| P3 | Measure per-match isolation across concurrent rooms and evaluate worker placement. | Could improve unrelated-room tail latency. Requires explicit room ownership, durable sequencing and admission design. | 1–2 weeks for design/prototype | High. Check cross-room fairness, session/resume routing and SQLite writer contention. | Multi-room staging benchmark. Current in-memory ownership and volume deployment limit naive replica scaling. |

## First slices (documentation round 2026-12-01)

The [code review](PERFORMANCE_CODE_REVIEW.md) selected three small, independently reversible slices before the larger P1/P2/P3 work. This round only updated documentation; no benchmark was run and no code was changed for these slices.

| ID | Slice | Where | Why first | Acceptance | Non-goals |
| --- | --- | --- | --- | --- | --- |
| FE-01 | Reuse one visual pose per actor per frame | `www/html5/battle_view.js:408` sort comparator + draw path | `visualPosition` runs inside sort comparisons and again while drawing | Same draw order/layer/alpha, WebGL + Canvas2D screenshots match, frame p95 improves in repeated runs | No change to simulation, sort keys, culling semantics |
| FE-02 | Sixcube read cursor | `www/html5/sixcube.js:9` `push` | Every chunk is re-concatenated and every packet copies tail/frame/payload | Wire bytes and callback order unchanged; split/coalesced/invalid-length behavior preserved; frame tests pass | No ownership change for `raw`/`payload` in the first step |
| FE-03 | Snapshot/HUD and input feedback on the used path | `app.js` render, `net.js` `LobbyConnection.update`, `battle_view.js` update | Per-packet UI updates and pending-input feedback are visible without touching authority | Phase/error updates immediate; pressed vs server-confirmed distinct | Server still owns hit/damage/mana/cooldown/position |

Sequencing after these: P0 staging evidence, then P1 JSON checkpoint + SQLite experiments, then P2 fanout/renderer/parser/audio. Review the mailbox overflow → resync path **before** changing fanout. Collision broad phase is P3; storage-format, protocol or per-room worker changes require a separate design decision. Details and estimates: [Phase 3E plan](../plans/PHASE_3E_PLAN.md). The code-only follow-up is part of the Phase 3E change set and remains **unmeasured**: `server/battle_persistence.py`, `server/multiplayer_battle.py`, `dev/bootstrap.mjs` and `dev/scenarios/cli.mjs`.

## Proposed architecture

```mermaid
flowchart LR
  B[Browser input] --> G[Authenticated GATE and bounded input queue]
  G --> A[Authoritative room worker]
  A --> S[Checkpoint and durable SQLite transaction]
  S -->|Commit succeeds| P[Immutable committed packet batch]
  P --> V[Recipient-specific presentation and bounded mailboxes]
  V --> N[Sixcube and WebSocket transport]
  N --> R[Client decode and state application]
  R --> D[Frame-paced renderer and audio]
```

Keep transaction completion as the only publish gate and the shared worker as authority. Measure whether immutable common packet bytes can be reused on the existing transport. Keep networking and presentation changes independently reversible. Separate renderer draws, packet dispatch and audio timings in acceptance. Reserve any runtime rewrite, protocol revision, persistence model change, or replica architecture for a new design decision backed by evidence.

Suggested sequence is P0 evidence, checkpoint/SQL experiments, then the measured replication or renderer path. Compare repeated pre/post matched runs using the same instrumentation. The 20 ms tick budget comes from the current simulation configuration. Set Railway input-observation and client frame-time thresholds with the developer for the agreed region and device before implementation sign-off.
