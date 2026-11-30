# Phase 3A Technical Debt Audit

**Scope:** read-only audit of multiplayer synchronization, protocol maintainability, concurrency/worker lifecycle, security/input validation and test coverage for `D:\Web\BangBang_Offline`.
**Worktree:** `c1cf0f2b` (`main`) plus the uncommitted Phase 1/2A/2B worktree (7 tracked-modified files, untracked `docs/`, `dev/`, `AGENTS.md`, root `package.json`). This audit wrote only this file; it did not modify production code, implement remediation, start Phase 3B, touch `data/bangbang.sqlite3`, run `verify`/`playtest`/`scenario:run`, or commit/push.
**Date:** 2026-11-29 (Asia/Saigon).
**Verdict:** no P0 defect observed for the supported local-loopback package. The highest risks are an unauthenticated asset-fallback file write (`DEBT-09`), unbounded GATE-thread blocking on the shared battle worker (`DEBT-12`), a security boundary that depends entirely on the packaged launcher (`DEBT-01`), weak password storage (`DEBT-02`), and a protocol contract enforced by duplicated literals with no schema registry (`DEBT-10`).

**Reading rules.** `OBSERVED` = current source or a cited artifact. `HYPOTHETICAL` = plausible but not established; no runtime claim is made from a test this audit did not run. Runtime facts below come only from existing `.artifacts/runs/` artifacts or previously recorded runs; the runtime-measurement owner remains responsible for live measurement. Severity: **P0** blocks play/data; **P1** high security or change/regression cost before any exposure; **P2** contained structural debt; **P3** minor/operational. Effort: S (<1 day), M (1–3 days), L (4+ days). Regression risk: low/med/high. Action: KEEP/IMPROVE/REFACTOR/REPLACE.
**Phase 2C note.** Phase 2C has no implementation artifacts and no plan/report documentation (`docs/reviews/PHASE_2C_REVIEW.md`; verification in `docs/plans/PHASE_3B_PLAN.md` §2.2). No uncommitted or lost Phase 2C work was found, and no Phase 2C workflow, quality gates, task records or templates are claimed to exist.

## 0. Executive summary

- **21 findings: P0 = 0, P1 = 4, P2 = 13, P3 = 4.** Full register in §6.2.
- **Top risks:** `DEBT-09` path traversal/file-write in the missing-asset fallback; `DEBT-12` unbounded GATE-thread wait on one battle worker; `DEBT-01` direct-run defaults bind broadly while packaged mode is loopback-only; `DEBT-02` fast salted SHA-256 password storage plus auto-provisioning/test-account path; `DEBT-10` protocol IDs/lengths duplicated across five or more sites with no schema registry and no protocol tests.
- **Strongest subsystems (preserve):** server authority and input re-validation (`battle_runtime.py:1673-1759`), commit-before-fanout shared-worker persistence (`multiplayer_battle.py:795-894`), bridge role/message/session guards (`html5_bridge.py:590-763`), admin loopback/Host/Origin/CSRF guards (`admin_buff.py:193-225`), versioned data-only checkpoints (`battle_persistence.py:19,148-152`), and the H1 graceful-shutdown failure propagation (`app.py:404-418`; `dev/bootstrap.mjs:230-256`).
- **Main Phase 3B tax:** multiplayer currently works as a loopback-favourable, 2-client pipeline with no timestamped/sequenced battle frames; protocol and persistence changes require synchronized edits in bridge allowlists/validators, native dispatch, client decoders and state reducers, and none of those contracts has an automated test.

## 1. Multiplayer synchronization

### 1.1 Replication path (OBSERVED)

1. Client input: `www/html5/battle_input.js:BattleInput` produces one 24-px step; `combat_state.js:beginPredictedStep` (991-1039) locally validates geometry and predicts presentation only. `combat_protocol.js:encodeMoveForward` (11-16) frames C501 as `u16 startX, u16 startY, u8 direction, u32 sceneId`.
2. WebSocket edge: `html5_bridge.NativeGuard` validates role, ID allowlist and C501 shape (`decode` path: `html5_bridge.py:44-49,189-203,302-327`), then relays validated bytes to the fixed loopback TCP destination (`html5_bridge.py:35,625-630`).
3. Native dispatch: GATE `_client_handler` resolves the bound profile; managed rooms delegate to `MultiplayerGate.handle` (`sixcube_server.py:1055-1062`), which forwards only `INPUT_MESSAGES = {501,503,510,514}` to `BattleService.submit_input` (`multiplayer_gate.py:29,558-562`).
4. Worker serialization: `submit_input` enqueues non-blocking; `_handle` re-checks match phase, membership (`connected`/`entered`/`left`), message and length bounds, then appends to the match input deque (`multiplayer_battle.py:717-749`).
5. Authoritative simulation: one shared `BattleService` worker thread runs a 20-ms tick loop (`TICK_SECONDS=.02`, `multiplayer_battle.py:25,243-307`); `_tick` advances the match clock, runs `arena.tick()`, then dispatches queued inputs to `arena.handle_for` for the owning actor (`multiplayer_battle.py:759-793`; `battle_runtime.py:481-490`). `TankActions.handle` validates scene/origin/direction/control state, computes the 24-px candidate and clips against map geometry (`battle_runtime.py:1673-1724`).
6. Fanout: committed packets are filtered per recipient and queued to mailboxes (`battle_participants.py:15-56`; `multiplayer_battle.py:844-894`). Client reducers in `www/html5/scene_protocol.js` (`S1554` at 97-99, `S1564` at 100-110) and `combat_state.js:applyCombatPacket` (695+) animate observed positions; `visualPosition`/`interpolate` (373-404) are presentation only.
7. Authority boundary: every accepted move is re-checked server-side; the client cannot submit accepted coordinates. This matches `SYSTEM_INVARIANTS.md` INV-01/INV-02 and `STATE_OWNERSHIP.md`'s movement row.

### 1.2 Tick model and delivery cadence (OBSERVED, effect on feel UNVERIFIED)

- Simulation target is 50 Hz (`TICK_SECONDS=.02`), but the loop does not promise 50 ticks/s: after an overrun it restarts the cadence at `max(next_tick+TICK_SECONDS, now)`, so wall-clock lateness is dropped (`multiplayer_battle.py:266-294`). The match clock is Unix-epoch ms advanced by real elapsed time while the match is active (`_advance_clock`, 751-757; `_rebase_clock`, 692-715) and pauses when nobody is active. No match tick counter or match-clock value is sent to clients.
- The match's arena is constructed with `clock=match.clock` (`multiplayer_battle.py:470-472`), so arena deadlines/cooldowns live on that epoch clock; checkpoint restore rebases offline time (`battle_persistence.py:148-152`; `_rebase_clock`).
- Delivery is quantized twice: the worker publishes only after the persistence/commit step, and each GATE connection drains presented packets from `tick_actions` while its socket poll timeout is 100 ms after lobby registration (`multiplayer_gate.py:112-118,464-498`; `sixcube_server.py:641-669`). A raw pipeline lower bound per hop is therefore several 20-ms ticks plus up to ~100 ms of GATE polling; actual latency was not measured by this audit.
- Ping/clock: S1003 is sent only in reply to a client C61 (`sixcube_server.py:123-128,1063-1069`); the client pings every 15 s and displays the RTT (`net.js:296-307`, `net.js:178-181`). Cooldown display anchors the server epoch at packet receipt with no half-RTT correction (`combat_state.js:956-960,975-983`). Because both processes run on one host this is cheap locally, but it is not a synchronized clock model.

### 1.3 Interpolation, prediction and correction boundaries (OBSERVED)

- Prediction is one local 24-px step, only when local state/geometry allows (`combat_state.js:991-1039`); it is animation, never acceptance. Blocked/stale poses trigger repair or a stop request instead of a teleport.
- Self movement: ordinary self walking in S1564 is recorded as verified metadata but deliberately not applied to presentation, because the current server sends no positive C501 ACK (`combat_state.js:433-449`; `setVerifiedPosition` 144-147). Corrections therefore arrive as S1554 stops, clipped moveType-5 events, or snapshots; an accepted step that the server clips can leave one step of visual mismatch until a stop/snapshot.
- Remote movement: S1564 carries `(x, y, speed, direction, moveType)` with no timestamp/sequence (`scene_protocol.js:56-59,100-110`; producer `combat_protocol.py:9-11,19-21`). The client starts a local linear tween at receipt time and accelerates queued steps when several arrive together (`combat_state.js:284-289,462-486`), so remote motion pacing follows packet-arrival bursts rather than a shared timebase.
- Stop semantics: `stop_move` is a separate S1554 packet (`combat_protocol.py:23-25`; conversion of structured stops in `immediate_positions`, `combat_protocol.py:77-103`), decoded authoritatively in `scene_protocol.js:97-99` and applied by cancel/replace motions in `combat_state.js:438-443`.

### 1.4 Documented limits re-verified

Verified against `docs/PHASE_2B_REPORT.md:13,17,241-250` and the artifact set:

- **Independent capture clocks, no end-to-end wire correlation ID:** OBSERVED in the protocol design (no sequence/timestamp field in C501/S1554/S1564) and recorded in `docs/PHASE_2B_REPORT.md:17,241`; the trace uses a source-local `eventId` (`multiplayer_battle.py:46-70`), not a wire ID.
- **Browser does not expose the worker match UUID:** client snapshot takes `play.matchId ?? scene?.matchId ?? room?.matchId` (`dev/inspector/client-inspector.mjs:98`) and the comparator marks `match.id` as `fallback` → overall `incomplete` (`dev/inspector/state-comparator.mjs:20-33,75-78`). Artifact `.artifacts/runs/ec0d7e44-9dd4-43c3-9a9e-1714e633052d/snapshots/comparisons-after.json:4-20` shows `status:"incomplete"`, `field:"match.id"`, `status:"fallback"`.
- **Server-only actors absent from client roster:** many `missing` rows in the same comparison artifact; documented at `docs/PHASE_2B_REPORT.md:244-245`.
- Movement observation itself is real for the recorded scenario: `.artifacts/runs/ec0d7e44-…/match.json` records host actor 1 `[516,372] → [564,372]` on map 19/scene 354554, and `report.json` records `movement trace`, `worker movement`, `match movement` PASS; these are pre-existing artifacts, not new measurement.

### 1.5 Synchronization debts

See `DEBT-11`, `DEBT-13`, `DEBT-14`, `DEBT-16`, `DEBT-21` in §6.2.

## 2. Protocol maintainability

### 2.1 Framing and codec map (OBSERVED)

- Wire frame is 8 bytes: `u16 length, u16 messageId, u32 zero, payload` (`server/sixcube_server.py:103-105`; `www/html5/sixcube.js:34-43`). A WebSocket message is not a Sixcube frame; all three parsers reassemble streams independently.
- Three independent frame parsers with different rules:
  - `www/html5/sixcube.js:22-31` — rejects `length < 8 || > 65535`, throws on bad data, caps the residual buffer at 1 MiB.
  - `server/html5_bridge.py:189-203` — rejects `length < 8`, frames a WS payload buffer, kills the WebSocket with 1008/1002 on error.
  - `server/sixcube_server.py:541-559` — accepts `length >= 4`, silently drops one byte on out-of-range lengths to "resynchronize", accepts up to 1,000,000 (unreachable on a `u16` wire field), and queues a policy-file request as if it were a frame.
  These behaviours are not specified in one place and are not cross-tested (see `DEBT-11`).
- Client decoders are a dispatch chain, not a registry: `protocol_m8.js:11-14` tries 11 feature decoders in order; each returns `null` for unowned IDs. Scene/combat codecs are `scene_protocol.js` and `combat_protocol.js`; meta/account/crystal/rooms/economy/shop/mail/world-boss/PvE each have their own module. Server producers are numeric `_frame(...)` calls (31 literal `_frame(<id>` call sites in `sixcube_server.py`) plus feature modules and packet builders in `combat_protocol.py`/`battle_entry.py`/feature `*_protocol`-like modules.
- Bridge allowlists duplicate role/message sets: `ALLOWED_MESSAGES` with a ~60-ID `M8_MESSAGES` set and role frozensets (`html5_bridge.py:44-49`), plus per-message validators (`:279-587`) with hard-coded payload lengths (`:309,336`). The same input IDs are re-listed in `multiplayer_gate.py:29-31`, `multiplayer_battle.py:724,735-737` and client encoders (`combat_protocol.js:11-34`). A new message ID or length change is currently a five-site edit.
- §5 of `docs/NETWORKING.md` and the `game-protocol-development` skill correctly state that no universal protocol test command exists; that is accurate today.

### 2.2 Provenance and registry gaps (OBSERVED)

- Client modules cite schema sources that are absent from the repository: `protocol.js:4` cites `protocol_packets.json`, `scene_protocol.js:4` cites `protocol_m3_scene.json`, `combat_protocol.js:3` cites `protocol_m4_combat.json`; bridge docstrings cite `protocol_m3_rooms.json`/`protocol_m3_scene.json` (`html5_bridge.py:334,368`). No `protocol_*.json` exists in the tree (`Get-ChildItem -Recurse -Filter 'protocol_*.json'` returns nothing), and `.gitignore:20` ignores `/protocol_*.json`, so wire provenance is not distributed or verifiable from the repo.
- `docs/knowledge/protocol/MESSAGE_CATALOG.md` is explicitly a partial scenario catalog and `docs/NETWORKING.md:22` says no exhaustive spec exists. The catalog's movement/entry/exit rows agree with source for the core path, but it cannot serve as a schema registry.
- Mixed units of change: client `PROTOCOL_VERSION` only populates the C52 handshake constants (`protocol.js:11,99-100`) and is not negotiated or validated beyond the `curVersion` discriminator (`html5_bridge.py:216-257`); nothing detects a client/server schema mismatch at startup or per message.

### 2.3 Cost of a two-sided change (OBSERVED)

For one new/changed GATE message a contributor must edit: client encoder/decoder and dispatch chain; bridge `ALLOWED_MESSAGES`; bridge body validator/allowlist branch; `MultiplayerGate` allowlist or `BattleService` input bounds if battle; native handler dispatch; persistence allowlist if checkpointed; docs catalog. The Phase 2B trace work had to add explicit bridge labeling assertions because a wrong message label had already appeared in artifacts (`docs/PHASE_2B_REPORT.md:41`), which is evidence that duplicated literals drift. See `DEBT-05`, `DEBT-10`, `DEBT-20`.

## 3. Concurrency and worker lifecycle

### 3.1 TCP/thread model (OBSERVED)

- `_serve` accepts sockets and starts one daemon thread per connection on every accept, with no connection cap (`sixcube_server.py:1918-1925`); each browser holds three native connections (AUTH transient, GATE, CHAT) plus three bridge `from_native` threads (`html5_bridge.py:703-704`). The count is bounded in practice only by local clients.
- GATE login acquires a per-character lock and a long-lived SQLite connection in a connection-local `ExitStack` (`sixcube_server.py:1214-1232`; `characters.py:158-171`), so each connection thread owns DB handles and runs a polling loop. After lobby registration the GATE socket timeout is 0.1 s (`multiplayer_gate.py:117`), producing ~10 Hz `tick_actions` work (boss/mail/guild checks, `multiplayer_gate.poll`, battle drain, checkpoint) per connection (`sixcube_server.py:641-669`). This is a polling architecture, not an event/multiplexed one; load behaviour above a few local clients is untested.

### 3.2 BattleService serialization (OBSERVED)

- **One global worker thread** (`shared-battle`) serves all shared matches; it is not one worker per match. Matches are ticked in a loop in the same thread (`multiplayer_battle.py:243-294`), and each `Match` has its own arena/clock/mailboxes (`151-196`). `SYSTEM_INVARIANTS.md` INV-04 ("one shared room's state cannot be advanced concurrently") holds, but rooms share the worker's latency budget.
- Command queue: `queue.Queue(maxsize=2048)` (`:203`). Synchronous operations (`start`, `bind`, `entry`, `loaded`, `leave`, `status`, `present`, `drain`, `disconnect`, …) go through `_call`, which enqueues then blocks the calling GATE thread on `done.wait()` with **no timeout** (`:226-241`). `submit_input` is the only non-blocking mutation and drops input if the queue is full (`:717-728`).
- Per-tick work: after each 20-ms deadline the worker ticks every match, collects dirty matches, persists them in one `BEGIN IMMEDIATE` transaction, then publishes committed packets (`:266-294`; `_persist_many` `:798-842`); presentation (`_present`, `:923-930`) runs inside `_queue_for` only for non-resync deliveries. Mailboxes are bounded by bytes: >4 MiB accumulated → cleared and `resync=True`, then a snapshot is re-queued when the match is not dirty (`:861-894`).
- Error containment: exceptions inside one match's tick/persist are caught, stored in `match.error`, and published as status (`:270-285`); the worker continues. Input is then rejected with a retry message (`:744`), but nothing automatically tears down or resyncs the affected room — see `DEBT-13`.

### 3.3 Room hub and mailboxes (OBSERVED)

- `RoomHub` is a process-local singleton guarded by one `threading.RLock` (`multiplayer_rooms.py:151-169`), with generation tokens per GATE registration (`register`, `_peer`, `:333-353,171-176`), bounded per-peer event deques (128; coalescing control events), request-id idempotency digest caching (64 entries) and periodic `_sweep` of invites/queue/reservations/reconnect grace (`:193-208,927-1032`). It holds no I/O while locked, which makes the single global lock tolerable for local scale; it is still a single contention point shared by every GATE thread.
- Synchronization is duplicated in three places: hub membership/grace (`RECONNECT_SECONDS=120`), battle-service connected/entered/left sets and `DISCONNECT_GRACE=120` (`multiplayer_battle.py:27,759-770`), and client reconnect attempts (`net.js:318-337`). Keeping them consistent is manual and untested.

### 3.4 Shutdown and drain (OBSERVED, H1 preserved)

- Path: stop event → `app.main` stops accepting HTTP, sets the native stop event and joins the listener for 25 s; `_serve` closes its listening socket, shuts down every tracked client socket, then joins each handler with **no timeout** (`sixcube_server.py:1930-1938`); `_client_handler` has no stop check in its loop — it ends when its socket is shut down (`:961,1844-1845`, `stop` is only used to filter expected OSErrors). `app.main` then raises if the listener join timed out, calls `service.close(require_clean=True)` (15 s worker join) and re-raises aggregated cleanup errors (`app.py:404-418`; `multiplayer_battle.py:1040-1048`). The runner's `drainServer` requires exit 0, the drain marker and both ports released, and the forced-shutdown negative scenario verifies that a kill is recorded as FAIL (`dev/bootstrap.mjs:230-256`; `docs/PHASE_2B_REPORT.md:101-104`).
- H1 is intact: cleanup failures are collected (`cleanup_errors`, appended `sixcube_server.py:1848-1851`) and forced termination is not promotable. Residual risks: the unbounded handler join inside `_serve` means a handler stuck in an unresponsive syscall can only be caught by the outer 25-s join (which then raises), and there is no per-handler drain deadline/telemetry. See `DEBT-15`.

## 4. Security and input validation

**Confirmed** = source shows the check/weakness; **Unverified** = behaviour/impact not established, no exploit attempted.

| Control / weakness | Label | Evidence |
| --- | --- | --- |
| WebSocket requires a login session cookie, checks session expiry before upgrade, and rechecks it every 5 s while connected | Confirmed | `html5_bridge.py:592-623,675-704`; `SessionLease` `:146-174` |
| Same-origin WebSocket check (scheme, Host, no userinfo/path/query/fragment) | Confirmed | `html5_bridge.py:121-133,595-597` |
| Role/message allowlists (AUTH/GATE/CHAT), ordered handshake (C52/C54/C56/C72/C165), per-message payload shape checks and C54 web-account/profile ownership check | Confirmed | `html5_bridge.py:44-49,205-300`; `characters.bind` `server/characters.py:149-155`; profile owner check `html5_bridge.py:259-268` |
| Server-side ownership/phase checks on accepted input and exits | Confirmed | `multiplayer_gate.py:538-702`; `multiplayer_battle.py:733-749`; `battle_runtime.py:481-490,1673-1724` |
| Malformed-frame handling parity across the three parsers | Unverified/inconsistent | `sixcube.js:22-31` vs `html5_bridge.py:189-203` vs `sixcube_server.py:541-559`; bridge `_validate_body` wraps a fixed exception tuple (`:212-214`), and `MultiplayerGate.handle` catches only `ValueError/KeyError/StopIteration/struct.error` (`:700`) — an unexpected decoder exception tears the GATE connection down |
| Rate limiting/lockout on `/api/login` | **Absent (confirmed)**; brute-force impact unverified | `app.py:221-227`; `auth_store.login` has no attempt counter/delay (`auth_store.py:24-43`); per-account lock only serializes (`account_lifecycle.py:16-22`) |
| Password hashing: salted SHA-256 with no work factor (fast) | **Confirmed weakness** | `auth_store.py:9-10` (`hashlib.sha256(salt+password)`) |
| Login auto-provisions unknown usernames and keeps a short-password local test account (`username == '1'`, length ≥1) | **Confirmed** | `auth_store.py:24-39` |
| Native game token: 32-bit `secrets.randbits(32)` held in process memory, 1 h TTL, sent in the login payload | Confirmed (P3 local-only) | `characters.py:137-146,149-155`; `characters.py:187-196` |
| Web session cookie `HttpOnly; SameSite=Lax`, no `Secure` on HTTP | Confirmed (local HTTP) | `app.py:92-100`; sessions stored in SQLite `auth_store.py:20-21` |
| Admin route guard: actual peer loopback, exact Host:port, Origin for mutations, `Sec-Fetch-Site`, JSON-only, separate CSRF header, preview/confirm receipts, key file outside `www` with symlink/hardlink checks | Confirmed strong | `admin_buff.py:193-225,228-270,293-300,319-471`; `_safe_key_path`/`enable` `:114-168` |
| Admin key file owner/mode enforcement on Windows | Unverified | `admin_buff.py:162` skips the POSIX owner/mode check when `os.name == 'nt'` |
| Asset fallback: TLS certificate/hostname verification disabled and fetched content written under `www/` | **Confirmed weakness** | `app.py:164-181` (`ssl.CERT_NONE`, `check_hostname=False`, `urllib.request.urlopen`) |
| Asset fallback path confinement: `file_path = WWW / path.lstrip("/")` with no normalization before `write_bytes` | **Confirmed weakness** | `app.py:160-180`; a raw HTTP request containing `../` reaches `write_bytes` outside `www/` because only the upstream URL and existence check are used |
| `/api/bots` get/save mutations require only the session cookie (no Origin/CSRF/JSON-content check) | Confirmed; exploitability unverified | `app.py:208-220` |
| `/capi`, guild and character HTTP routes served without a session check | Confirmed behaviour; data-sensitivity impact unverified | `app.py:140-156`; `capi.py:22-90`; `guild_protocol.py:242-275`; `character_info.py:155-201` |
| HTTP JSON body bounded before read | **Absent (confirmed)**; local DoS impact unverified | `app.py:104-110` (`Content-Length` read unbounded; non-numeric raises out of `_read_json`) |
| Loopback-only deployment boundary | Packaged path confirmed; direct-run defaults **not** loopback | `portable_launcher.py:166-168` forces `127.0.0.1 --html5-local`; `app.py:324` defaults `--bind 0.0.0.0`, `sixcube_server.py:1941` defaults `0.0.0.0`, `policy.py:19-31` binds `0.0.0.0:843/41843`; README §9 states LAN is unsupported |

**Accepted local-only posture.** For the supported packaged use (one Windows host, loopback), the session/role/ownership/admin controls are materially stronger than the remaining weaknesses; the P1 items above are rated for the cost of changing that boundary, not as current exploitable remote defects. No unauthenticated remote path is claimed.

## 5. Test coverage

### 5.1 What exists (OBSERVED)

| Surface | Inventory | What it actually proves |
| --- | --- | --- |
| Runner commands | `package.json` scripts: `doctor`, `setup`, `dev:*`, `build:web`, `test:smoke`, `verify`, `scenario:*`, `inspect:*`, `playtest`; zero npm dependencies | Build/serve checks and owned-process orchestration; `test:smoke` is a 1-client browser login smoke, not a test suite (`dev/bootstrap.mjs:348`) |
| Registered scenarios | 4: `movement-replication`, `persistence-restart`, `assertion-negative`, `shutdown-negative` (`dev/scenarios/cli.mjs:11-16`) | One managed two-client room path: room join, selection, match entry, keyboard movement, exit, shutdown; restart/recovery; two harness negative checks |
| Phase 1 harness | `dev/bootstrap.mjs` (CDP browser automation, isolated SQLite backup, owned process cleanup, graceful-shutdown and port-release assertions) | Lifecycle/isolation properties on the recorded runs, not game-rule coverage |
| Phase 2B inspectors | `dev/inspector/{client-inspector,protocol-inspector,state-comparator}.mjs`; bounded metadata-only protocol trace | Observability of one movement window; explicitly not a total causal order and not a verifier of browser receipt beyond captured events |
| Runtime evidence store | 69 pre-existing run directories / 68 reports under `.artifacts/runs/` (plus this audit's `doctor` run = 70/69 at write time); newest PASS runs include `ec0d7e44-…` (movement, 71 s), `454ead7e-…` (`verify`, 76.7 s), `546afa34-…`/`950954e3-…` build checks | Scenario-specific evidence; run folders are private/gitignored and are not a CI artifact |
| Unit/integration/protocol/domain tests | **None**: no `test_*.py`, `*_test.py`, `*.test.js`, `*.spec.*`, `tests/`, `pytest.ini`/`pyproject.toml`, and no `.github/` CI | Nothing; `.gitignore:17-18` excludes `/tests/` and `/tools/` from the distributed tree |

### 5.2 Quantified gap (honest)

- Four scenarios, but effectively **one** multiplayer code path with variants: managed two-client room → battle → exit → shutdown/recovery. `assertion-negative` deliberately asserts the wrong expectation and `shutdown-negative` deliberately kills the server, so they validate the harness rather than gameplay. `persistence-restart` reuses `verify`.
- The movement evidence covers map 19 / scene 354554 in the recorded run, and the standard `verify` room uses the default room map; **no scenario covers** other maps, PvE chapters, world boss, ranked settlement, tournament/round modes, bots beyond the default room roster, economy/guild/admin mutations, malformed-frame fuzzing, or concurrent multi-room load.
- Scale: 237 Python server modules, 93 `*_actions.py` tank modules, 178 client JS modules and 149 JSON catalogs (243.2 MB of catalog JSON) are shipped. There is no line/branch coverage tooling, so no coverage percentage can honestly be quoted; the gap is categorical (no unit/integration layer at all), not a modest shortfall.
- Highest-risk uncovered areas: (1) malformed/truncated protocol frames at bridge/native/client boundaries; (2) shared-worker error recovery (`match.error`) and disconnect/reconnect during a live match; (3) persistence compatibility/migration and corruption handling; (4) solo/PvE/world-boss and ranked settlement paths; (5) economy/admin preview-confirm idempotency and claim atomicity; (6) client prediction correction on clipped/blocked moves; (7) any multi-room/load or thread-leak behaviour.
- The Phase 2B acceptance evidence is real but scope-limited; AC-2B-41 was waived and independent positive replay is the recorded run set, not a fresh-agent run (`docs/PHASE_2B_REPORT.md:233,241-250,252-267`). Phase 2C has missing implementation and missing documentation (no uncommitted 2C work found), so its promised workflow/quality gates do not exist and no test-growth mechanism from that phase can be assumed.

## 6. Technical debt register

### 6.1 Re-verification of the existing `docs/TECHNICAL_DEBT.md`

| Original claim (priority) | Verdict | Current evidence |
| --- | --- | --- |
| Local-only deployment boundary (High before exposure) | **KEEP** (still accurate; direct-run defaults are broader than the packaged path) → `DEBT-01` | `portable_launcher.py:166-168`; `app.py:324,246-257`; `sixcube_server.py:1941`; `policy.py:19-31`; `README.md:129-149` |
| Password storage + test-account exception (High) | **KEEP, extend** — add auto-provisioning and no login throttling → `DEBT-02` | `auth_store.py:9-10,24-43`; `app.py:221-227` |
| Upstream TLS verification disabled (High before remote asset use) | **KEEP** → `DEBT-03` | `app.py:164-181` (`CERT_NONE`, `check_hostname=False`) |
| No tracked automated test suite (Medium) | **KEEP, clarify** — browser scenarios exist; unit/integration/protocol/CI still absent → `DEBT-04` | `package.json`; `dev/scenarios/cli.mjs:11-16`; file-search evidence in §5.1; `.gitignore:17-18` |
| Large protocol handler owns many concerns (Medium) | **KEEP, UPGRADE within P2 to top structural item** → `DEBT-05` | `sixcube_server.py` 1,958 lines; `_client_handler` spans 567–1883 (1,317 lines) with 16 nested `def` closures and 48 `mid ==` dispatch branches (55 file-wide); per-connection DB/session state |
| Combat core and feature fan-out (Medium) | **KEEP** → `DEBT-06` | `battle_runtime.py` 1,779 lines; 93 `*_actions.py`; 237 server modules; `battle_view.js` 1,263 lines; `combat_state.js` 1,148 lines |
| Asset provenance incomplete (Medium before redistribution) | **KEEP** (claim accurate; remediation action IMPROVE) → `DEBT-07` | No repository provenance ledger found; `.gitignore:22` excludes `**/provenance/`; `docs/DEVELOPMENT.md:60` only notes bundled Ruffle/Python licenses |
| Bundled SQLite is production-like user state (Low/operational) | **KEEP** (claim accurate; remediation action IMPROVE) → `DEBT-08` | `storage.py:14,52-56`; `portable_launcher.py:110-113`; runner isolation works (`dev/bootstrap.mjs:80-84`) but app.py itself has no bundled-save guard |
| Graph search/flow coverage partial (audit limitation) | **KEEP as audit limitation** | `docs/DEVELOPMENT.md:62-64`; `docs/knowledge/KNOWN_LIMITATIONS.md`; not a product-debt row |
| Existing safeguards worth preserving | **KEEP** (re-verified) | §4 confirmed rows; `docs/TECHNICAL_DEBT.md:17-19` remains accurate |

No original claim was falsified. Two need sharper wording (test-suite scope, large-handler magnitude); the TLS/password claims are unchanged in substance.

### 6.2 Consolidated register (21 findings)

| ID | Sev | Finding / impact | Effort | Reg. risk | Action | Label | Key evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DEBT-01 | P1 | Deployment boundary is launcher-only: packaged path is loopback, but direct `app.py`/`start_sixcube()`/policy servers default to all interfaces with cookie auth over plaintext HTTP; one accidental flag omission exposes game+admin surface. | S | low | IMPROVE | OBSERVED | `portable_launcher.py:166-168`; `app.py:246-257,324`; `sixcube_server.py:1941`; `policy.py:19-31`; `README.md:129-149` |
| DEBT-02 | P1 | Password storage is a single salted SHA-256 (fast, no KDF), `/api/login` auto-creates any unknown username, username `1` accepts a 1-character password, and there is no rate limit/lockout. Compromise impact moves from "local nuisance" to "credential compromise" on any exposure. | M | med | IMPROVE | OBSERVED | `auth_store.py:9-10,24-43`; `app.py:221-227`; `account_lifecycle.py:16-22` |
| DEBT-09 | P1 | Missing-asset fallback joins the raw URL path onto `WWW` and `write_bytes` without normalizing; a raw request containing `../` can write attacker-influenced upstream bytes outside `www/` (arbitrary file create/overwrite within process permissions), unauthenticated. | S | low | REFACTOR | OBSERVED | `app.py:160-189` (`file_path = WWW / path.lstrip("/")`, `file_path.write_bytes(data)`); exploitability not runtime-tested |
| DEBT-12 | P1 | Every synchronous worker operation blocks a GATE handler thread on `done.wait()` without timeout; the queue is bounded at 2048 and `_call` re-raises generic errors. A slow DB commit or expensive room tick stalls all players' sockets; no cancellation/progress signal, and `submit_input`'s `False` (queue full) is ignored by the GATE, so input can be dropped silently. | M | med | IMPROVE | OBSERVED | `multiplayer_battle.py:203,226-241,266-294,717-728`; `multiplayer_gate.py:558-561`; `storage.py:62` (10 s SQLite timeout) |
| DEBT-03 | P2 | Asset fallback disables TLS verification (`CERT_NONE`/`check_hostname=False`), accepts unbounded response bytes and caches them into the served tree; asset integrity is MITM-able for missing assets. | S | low | IMPROVE | OBSERVED | `app.py:164-181` |
| DEBT-04 | P2 | No unit/integration/protocol/domain test suite, no CI, no coverage tooling; only browser scenarios. Protocol/persistence/economy changes cannot be characterized or regression-tested cheaply. | L | low | IMPROVE | OBSERVED | §5.1 evidence; `package.json`; `.gitignore:17-18`; `dev/scenarios/cli.mjs:11-16` |
| DEBT-05 | P2 | `sixcube_server.py` is a 1,958-line integration module; `_client_handler` alone is 1,317 lines with 16 nested closures, 48 `mid ==` dispatch branches (55 file-wide) and both managed and solo authority paths. Changes cross concerns and are hard to isolate. | L | med | REFACTOR | OBSERVED | `sixcube_server.py:567-1883`; handler-level closures/locals at `:567-593`; dispatch `:1030-1842` |
| DEBT-06 | P2 | Gameplay/feature fan-out: `BattleArena` is 1,779 lines, 93 tank action modules and client battle code (`battle_view.js` 1,263 lines, `combat_state.js` 1,148 lines) change in lockstep with packet schema; cross-cutting changes are broad. | L | med | IMPROVE | OBSERVED | file inventory; `battle_runtime.py`; `www/html5/battle_view.js`, `combat_state.js` |
| DEBT-07 | P2 | No repository-wide asset/licence provenance ledger for original art/audio/SWF/packed data; `.gitignore:22` excludes a provenance directory; redistribution could proceed without verified rights. | M | med | IMPROVE | OBSERVED | `.gitignore:22`; file search for provenance/licence ledger; `docs/DEVELOPMENT.md:60` |
| DEBT-10 | P2 | No schema registry or machine-checked wire contract. Client comments cite `protocol_*.json` sources that do not exist in the tree (and are gitignored), so field layouts are only verifiable by source archaeology; one new ID is a five-site edit with no mismatch detection. | M | med | IMPROVE | OBSERVED | `protocol.js:4`; `scene_protocol.js:4`; `combat_protocol.js:3`; `html5_bridge.py:334,368`; `.gitignore:20`; absence search in §2.2 |
| DEBT-11 | P2 | Three framing parsers implement different limits and error policies (client kills WS, bridge kills WS, native silently drops bytes; 8-byte vs 4-byte minimum; 64 KiB vs 1 MiB checks). A malformed stream is handled inconsistently and is untested. | M | med | IMPROVE | OBSERVED | `sixcube.js:22-31`; `html5_bridge.py:189-203`; `sixcube_server.py:541-559` |
| DEBT-13 | P2 | A tick/persist exception sets a sticky `match.error`; inputs are rejected with a retry tip, but there is no automatic teardown, resync or bounded retry. The room can remain "alive" in `matches` until everyone leaves/grace expires. | M | med | IMPROVE | OBSERVED | `multiplayer_battle.py:270-285,744,849-859`; status surfaced `multiplayer_gate.py:482-483` |
| DEBT-14 | P2 | Persistence is coupled to the 20-ms simulation cadence: dirty matches are dumped and committed in one `BEGIN IMMEDIATE` transaction after each tick on the single worker; WAL is only set on first-time DB import, not on existing databases. Write amplification/co-serialization is real; its frame-latency cost is unmeasured. | M | high | IMPROVE | OBSERVED | `multiplayer_battle.py:266-294,798-842`; `battle_persistence.py:126-152`; `storage_import.py:55-66`; `storage.py:127-146` |
| DEBT-15 | P2 | One OS thread per TCP connection, no cap; up to 3 native + 3 bridge relay threads per browser during login (2+2 steady after AUTH closes), each GATE connection owning a SQLite connection and polling at ~10 Hz. Shutdown joins handlers without a deadline inside `_serve`, then relies on the outer 25-s join to fail loudly; no load test. | M | med | IMPROVE | OBSERVED | `sixcube_server.py:1918-1925,1930-1938,1844-1851`; `html5_bridge.py:703-704`; `multiplayer_gate.py:112-118`; `app.py:404-418`; `dev/bootstrap.mjs:230-256` |
| DEBT-16 | P2 | No scenario exercises mid-match disconnect/reconnect. Client recovery closes all three channels and re-runs AUTH/GATE/CHAT; server reattach depends on `multiplayer_room_id` + 120 s grace and `BattleService._bind`. Correctness/UX of in-battle reconnection is unverified. | M | med | IMPROVE | OBSERVED absence + UNVERIFIED behaviour | `net.js:318-337,347-348`; `multiplayer_gate.py:58-67`; `multiplayer_battle.py:27,624-634`; existing scenarios §5.1 |
| DEBT-17 | P2 | Client distribution is heavy: 6,465 files / 2,144.7 MB under `www/html5`, 149 JSON catalogs totalling 243.2 MB (largest 63.4 MB), many fetched with `cache:'no-store'`, parsed on demand. Load/memory cost unmeasured; no catalog index/lazy-manifest strategy. | L | low | IMPROVE | OBSERVED (cost UNVERIFIED) | file inventory; e.g. `m81314_assets.js:11`, `m6_assets.js:181`, `m7_assets.js:93` |
| DEBT-21 | P2 | Battle frames carry no match tick/sequence/server timestamp; interpolation uses receipt time and accelerates queued steps when packets batch, and delivery is batched by the 100-ms GATE poll. Motion pacing is therefore arrival-dependent and cannot be correlated end-to-end (report limitation). | M | med | IMPROVE | OBSERVED | `scene_protocol.js:56-59,100-110`; `combat_protocol.py:9-25`; `combat_state.js:284-289,373-404,462-486`; `multiplayer_gate.py:117`; `docs/PHASE_2B_REPORT.md:17,241` |
| DEBT-08 | P3 | The bundled SQLite file is the default save; `app.py` has no guard that rejects running against it during experiments (the launcher/harness enforce isolation instead). One careless direct run can mutate player state. | S | low | IMPROVE | OBSERVED | `storage.py:14,52-56`; `portable_launcher.py:110-113`; `dev/bootstrap.mjs:80-84` |
| DEBT-18 | P3 | Native game token is 32-bit, in-memory, 1 h TTL, copied to the browser; session cookie lacks `Secure` on HTTP. Acceptable only because the supported path is loopback; incompatible with any exposed deployment. | S | med | KEEP | OBSERVED | `characters.py:137-146,149-155`; `app.py:92-100` |
| DEBT-19 | P3 | HTTP edge validation gaps: `/api/bots/*` mutations are session-only (no Origin/CSRF), compatibility routes (`/capi`, guild/character HTTP) are served without session checks, and `_read_json` reads an unbounded `Content-Length` before parsing. Low risk under loopback; blocks any exposure. | S | low | IMPROVE | OBSERVED (impact UNVERIFIED) | `app.py:104-110,140-156,208-220`; `capi.py:22-90`; `guild_protocol.py:242-275`; `character_info.py:155-201` |
| DEBT-20 | P3 | Maintenance drift: `storage.py:66-67` tells operators to run `tools/migrate_sqlite.py`, but `tools/` is absent and gitignored; checkpoints are `VERSION=1` with reject-only restore (no migration path/test); bridge allowlist/validator/dispatch coverage is a three-edit manual contract. | S–M | low | REFACTOR | OBSERVED | `storage.py:66-67`; `.gitignore:18`; `battle_persistence.py:19,148-152`; `html5_bridge.py:44-49,279-300`; `sixcube_server.py:1030-1842` |

### 6.3 Prioritized hardening backlog input

1. **Before any exposure (blockers):** `DEBT-09`, `DEBT-12`, `DEBT-01`, `DEBT-02`, `DEBT-03`, `DEBT-19`.
2. **Phase 3B protocol/worker correctness:** `DEBT-10`, `DEBT-11`, `DEBT-21`, `DEBT-13`, `DEBT-14`, `DEBT-16` (add a reconnect scenario before changing grace/tick semantics).
3. **Testability and characterization:** `DEBT-04` first (codec round-trip + malformed-frame unit tests, then a protocol-level integration test over the bridge/native boundary), then regression baselines for `DEBT-05`/`DEBT-14`.
4. **Structural/refactor work with change-cost payback:** `DEBT-05`, `DEBT-20`, `DEBT-10` (registry), `DEBT-15` (connection/event model) — sequence after tests exist.
5. **Cleanup/operational:** `DEBT-06`, `DEBT-07`, `DEBT-08`, `DEBT-17`, `DEBT-18` (only if the deployment boundary changes).

## 7. Evidence ledger

### 7.1 Commands executed by this audit

- `npm run doctor` → PASS, exit 0, evidence `.artifacts/runs/d25a9fb5-f692-415c-8552-5d909fb05a73/` (allowed command; no browser scenario).
- `git status --short`, `git branch --show-current`, `git log --oneline -5` → worktree matches the documented uncommitted Phase 1/2B state (`main` at `c1cf0f2b`; 7 modified tracked files; untracked `docs/`, `dev/`, `AGENTS.md`, `package.json`).
- Read-only inventory/count commands: file counts and byte sizes under `www/html5`, `server/`; searches for test files (`test_*.py`, `*_test.py`, `*.test.js`, `*.spec.mjs`), CI config, `pytest.ini`/`pyproject.toml`, `protocol_*.json`, `tools/`, provenance directories (all negative where stated).
- Source greps for `_frame(`, `make_tick`, `1003`, `TICK_SECONDS`, `queue.Queue`, `done.wait`, `ALLOWED_MESSAGES`, `_validate_m`, `SessionLease`, `hash_pw`, `CERT_NONE`, `journal_mode`, `beginPredictedStep`, `verifiedPosition`, `decodeCombatPacket`, `recover(`, `stop` usage in handlers.
- No heavy/browser command was run: **no** `verify`, `playtest`, `scenario:run`, `dev:*`, DB write, or live exploit attempt.

### 7.2 Source and documentation read

- Repository rules/docs: `AGENTS.md`, `README.md` §9, `.gitignore`, `docs/TECHNICAL_DEBT.md`, `docs/ARCHITECTURE.md`, `docs/NETWORKING.md`, `docs/DEVELOPMENT.md`, `docs/PHASE_1_REPORT.md`, `docs/PHASE_2B_REPORT.md`, `docs/reviews/PHASE_2B_REVIEW.md`, `docs/reviews/PHASE_2C_REVIEW.md`, `docs/knowledge/{INDEX,CODE_MAP,SYSTEM_INVARIANTS,STATE_OWNERSHIP,KNOWN_LIMITATIONS}.md`, `docs/knowledge/gameplay/{MOVEMENT,MATCH_LIFECYCLE}.md`, `docs/knowledge/protocol/{MESSAGE_CATALOG,STATE_SYNCHRONIZATION}.md`, `docs/knowledge/server/{SESSION_LIFECYCLE,PERSISTENCE}.md`.
- Server: `html5_bridge.py`, `sixcube_server.py`, `multiplayer_gate.py`, `multiplayer_battle.py`, `multiplayer_rooms.py`, `battle_runtime.py` (dispatch/input paths), `combat_protocol.py`, `battle_participants.py`, `battle_persistence.py`, `storage.py`, `storage_import.py`, `auth_store.py`, `characters.py`, `account_lifecycle.py`, `app.py`, `portable_launcher.py`, `policy.py`, `admin_buff.py`, `capi.py`, `guild_protocol.py` (HTTP handler), `character_info.py` (HTTP handler).
- Client: `www/html5/sixcube.js`, `protocol.js`, `protocol_m8.js`, `scene_protocol.js`, `combat_protocol.js`, `combat_state.js` (prediction/interpolation/reducer paths), `net.js` (roles/reconnect/heartbeat), `battle_input.js` (referenced), `index.html` script entry.
- Dev harness: `dev/bootstrap.mjs`, `dev/scenarios/cli.mjs`, `dev/inspector/client-inspector.mjs`, `dev/inspector/state-comparator.mjs`; skill claim checked in `.agents/skills/game-protocol-development/SKILL.md`.
- Artifacts read: `.artifacts/runs/ec0d7e44-…/{report.json,match.json,snapshots/comparisons-after.json}`, `.artifacts/runs/454ead7e-…/restart.json`; run-store inventory (69 run dirs / 68 reports before this audit's doctor run; 70/69 after).
- Sibling audit read for de-duplication: `docs/audits/ARCHITECTURE_AUDIT.md` (architecture findings; this document focuses on synchronization/protocol/concurrency/security/test debt and does not restate its module-boundary analysis).

### 7.3 Audit limitations

- Static analysis only: no live browser session, no runtime latency/throughput measurement, no fuzzing, no load test, no exploit attempt. Performance and pacing claims are source-derived and explicitly marked unverified; the runtime-measurement owner owns those numbers.
- Line numbers refer to the current worktree and will shift; docs claims were re-read against source, not re-executed, except where an existing artifact is cited.
- `.artifacts/runs/` is gitignored/private; only sanitized metadata and aggregate statuses were read. `data/bangbang.sqlite3` was not opened or modified.
- No claim is made about Phase 2C workflow/gates/templates (no implementation artifacts exist; no uncommitted 2C work found) or about unrecorded runtime behaviour; absence of a finding is not evidence of absence of a defect.
