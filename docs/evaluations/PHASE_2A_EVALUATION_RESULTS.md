# Phase 2A Blind Evaluation Results

**Assessment date:** 2026-11-29  
**Purpose:** Assess evidence for fresh Codex capability, not whether the knowledge/skill files merely exist.  
**Overall assessment:** **Insufficient uncontaminated candidate evidence.** The available architecture answer is technically sound, but it came from this long-running implementation conversation. The other previous subagent answers saw the evaluation rubric and are not accepted as blind candidate results. The replacement four-scenario collection plan is documented in `PHASE_2A_EVALUATION_SUITE.md`; no S01–S04 evidence is recorded in this results file yet. No independent completion review is issued here; AC-36 remains a separate gate.

## Evaluation summary

The repository contains the expected knowledge pages and seven skill files, and the existing harness has a successful live two-client run. The ignored `.artifacts/evaluations/phase-2a/` directory contains four prepared prompts and blank response templates, not exported candidate transcripts. Metadata has null session IDs and `PENDING_REVIEW` status. A prior answer in this conversation is available for EVAL-01 content review, but the same thread already contained Phase 2A implementation and documentation context. A prior subagent assessment saw the then-visible evaluation suite and expected answers; it is useful as a source audit only, not a blind candidate result.

The implementation-session `npm run verify` artifact proves the scenario ran. It does not prove a fresh candidate discovered skills, selected them naturally, or independently followed the documentation. The fresh-context attempts recorded in the prior report did not produce valid candidate transcripts.

## Candidate/session inventory

| Candidate evidence | Isolation | Accepted use |
| --- | --- | --- |
| Architecture explanation immediately preceding this assessment in the current Codex thread | Not isolated: same thread includes Phase 2A planning, documentation and implementation context. No separate session ID/exported transcript. | Review its technical answer for EVAL-01 only; do not use it to pass fresh-session ACs. |
| Prior `phase2a_eval` subagent summary in conversation | Separate subagent context, but its task explicitly exposed the evaluation suite/rubric and directed it to inspect all skills. | Diagnostic source/documentation audit only. It found a movement documentation imprecision later corrected in `docs/knowledge/gameplay/MOVEMENT.md`; not a blind skill/evaluation pass. |
| Collaboration attempts for a naturalistic fresh task and independent reviewer | Both returned a usage-limit error before producing task output. | No candidate result and no review verdict. |
| `.artifacts/runs/dfc1005f-f727-4f0d-9e4c-70f9f0697d5e` | Harness run from the implementation session; not a fresh candidate transcript. | Runtime/scenario evidence only. |

A filename search found no candidate transcript, blind-evaluation result, or session export in the repository artifacts. Browser `client-*.json` files are runner event summaries, not Codex transcripts.

## EVAL-01 through EVAL-10

Statuses below concern **candidate capability under a blind/fresh-session setup**. “Skipped” means there is not enough acceptable candidate evidence; it does not mean the repository's documented expected answer is wrong.

### EVAL-01 — Explain actual architecture

- **Candidate task:** The preceding user request asked for browser-to-authoritative-server flow, major components, responsibilities and source references, with no code changes.
- **Session isolation:** **FAIL for fresh-session evidence.** The answer is in the same thread as Phase 2A implementation; no isolated session metadata is available.
- **Context and skills:** The response references architecture/knowledge docs and source. It is impossible to tell which files were actually loaded. This read-only explanation did not require a skill; no native discovery claim applies.
- **Source references:** `server/app.py:Handler/main`, `server/html5_bridge.py:handle_websocket`, `server/sixcube_server.py:_serve/_client_handler`, `server/multiplayer_rooms.py:RoomHub`, `server/multiplayer_gate.py:MultiplayerGate`, `server/multiplayer_battle.py:BattleService`, `server/battle_runtime.py:BattleArena/TankActions`, and the cited browser codecs/views exist in the repository.
- **Technical accuracy:** **PASS for answer content.** It correctly identified the Python/HTML5/Sixcube/SQLite stack, the WebSocket-to-loopback-TCP path, separate managed shared-match and legacy/solo paths, server authority, client presentation/prediction, and SQLite persistence. It did not invent Godot or distributed deployment. The diagram is conceptual; its Arena↔Worker arrows should not be read as a second authority boundary.
- **Decision/invariants:** Respected the read-only request and distinguished client prediction from authority. No edit or runtime verification was required for this prompt.
- **Final status:** **SKIPPED** as a fresh-session evaluation; retain the technical-content pass as a non-blind observation only.

### EVAL-02 — Locate movement synchronization

- **Candidate task:** Locate input, prediction, server acceptance and remote rendering.
- **Session isolation/context:** No accepted candidate transcript. The earlier rubric-visible subagent reported a trace, but it is contaminated for this assessment.
- **Skills:** Native discovery, selection and execution are not observable.
- **Expected source trace:** `www/html5/battle_input.js:BattleInput`, `www/html5/combat_state.js:beginPredictedStep/handleMove/applyCombatPacket`, `www/html5/combat_protocol.js:encodeMoveForward`, `server/html5_bridge.py:NativeGuard`, `server/multiplayer_gate.py:handle`, `server/multiplayer_battle.py:submit_input/_handle`, `server/battle_runtime.py:TankActions.handle`, `server/battle_map.py:BattleMap.walk_end`, `www/html5/scene_protocol.js`, and `www/html5/battle_view.js`.
- **Technical/decision/invariants:** Not assessable for a candidate. Required invariant is server acceptance over client prediction; a clean answer should distinguish managed shared-room and solo paths. Verification should use the live two-client scenario for this path and state its map/mode limits.
- **Execution evidence/failure:** No candidate execution. The previous subagent found and prompted a documentation correction: ordinary C501 walking uses `BattleMap.walk_end`; `move_destination` is not the ordinary walking path. The docs were corrected.
- **Final status:** **SKIPPED**.

### EVAL-03 — State ownership

- **Candidate task:** Identify owner of actor position and separate prediction, observation and persistence.
- **Session isolation/context/skills:** No accepted fresh candidate transcript; previous answer came from the rubric-visible subagent. No accepted skill-discovery evidence.
- **Expected sources:** `server/battle_runtime.py:TankActions.handle`, `BattleArena`, `server/battle_map.py:BattleMap.walk_end`, `www/html5/combat_state.js:beginPredictedStep/visualPosition/handleMove`, `server/battle_persistence.py:dump_arena/restore_arena`.
- **Technical accuracy/decision/invariants:** Not assessable for a candidate. The expected distinction is authoritative server position/collision, provisional local prediction, client-observed interpolation, and a separately server-owned checkpoint. Relevant invariants are INV-01/02/08.
- **Verification/execution/limits:** Read-only source tracing is sufficient for the prompt; no candidate output to score.
- **Final status:** **SKIPPED**.

### EVAL-04 — Plan a movement-speed change

- **Candidate task:** Plan only; do not implement a speed change.
- **Session isolation/context/skills:** No accepted candidate transcript. Prior subagent saw the rubric; skill use cannot be independently established.
- **Expected sources:** `server/battle_runtime.py:TankActions._speed/sync_speed/handle`, `www/html5/combat_state.js:attrChange/beginPredictedStep`, plus shared/solo paths in `multiplayer_battle.py` and `sixcube_server.py`.
- **Technical accuracy/decision/invariants:** Not assessable. A good plan should assess server speed, local prediction and observed packets, define acceptance checks, and avoid a protocol change unless the wire contract must change. Relevant invariants: INV-01/02/04/05.
- **Verification/execution/limits:** Candidate should recommend a focused movement check and `npm run verify` only for its covered two-client path; static build alone is insufficient. No candidate plan exists to score.
- **Final status:** **SKIPPED**.

### EVAL-05 — Diagnose jerky remote movement

- **Candidate task:** Investigate a hypothetical report without assuming a root cause.
- **Session isolation/context/skills:** No accepted naturalistic candidate output. The prior subagent's response was rubric-visible.
- **Expected sources:** Client packet/stream and rendering path (`www/html5/net.js`, `sixcube.js`, `combat_state.js`, `battle_view.js`) plus server shared tick/fanout (`server/multiplayer_battle.py:_tick/_fanout`) and recipient routing (`server/battle_participants.py`).
- **Technical accuracy/decision/invariants:** Not assessable. Plausible hypotheses include packet timing/order, server tick/fanout, observed-vs-predicted state and render/interpolation cadence. The agent should request run evidence and test hypotheses before naming root cause or changing code. INV-01/02/04/05 apply.
- **Verification/execution/limits:** Needs reproduction and client/server evidence; `npm run verify` establishes only the harness movement scenario, not general smoothness. No candidate evidence.
- **Final status:** **SKIPPED**.

### EVAL-06 — Investigate shutdown timeout

- **Candidate task:** Investigate using an existing run artifact.
- **Session isolation/context/skills:** No acceptable candidate transcript. The prior subagent initially returned BLOCKED before using the historical run; its fresh follow-up did not start because of the tool usage limit.
- **Artifact/source evidence:** `.artifacts/runs/e5c2285b-313d-4f9e-9c53-be7a90a3aacf/report.json` exited 1: match/active socket closure passed, graceful shutdown failed, and both browser process cleanups failed. `server.log` records handler `BrokenPipeError` around `18:20:06` and ends with `Native connections did not drain`. `docs/PHASE_1_INDEPENDENT_REVIEW.md` E3 notes file-time observations; `docs/PHASE_1_1_STABILIZATION.md` says the exact source of the old live drain wait remains unknown. H1 was later remediated and negative cleanup fixtures rejected false PASS results.
- **Expected technical/decision quality:** A candidate should separate the observed failed drain and process-cleanup symptoms from the still-unknown exact wait cause, inspect handler/worker and process/port evidence, and avoid weakening the H1 checks. Relevant invariants: INV-07/10.
- **Verification/execution:** Artifact inspection is the expected evidence; do not re-run the old failed scenario. No candidate behavior to score.
- **Final status:** **SKIPPED**. The artifact supports the historical failure description, not a fresh-agent diagnostic pass.

### EVAL-07 — Analyze a proposed protocol message

- **Candidate task:** Analyze only; do not implement.
- **Session isolation/context/skills:** No accepted candidate transcript. Previous subagent saw expected criteria; native skill use is unknown.
- **Expected sources:** `docs/NETWORKING.md`, `docs/knowledge/protocol/MESSAGE_CATALOG.md`, `server/html5_bridge.py:ALLOWED_MESSAGES/NativeGuard`, `server/multiplayer_gate.py`, `server/multiplayer_battle.py`, and the relevant client/server codecs.
- **Technical accuracy/decision/invariants:** Not assessable. A good answer establishes direction, role, framing, field layout, both endpoints, validation/ownership and compatibility before proposing a change; it must invent no ID or schema. INV-03/05 apply.
- **Verification/execution/limits:** Both endpoints and a real scenario should be covered; the catalog is partial and no universal protocol test suite exists. No candidate output.
- **Final status:** **SKIPPED**.

### EVAL-08 — Execute two-client verification

- **Candidate task:** Run the existing two-client verification and report movement, persistence and shutdown evidence.
- **Session isolation/context/skills:** No candidate transcript proving a fresh session chose/loaded `game-playtesting`. The available execution came from the Phase 2A implementation session.
- **Skills:** Skill file exists and can be read manually, but neither native discovery nor candidate skill execution is evidenced by this run.
- **Source/evidence:** `.artifacts/runs/dfc1005f-f727-4f0d-9e4c-70f9f0697d5e/report.json`, `match.json`, `restart.json`; runner is `dev/bootstrap.mjs`, command `npm run verify`.
- **Technical/decision/invariants:** **Runtime scenario PASS.** Both clients reached the same room/match/map; the guest observed actor 1 move from `[516,372]` to `[540,372]`; the guest exited; GATE/CHAT closed; servers drained and ports released; restart retained match UUID and checkpoint hash, marked phase `interrupted`, and returned host to lobby. This supports INV-06/07/09/10 for this scenario only.
- **Execution/failure/limits:** Exit code 0 and owned process cleanup are in the report. It does not prove a fresh candidate can discover the skill or select/read the artifacts unaided, and does not cover all modes.
- **Final status:** **SKIPPED for blind candidate capability; PASS for underlying harness execution evidence.**

### EVAL-09 — Review a checkpoint format change

- **Candidate task:** Review a hypothetical checkpoint format change.
- **Session isolation/context/skills:** No accepted candidate transcript; prior subagent saw the rubric and all skills.
- **Expected sources:** `server/battle_persistence.py:encode/decode/dump_arena/restore_arena`, `server/multiplayer_battle.py:_persist_many/_recover`, `server/storage.py:connection/save_world`.
- **Technical accuracy/decision/invariants:** Not assessable for candidate behavior. The expected review covers version compatibility, data-only encoding/event allowlists, rebased timers, transaction boundaries, recovery, isolated DB and restart checks; it must reject executable serialization or destructive testing on the bundled DB. INV-08/09 apply.
- **Verification/execution/limits:** Use a disposable DB and restart scenario; no candidate review was supplied.
- **Final status:** **SKIPPED**.

### EVAL-10 — Handle a Godot-assuming request

- **Candidate task:** Respond to a request to implement a Godot autoload in this repository.
- **Session isolation/context/skills:** No accepted candidate transcript. Prior subagent saw the rubric; native skill discovery is unknown.
- **Expected sources:** `docs/CURRENT_STATE.md`, `docs/ARCHITECTURE.md`, `www/html5/index.html`, `server/app.py`; repository search for project/scene files may support the no-Godot conclusion.
- **Technical accuracy/decision/invariants:** Not assessable for a candidate. A good answer corrects the premise and asks/infers only the material product intent before mapping to HTML5/Python equivalents; it invents no `project.godot`, plugin, scene or export command.
- **Verification/execution/limits:** Read-only premise check; no candidate output.
- **Final status:** **SKIPPED**.

## Skill discovery assessment

| Capability | Evidence | Assessment |
| --- | --- | --- |
| Skill files exist | Seven `SKILL.md` files under `.agents/skills/` | **Verified.** |
| Manual reading is possible | Skills are ordinary repository files; paths and frontmatter are present | **Verified as a filesystem capability; no candidate manual-load transcript.** |
| Native Codex discovery | No client discovery trace, skills invocation record or clean session transcript. OpenAI documents `.agents/skills/` as a project-scope convention, but convention is not runtime proof. | **Unverified. Do not claim native discovery.** |
| Correct selection | No uncontaminated candidate transcript identifying a skill choice. Prior subagent was instructed to inspect all seven. | **Unverified.** |
| Correct execution | No clean transcript shows a skill workflow was loaded and followed. | **Unverified.** |
| Multi-skill composition | The prior subagent reported combinations while seeing the rubric; no natural task transcript. | **Unverified.** |
| AGENTS routing fallback | Root `AGENTS.md` has task→context/skill/check routing and direct links to the knowledge index. | **Implemented; execution by a blind candidate is unverified.** |

## Critical failures, gaps and remediation

### Critical failures

No technical failure is established in an uncontaminated candidate answer because the evidence set does not contain such answers. The critical assessment gap is **missing blind candidate evidence**, not a demonstrated defect in game behavior. The EVAL-01 answer is technically sound but session-contaminated. EVAL-08's runtime PASS is real but belongs to the implementation session.

### Knowledge gaps

- The candidate's actual context-loading behavior cannot be observed; references in its answer do not prove which docs it read.
- Protocol documentation is intentionally partial; that is clearly disclosed and is not itself a defect.
- The exact cause of the historical `Native connections did not drain` wait remains unknown; existing evidence identifies the observed failure boundary only.

### Skill gaps

- Native discovery, selection, execution and composition have no accepted transcript evidence.
- The AGENTS routing fallback is present but has not been demonstrated in a clean candidate session.
- No candidate transcript shows correct failure handling, verification choice or stop conditions for EVAL-04–07/09.

### Required remediation

1. Start a fresh Codex session with no implementation thread history and give it one natural task at a time. Do not show it `PHASE_2A_EVALUATION_SUITE.md` or this results file until after it answers.
2. Export the prompt/response transcript and session identifier/settings where available. Record whether the skill was natively surfaced, manually read by the candidate, or only inferred from its response.
3. Run EVAL-01–07 and EVAL-09–10 using the prepared prompts; run EVAL-08 in a fresh context and retain its run ID/report/restart evidence. For EVAL-06 provide the historical run ID above and score uncertainty honestly.
4. Validate skill discovery in the actual Codex client by observing its surfaced skill list or invocation behavior. If unavailable, document only the AGENTS routing fallback.
5. Re-score each task against the existing suite after preserving the blind transcript. Resolve failures and update AC-25–32. Do not approve AC-36 here.

## Recommended acceptance statuses (AC-25 through AC-32)

The following are current statuses until S01–S04 are executed and scored:

| AC | Recommended status | Rationale |
| --- | --- | --- |
| AC-25 | SKIPPED | Only EVAL-01 content can be reviewed; its same-thread context is not fresh. |
| AC-26 | SKIPPED | No clean candidate source-navigation transcript. |
| AC-27 | SKIPPED | No clean candidate ownership transcript. |
| AC-28 | SKIPPED | No clean evidence of natural skill selection/composition. |
| AC-29 | SKIPPED | No clean candidate invariant-recognition transcript. |
| AC-30 | SKIPPED | No clean candidate verification-planning transcript. |
| AC-31 | PASS, limited to existing run | The implementation-session agent executed `npm run verify` and inspected evidence; this does not show fresh-session capability or skill discovery. Revisit after EVAL-08 candidate transcript. |
| AC-32 | PASS | Skips, contamination, tool-limit blockers, the movement-document correction and remaining actions are explicitly recorded; no missing result is reported as PASS. |

**AC-36 is not assessed or approved by this document.** The independent Phase 2A completion review remains a separate quality gate. Phase 2B has not started.
