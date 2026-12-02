# Cross-layer optimization pass — 2026-12-01

**Status:** CODE-ONLY, unverified. The owner requested code without build/test
after the first browser runs became noisy; every item below needs the gates
listed at the end before it can be called accepted.

This pass follows the layer map and the Phase 3E order: FE-01..03 first, then the
safe local parts of P1/P2. It does not change authoritative rules, wire bytes,
save format or dependency set. The sublayer breakdown and solution menu are in
[LAYER_SOLUTION_MAP.md](plans/LAYER_SOLUTION_MAP.md).

## By layer

| Layer | Change in this pass | Evidence state |
| --- | --- | --- |
| Presentation / render CPU | FE-01 per-frame `visualPosition` cache and precomputed sort keys in `battle_view.js`; this pass removes the per-frame `liveBuffKeys` spread/flatMap/map allocations by iterating the two actor groups directly. | FE-01 CPU profiles showed the pose/sort reduction; the new allocation cleanup is unverified. |
| Effects / audio / HUD | FE-03 80 ms snapshot/HUD coalescing in `m4.js`; pending skill feedback in `battle_input.js` + `battle.css`; this pass removes the per-frame `Set([...loops, ...pendingLoops])` allocation in `m6_audio.js` and deletes stale loops in place. | Coalescing was gate-passed before the pending-input edit; pending feedback and loop cleanup are unverified. |
| Client state / input | Pending cast state (`pendingCast`) clears on the matching self `lastSkillAim`/skill id or a 1500 ms timeout; `releaseAll()` clears it; snapshot exposes `pending`. No success/authority state is invented. | Unverified; the two browser attempts after the edit failed (`f9453ace` empty skill latency, `98625a0b` scene-load timeout). |
| Wire / parser | FE-02 cursor read + one tail compaction in `sixcube.js`; `raw`/`payload` copies, handshake, length checks and callback-throw contract retained; added `dev/bench_parser.mjs` and framing tests. | Unit/benchmark evidence captured before the later slices; the parser file itself is unchanged since then. |
| Authority / simulation | No rule or collision change in this pass. `_queue_for`/`_fanout` only reuse a precomputed viewer-filter flag and skip empty recipients; commit-before-fanout is unchanged. | Needs `verify`; collision broad phase is deliberately deferred until a collision-dominant profile/replay exists. |
| Durability / SQLite | P1: one clock read per checkpoint and one `executemany` for changed world rows inside the existing writer transaction; settlement ordering and durability contract unchanged. | Unverified; see [P1 note](P1_PERSISTENCE_BATCHING.md) for the exact gates. |
| Network / fanout | Empty-packet and empty-recipient early returns; per-recipient viewer/exclude filtering skipped when the committed batch has no such metadata. | Unverified; must re-check packet order, recipients, slow-reader resync and reconnect. |
| Assets | No runtime change; asset caching/gzip work is already committed (`c9600f43`). Decode/warmup changes are deferred until a load-spike trace exists. | Deferred. |
| Ops / testing / staging | Parser benchmark, framing tests, FE reports and the browser harness remain the evidence base. Railway/staging evidence is still blocked on access. | Deferred/blocked. |

## Invariants held by the pass

- No wire-format, message-ID, role-allowlist or protocol-order change.
- No change to authoritative hit/damage/mana/cooldown/position, tick cadence,
  commit-before-fanout or SQLite durability.
- No new runtime dependency and no new build step.
- Pending input is presentation-only and never implies server success.

## Required gates before acceptance

- `npm run test:unit` (92 Python + 20 Node currently) and
  `python dev/client_composition.py --check`.
- `npm run build:web`.
- `npm run verify` (two-client movement, shutdown, restart/recovery).
- `npm run scenario:run -- perf-browser-2` (phase/error immediacy, pending cast,
  normal combat) and `perf-burst-10` / `perf-overhead-10` for the server pass.
- Manual feel checklist: direction change, wall correction, pending cast,
  slow-frame HUD, audio loop cleanup.

A failed browser run must be recorded and repeated; a retry PASS does not erase
the failed attempt. If a slice is neutral or misses visible state, revert it
independently rather than keeping the whole pass.
