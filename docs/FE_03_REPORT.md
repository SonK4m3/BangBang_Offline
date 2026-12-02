# FE-03 report — snapshot/HUD coalescing during a live scene

**Status:** Snapshot/HUD coalescing IMPLEMENTED and previously gate-passed; pending
input feedback IMPLEMENTED but **UNVERIFIED** (the owner requested code without
build/test). Latest browser attempts were inconclusive/failed, see §5.
**Date:** 2026-12-01. **Base:** `dba080d0` plus the uncommitted FE-01/FE-02
slices. **Plan:** [FE_SLICES_PLAN.md](plans/FE_SLICES_PLAN.md) §4.

## 1. Audit first (before the change)

From the final pre-change `perf-browser-2` profile (`94024616`, FE-01/02 only):

- 1508 GATE packets in the ~10 s combat window (≈150 packets/s), 509 RAF
  frames, 166 WebSocket chunks, 7 long tasks.
- Every GATE packet goes through `M3Connection.receive` → `LobbyConnection.receive`
  → `this.update()` → `M4Connection.update` → `onChange(super.snapshot())`.
  `M3Connection.snapshot()` is a `structuredClone` of `play`; the app batches
  rendering to 80 ms but the per-packet clone/notification still ran 1508 times.
- CPU profile self samples before the change: `update` **1258**, `snapshot` 69,
  `structuredClone` 58. The app's 80 ms render scheduler was already in place;
  the avoidable work was the per-packet snapshot clone/notification.

## 2. Change

`www/html5/m4.js`:

- `update(values)` still assigns state and notifies immediately when `values`
  is non-empty, when the connection is not in a live scene, when `play.error`
  is set, or when the scene leaves `scene` phase.
- For a live scene with a no-argument update (the per-packet path), it schedules
  a single snapshot at the same 80 ms cadence as the app's HUD batch; further
  packets coalesce into that timer.
- `flushSnapshot()` clears any pending timer before notifying; `connect()`
  cancels a pending timer. The timer captures the generation and drops if the
  generation changed.
- Phase/error/busy transitions still flush immediately; the renderer continues
  to read `client.combat` directly on RAF, so combat presentation is unchanged.

`docs/knowledge/CLIENT_COMPOSITION.json` regenerated for the M4 method change.
No wire, protocol, gameplay authority or SQLite change.

## 3. Measured effect

Same machine, same scenario, sequential runs. The workload differs slightly
(1371 vs 1508 packets in the window), so compare the per-packet/fixed-function
evidence as well as the aggregates.

| Metric | Before `94024616` | After `97137739` |
| --- | --- | --- |
| fps | 50.41 | 58.60 |
| frame p50 / p95 / p99 (ms) | 16.7 / 33.4 / 66.6 | 16.7 / 16.8 / 33.3 |
| receive p50 / p95 (ms) | 7.1 / 38.1 | 3.6 / 20.8 |
| packet dispatch p50 / p95 (ms) | 1.2 / 2.6 | 0.3 / 1.3 |
| long tasks | 7 | 2 |
| packets / frames | 1508 / 509 | 1371 / 592 |
| skill send→apply p50 (ms) | 134.2 | 303.2 (noisy; not an acceptance metric) |

CPU profile, comparable total samples (7410 vs 7393) and duration (12.81 s vs
13.07 s): `update` self samples **1258 → 45**, `snapshot` 69 → 126 (more
individual timed snapshots, but far fewer notifications), `structuredClone`
58 → 47. The per-packet notification/clone work is gone; the remaining snapshot
count is on the 80 ms cadence.

Interim run `40aa2369` (same change except the `play.error` immediate-flush
condition) showed the same direction: fps 59.59, frame p95 16.8 ms, update
self samples 50, structuredClone 29.

## 4. Correctness and gates

| Gate | Command | Result |
| --- | --- | --- |
| Unit (Python + Node) | `npm run test:unit` | PASS — 92 Python OK, 20 Node pass / 0 fail |
| Client composition | `python dev/client_composition.py --check` | PASS |
| Static web | `npm run build:web` | PASS — run `b133a2ab-ee30-4474-a3f0-35d84d80a642` |
| Live multiplayer/persistence | `npm run verify` | PASS 15/15 — run `69b96ce8-b73b-453c-98c8-319ca30c8d33` |
| Browser performance | `npm run scenario:run -- perf-browser-2` | PASS — run `97137739-4ede-43fc-945a-98fbf8cb8d38` (interim `40aa2369`) |

Behavior covered by `verify`: login, two-client room sync, match identity,
movement, exit, shutdown, restart/recovery, cleanup. Phase/error immediacy is
preserved by the explicit immediate-flush conditions; active-scene HUD
metadata can lag at most one 80 ms batch by design.

## 5. Pending input feedback (implemented, unverified)

`www/html5/battle_input.js` + `www/html5/battle.css`:

- On a successful non-zero skill request (`sendCast`, `sendPortraitCopy`), the
  input records a presentation-only `pendingCast` and adds `.pending` /
  `aria-busy="true"` to the matching `[data-skill-slot]` button. The button shows
  a "ĐANG GỬI" label.
- `tick()` clears it when `client.combat.actors[self].lastSkillAim.receivedAt`
  is newer than the send and the acknowledged `skillId` matches; a 1500 ms
  timeout clears it otherwise. `releaseAll()`/session changes also clear it.
- The label is explicitly non-authoritative: it never marks a hit, damage,
  cooldown or success. Server packets remain the only confirmation.
- `BattleInput.snapshot()` exposes `pending` for diagnostics.

No build/test was run after this pending-input change, per the owner's request.
Two browser attempts after it were not clean: `f9453ace` failed the browser
combat profile (`skillLatency` empty), `98625a0b` timed out before "two loaded
battle scenes". The code is therefore **unverified**; run `npm run test:unit`,
`npm run build:web`, `npm run verify` and `perf-browser-2` before claiming it.

## 6. Remaining FE-03 work

The audit also identified the "pressed but not confirmed" presentation gap,
now coded as above but unverified. Hit, damage, mana, cooldown and real position
remain server-authoritative. A manual battle check should confirm the pending
label appears on E/portrait cast and disappears on the first self skill packet
or within 1.5 s.

## 7. Next

FE-01 decision (keep + dedicated in-combat measurement, or revert) is still
open. The current uncommitted stack is FE-02 (ready), FE-01 (partial evidence)
and FE-03 (snapshot/HUD pass + pending input unverified); no push. Run the gates
listed in §4/§5 before committing; a separate request is needed to commit.
