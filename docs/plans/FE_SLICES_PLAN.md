# FE-01 / FE-02 / FE-03 implementation plan — measured slices

**Status:** PROPOSED — documentation only. No code for these slices has been
changed; each slice needs the developer's approval before implementation.
**Date:** 2026-12-01. **Base:** committed HEAD `dba080d0` (layer-map docs);
Phase 3E code/instrumentation is committed in `7100c5be`.
**Parent documents:** [Phase 3E plan](PHASE_3E_PLAN.md),
[code review](../audits/PERFORMANCE_CODE_REVIEW.md),
[layer map](../audits/PERFORMANCE_LAYER_MAP.html),
[optimization backlog](../audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md).

## 0. Rules of engagement

1. One slice per commit; no slice starts without a pre-change baseline captured
   with the same harness, machine, scene, renderer and input script.
2. No new runtime dependency, no wire-byte change, no gameplay/protocol
   authority change, no SQLite format change.
3. "Neutral" or "within run-to-run variance" means **do not keep the change**;
   revert and record the attempt. The accepted result must beat the spread of
   repeated baseline runs, not only their median.
4. Phase/error/connection transitions stay immediate; only the active-scene
   metadata path may coalesce.
5. Preserve Phase 1 H1 assertions, `npm run test:unit`, `npm run build:web`,
   `npm run verify`, and the existing browser scenarios.
6. Collect evidence under `.artifacts/runs/<run-id>/` (ignored) and record run
   IDs, host load, renderer and scene in the slice report.

### Measurement protocol

- Run three interleaved baseline/after pairs per metric on the same machine.
- Use the committed browser scenario for render/network work:
  `npm run scenario:run -- perf-browser-2` (idle, light combat, instrumented,
  traced; captures frame timings and packet counters).
- For parser work, add a deterministic Node benchmark under `dev/` (new file)
  that feeds the same byte streams to old/new code; record median/p95 per MB
  and allocation counts if available.
- Accept only when the before/after difference exceeds the observed spread and
  no secondary metric regresses (long tasks, draw time, packet count, memory).
- If the host is loaded enough that cleanup or browser steps fail, mark the run
  failed and repeat; never hide a failed run.

## 1. Implementation order

| Order | Slice | Why this order | Estimate |
| --- | --- | --- | --- |
| 1 | **FE-02** parser cursor | pure main-thread code, deterministic Node tests, no visual judgement needed | 0.5–1 day |
| 2 | **FE-01** render pose reuse | isolated renderer change, needs browser traces and screenshot comparison | 1–2 days |
| 3 | **FE-03** snapshot/HUD + input feedback | broadest surface, depends on stable measurements from the first two | 2–3 days |

FE-02 and FE-01 are technically independent; keep them sequential for clean
measurements. FE-03 should start only after the audit step below, not from
assumptions.

## 2. FE-02 — Sixcube read cursor

**Status:** IMPLEMENTED 2026-12-01, gates PASS; awaiting review/commit — see
[FE-02 report](../FE_02_REPORT.md).

### 2.1 Goal and non-goals

**Goal:** remove the repeated buffer concatenation and tail slicing in
`www/html5/sixcube.js` while keeping the exact wire contract and callback
behaviour. **Non-goals:** frame format, message IDs, ownership transfer of
`raw`/`payload` (first increment keeps the current copies), WebSocket loss
handling, server framing.

### 2.2 Current contract (must not change)

Source: `www/html5/sixcube.js:9-32`, covered by `tests/node/test_frames.test.mjs`.

- First two bytes must be `00 00`; handshake callback fires once.
- Frame: 2-byte little-endian length, 4-byte header (msgId at bytes 2–3), length
  range `8..65535`, payload is `frame[8..]`.
- `onFrame({msgId, payload, raw})` order is exactly the stream order;
  `payload`/`raw` are copies the callback may retain.
- One chunk may contain a partial frame, one frame or many frames; invalid
  lengths throw `Bad Sixcube frame length`; overflow above 1 MiB throws
  `Stream buffer overflow`.
- After handshake, extra bytes remain in the buffer until a full frame exists.

### 2.3 Design

Keep `this.buffer: Uint8Array` and add `this.offset: number`.

1. `push(chunk)` appends once: if `offset === 0` and `buffer.length === 0`,
   adopt the chunk; otherwise allocate `leftover + chunk` once.
2. Handshake check uses the buffer without `slice(2)`; advance `offset`.
3. Loop while `offset + 2 <= buffer.length`: read length/message id directly
   from indices; if incomplete break; create `raw = buffer.slice(offset, end)`
   and `payload = buffer.slice(offset + 8, end)` as today; dispatch.
4. After the loop, compact once (`buffer = buffer.slice(offset)`, `offset = 0`)
   when anything was consumed; otherwise leave the buffer untouched.
5. Keep the 1 MiB overflow guard based on `buffer.length - offset` (or after
   compaction).

This removes O(frames × tail) copies per push; it does **not** change the
callback payload copies, so no caller can observe a mutable view.

### 2.4 Tasks

1. Extend `tests/node/test_frames.test.mjs` with: many frames in one chunk,
   frame split across three chunks, two frames plus a partial third, invalid
   length, overflow, handshake variants, and byte-identical `raw`/`payload`.
2. Add `dev/bench_parser.mjs`: feed deterministic streams (1-byte chunks,
   many-frame chunks, 64 KiB packets) and report median/p95 per MB, event
   count and max heap if available.
3. Capture baseline on the current implementation; keep the JSON/console
   output under `.artifacts/`.
4. Implement the cursor version; re-run the Node suite and the benchmark.
5. Browser smoke: `npm run build:web`, `npm run scenario:run -- perf-browser-2`;
   check packet count/order and frame timings.
6. Update `docs/FE_02_REPORT.md` (or a section in the shared report) with run
   IDs, before/after numbers and the decision (keep/revert).

### 2.5 Acceptance

- Node framing tests PASS with byte-identical `raw`/`payload` and order.
- Benchmark shows lower median/p95 per MB than baseline beyond spread, or the
  slice is marked neutral and reverted; no unbounded memory.
- Browser receives the same packet count with no new frame regressions.
- `npm run test:unit`, `npm run build:web` PASS.

### 2.6 Risks and rollback

- Cursor bug can desynchronise the stream: mitigate with the full split/
  coalesced/invalid tests and the 1 MiB guard. Rollback is a single-file revert.
- Retained `payload` copies keep memory cost; do not switch to `subarray` in
  this increment without a documented lifetime change.

## 3. FE-01 — one visual pose per actor per frame

**Status:** IMPLEMENTED 2026-12-01, correctness gates PASS; CPU profile shows
the intended call reduction, browser frame p95 is host-noise-limited (PARTIAL) —
see [FE-01 report](../FE_01_REPORT.md).

### 3.1 Goal and non-goals

**Goal:** compute `visualPosition(actor, now)` once per actor per rendered
timestamp and reuse it in sort, draw and diagnostics. **Non-goals:** culling,
sprite batching, texture state, draw order, simulation state, input, effects.

### 3.2 Current code

`www/html5/battle_view.js`:

- `frame(now)` line 299 owns the frame timestamp.
- Sort line 408–410 calls `visualPosition` twice per comparison (y then x),
  plus `sortWeight`; `drawActor` line 760 calls it again.
- Other same-frame calls: lines 904, 992, 1036, 1071, 1084, 1140 (some inside
  helpers). Line 1059 uses `performance.now()` for diagnostics — not cached.
- `drawActor` writes `this.positions` (line 805); that map is a presentation
  side-effect, not a cache for this slice.

### 3.3 Design

1. At the start of a rendered frame set `this.frameAt = now` and
   `this.framePoses = new Map()` (or a `WeakMap` keyed actor; objectId keys are
   fine and match existing maps).
2. Add `poseOf(actor)` that returns the cached value or computes/stores
   `visualPosition(actor, now)`. Only use it when the timestamp is the frame
   `now`; never replace calls that pass `performance.now()` or a different
   timestamp.
3. Build a sort list once:
   `active.map(actor => ({actor, pose: poseOf(actor), weight: this.sortWeight(actor)}))`
   then sort by `weight`, `pose.y`, `pose.x`, `objectId` — exactly the current
   order. Iterate the sorted wrappers in the draw loop.
4. In `drawActor`, use `poseOf(actor)` for its first position; replace other
   same-frame reads where the actor/pose is unchanged. Do not cache inside
   helpers that use a different time base.
5. Clear the cache on scene reset, combat-state replacement and result freeze,
   matching the existing `positions.clear()` lifecycle.
6. Leave `underSky`, `visibleToSelf`, effects, audio and result paths
   untouched.

### 3.4 Tasks

1. Capture baseline `perf-browser-2` (WebGL and Canvas2D where supported) with
   idle/light/instrumented windows; save frame p50/p95/p99, long tasks, draw
   counts and screenshots.
2. Add the per-frame cache + sort precomputation; keep a single code path for
   WebGL and Canvas2D.
3. Re-run the same scenario 3 interleaved pairs; compare screenshots at the
   same timestamps; verify order/visibility manually on the recorded runs.
4. Run `npm run build:web`, `npm run verify`, and `npm run test:unit`.
5. Record results in `docs/FE_01_REPORT.md`; keep the change only if frame
   p95/p99 improves beyond run-to-run spread and visuals are identical.

### 3.5 Acceptance

- Same draw order (`weight → y → x → objectId`), same visible set, same layer/
  alpha/effect output; screenshot comparison at matched scene times.
- Frame p95/p99 improvement beyond variance in repeated runs; no draw-time or
  long-task regression.
- No gameplay/protocol/state change; no new dependency.
- Gates PASS or the slice is reverted.

### 3.6 Risks and rollback

- Stale pose if an actor's motion changes mid-frame; the cache is per-frame and
  `frame` is the only writer, so this is bounded. Do not cache across frames.
- A visual difference in effects/timeline paths means revert immediately.
- Rollback is the `battle_view.js` change only.

## 4. FE-03 — snapshot/HUD and input feedback

**Status:** Snapshot/HUD coalescing implemented and previously gate-passed;
pending input feedback implemented but **unverified** (no build/test after the
change) — see [FE-03 report](../FE_03_REPORT.md).

### 4.1 Goal and non-goals

**Goal:** stop notifying/rebuilding UI for packets that do not change visible
state, and make "pressed, waiting for server" visible without implying success.
**Non-goals:** server hit/damage/mana/cooldown/position authority, prediction
semantics, protocol changes, HUD redesign.

### 4.2 Current code

- `www/html5/app.js:178` renders all HUD fields; `app.js:216-225` batches only
  unchanged active-scene metadata at 80 ms; transitions/errors render
  immediately. `app.js:230/238/242` call `snapshot()` directly at startup.
- `www/html5/net.js:150` `update(values)` assigns then always calls
  `onChange(this.snapshot())`; `snapshot()` (line 152) allocates a new object
  and copies arrays; `receive()` (line 166) calls `update()` for every packet.
- `www/html5/battle_view.js:216` `update(state)` writes DOM/loading/error state;
  `www/html5/combat_state.js:991` predicts steps; server correction is applied
  by `applyCombatPacket`.
- Existing batching is not the only cost: every packet still allocates a
  snapshot and calls the outer render callback.

### 4.3 Step 0 audit (must happen before design approval)

Instrument in a local dev run (console/console.time or the existing diagnostics
panel): onChange calls/s, snapshot allocations, `render()` calls, BattleView
`update` calls, and which HUD nodes change per call. Record the same scene and
packet workload as `perf-browser-2`. No optimization without this baseline.

### 4.4 Design candidates (choose after the audit)

1. **Notification gate (low risk):** keep accumulating `packets`/counters in
   state, but only call `onChange` when a visible field changes: phase, message,
   stages, username/accountId/charUuid, character reference, tanks reference,
   containers count, latency; always notify phase/error/connection transitions.
   Add a revision counter and a pure `changed(before, after)` helper with unit
   tests.
2. **Single coalesced UI path (low risk):** ensure `battleView.update` and HUD
   rendering only run from the existing 80 ms render scheduler for the active
   scene; keep phase/error immediate. No changes to `BattleView.frame`.
3. **Pending input presentation (feature, after 1–2):** track "request sent but
   not acknowledged" for the current step/cast (set on send, cleared by the
   matching prediction step/server packet/timeout); show a pending style/state,
   never a success state. Server packets remain the only success source.

### 4.5 Tasks

1. Audit/instrument baseline; write down counts and the HUD nodes that rebuild.
2. Extract and test the pure change detector; wire it into `LobbyConnection`.
3. Ensure `app.js` render coalescing covers `BattleView.update`; confirm phase/
   error immediacy with a browser run.
4. Implement pending presentation only if the audit shows a visible gap; test
   press → pending → confirmed/cancelled.
5. Run `npm run build:web`, `npm run verify`, `perf-browser-2`, and the manual
   feel checklist (direction change, wall correction, pending cast).
6. Record `docs/FE_03_REPORT.md`; revert if notifications drop but visible
   state is missed or feels worse.

### 4.6 Acceptance

- Phase/error/connection updates remain immediate; no missed lobby/room state.
- Notification/render counts drop on the measured workload; pending feedback
  appears within one frame and clears on server response or timeout.
- Hit/damage/mana/cooldown/position remain server-decided; prediction is
  presentation only.
- All gates PASS.

### 4.7 Risks and rollback

- Conservative change detection can miss a field: enumerate visible fields and
  keep an always-notify list; unit-test the helper. Rollback is isolated to
  `net.js`/`app.js` plus the pending presentation.

## 5. Shared verification matrix

| Check | Command | Applies to |
| --- | --- | --- |
| Unit | `npm run test:unit` (92 Python + 13 Node currently) | all slices |
| Static web | `npm run build:web` | all slices |
| Live multiplayer/persistence | `npm run verify` | FE-01/03 |
| Browser perf trace | `npm run scenario:run -- perf-browser-2` | FE-01, FE-03 |
| Parser benchmark | `node dev/bench_parser.mjs` (new in FE-02) | FE-02 |
| Visual comparison | matched-time screenshots from the browser runs | FE-01 |
| Feel checklist | manual: direction change, wall correction, pending cast | FE-03 |

Failed browser runs (host load, cleanup timeouts) are recorded as failed and
repeated; a retry PASS does not erase the failed attempt from the report.

## 6. Deliverables and approvals

Per slice: implementation commit, tests, `docs/FE_0x_REPORT.md` with baseline/
after evidence, updated Phase 3E docs and a `git-workflow` scope check. No push
without a separate request. Plan approval, dependency approval, wire/protocol
changes and any physics/storage redesign remain separate decisions.

## 7. Open questions for the developer

1. Which renderer is the acceptance target — WebGL, Canvas2D, or both?
2. Is a small parser benchmark file acceptable under `dev/`, or should it stay
   in `.artifacts/` only?
3. Is a pending-input visual acceptable as presentation-only state, or should
   FE-03 stop at notification/coalescing?
4. Confirm the measurement machine state (idle vs loaded) and target scene for
   the official before/after numbers.
