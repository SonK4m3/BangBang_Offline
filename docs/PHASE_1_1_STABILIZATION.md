# Phase 1.1 Environment Stabilization

**Completion recommendation: COMPLETE for the approved Python/HTML5 scope.** Implementation checks and the independent H1 follow-up passed.

## Stack and scope

The browser runs JavaScript ES modules, DOM UI, WebGL with Canvas2D fallback, and Web Audio. Python 3.13 runs the standard-library HTTP server, WebSocket bridge, and Sixcube TCP server. SQLite stores persistent state. Optional C++ geometry and checkpoint acceleration uses bundled native binaries. The Python arena and shared match worker own authoritative state. The browser sends input, interprets game packets, and predicts selected local movement for presentation. Godot is absent. See [Architecture](ARCHITECTURE.md).

## Changes

- Extended the existing Chromium and npm runner. It signs in two isolated profiles, creates a room, satisfies the existing readiness and camp rules, confirms tanks, compares scene identity and actors, drives keyboard input, and checks verified coordinates from the remote client.
- A private stdin pipe connects the runner to its owned dev server. On request, the HTTP loop stops accepting, the native listener closes, and native handlers run their existing disconnect and checkpoint cleanup. The runner checks the drain marker, process exit, and both listener ports. Forced fallback remains a failed graceful check.
- `dev:editor` now owns its browser profile and waits for the actual game UI. `dev:open` is its compatible alias.

## Execution evidence

Each ID below is under the ignored `.artifacts/runs/` directory. Read `report.json`, `server.log`, client event summaries, and screenshots. Match runs also record `match.json` with scene, map and observed coordinates.

| Scenario | Result | Run ID |
| --- | --- | --- |
| Match with verified remote movement, exit and active socket closure | PASS | `a393184e-e516-477f-b062-992f72ed7863` |
| Shutdown with no connected players | PASS | `0c9930c2-b886-4b00-b96f-76286b97c9c9` |
| Shutdown with two authenticated lobby clients | PASS | `21578e78-21b7-4326-83ce-a9726b035414` |
| Shutdown with two clients in a room | PASS | `34ed155a-d532-4154-b8b1-e6bf55a3a10a` |
| Initial three-run attempt | FAIL | First two passed. Third run `e5c2285b-313d-4f9e-9c53-be7a90a3aacf` exceeded native drain and browser cleanup limits. |
| Independent visible editor startup | PASS | `2dec0b5a-a719-403d-bffc-eec2dfeb7467`, login UI at the expected URL. Its initial browser cleanup exceeded the limit. |
| Independent visible editor lifecycle rerun | PASS | `92aedb1f-67bc-475b-9b76-b38e82f25781`, login UI at the correct URL, second-terminal stop, drain, port release, and owned process exit. |
| Three consecutive full lifecycle runs after extending the bounded drain | PASS | `7a5f02c4-ed8c-4ef9-9d5b-e87a3536dbde`, `75e55ce3-c6d1-4bc2-8909-9c40f7ebc15d`, `afce21a3-b053-43a9-9672-c0dae600341d`. All exited 0 with movement, match exit, socket closure and port release. |
| Separate workspace onboarding | PASS | Copied workspace `onboarding-1c2b9bc6-46be-4742-b832-cccf27b6b2c9` under `.artifacts/`. Doctor and Web serving checks exited 0 without package installation. Nested run IDs `64eeeb2b-1da5-4008-9ec5-ed3844ccade4` and `eaebc92d-450b-4ab4-b4e2-1a984a61ea48`. |

## Acceptance matrix

| Criterion | Status | Evidence |
| --- | --- | --- |
| AC-STB-01 | PASS | Guest appears on host roster. |
| AC-STB-02 | PASS | Existing readiness, camp and tank confirmation flow. |
| AC-STB-03 | PASS | Both reach loaded scene. |
| AC-STB-04 | PASS | Scene ID, map ID and human presence compared. |
| AC-STB-05 | PASS | Guest sees verified host coordinates change after key input. |
| AC-STB-06 | PASS | Guest returns to lobby through battle exit. |
| AC-STB-07 | PASS | No-player Web serving check drains server. |
| AC-STB-08 | PASS | Lobby, room and match socket shutdown checks. |
| AC-STB-09 | PASS | Successful runs observed socket closure and owned process exit. Earlier timeout is recorded above. |
| AC-STB-10 | PASS | Successive isolated launches and loopback port probes. |
| AC-STB-11 | PASS | Independent visible browser launch observed. |
| AC-STB-12 | PASS | Three consecutive full runs exited 0 after fixing the drain bound. |
| AC-STB-13 | PASS | Doctor and Web serving reproduced from a separate workspace. Full multiplayer repetition was performed in the primary workspace with isolated run data. |
| AC-STB-14 | PASS | Architecture updated with actual runtime, rendering and ownership. |
| AC-STB-15 | PASS | Reviewed scope and exercised existing gameplay path. Broader regression coverage was not part of this smoke. |
| AC-STB-16 | PASS | Execution results, screenshots, logs and compact match evidence stored. |
| AC-STB-17 | PASS | Independent H1 follow-up accepted the remediation. See [review](reviews/PHASE_1_INDEPENDENT_REVIEW.md#remediation-review). |

The final process inventory found no Python or Edge processes whose command line referenced this project's run artifacts. Earlier browser and drain failures remain in their run reports. In the last match the guest recorded host actor 1 moving from `[516, 372]` to `[540, 372]` in scene `572452`, map `19`.

## Phase 2

After stabilization and independent review, consider broader regression scenarios and agent tooling for testing and diagnosis. This phase keeps the existing client, protocol and simulation.

## H1 remediation

The dev shutdown path collects native handler cleanup errors, joins native handlers, and closes and joins the shared battle worker before emitting the drain marker. A failed disconnect, checkpoint, or worker close causes a nonzero launcher exit. The runner checks the marker, exit status and released ports for each owned server instance.

The revised `verify` shuts down an active shared match and restarts on the same isolated database. Current game rules mark the unfinished match `interrupted` and retain the canonical arena snapshot. The previously authenticated host must reach the lobby with the same identity. Run artifacts include separate server logs and `restart.json` with the match identity, phase and arena hash before and after recovery.

| Check | Status | Run |
| --- | --- | --- |
| No players | PASS | `9c7a279a-31d3-4f9e-a907-17590482aefe` |
| Two clients in lobby | PASS | `73c64b61-fcbe-469b-83d8-80439bc0c313` |
| Two clients in room | PASS | `58287a9a-a363-4c01-a5ff-e19eb0996737` |
| Match shutdown plus restart, run 1 | PASS | `ef7b2790-ad4d-43de-8c40-9139ddac817d` |
| Match shutdown plus restart, run 2 | PASS | `ef6d0f80-b8ff-432e-a152-f8d671052d53` |
| Match shutdown plus restart, run 3 | PASS | `7dc845fb-f4c9-4f81-801c-b21ec83aa548` |
| Final verify with explicit persisted host disconnect assertion | PASS | `e75a25a7-921b-41b3-9a9d-98c4184a7af8` |

Negative fixtures in the copied onboarding workspace exercised the shared runner drain path with `npm run build:web`. An injected checkpoint error in the collected cleanup results returned exit 1 in run `860544d6-c053-4b2e-8fcf-3306dbf05d9a`. A mock thread that remained alive after join returned exit 1 in run `6a3c3a7b-4b19-4435-9387-d335231d5279`. Both emitted graceful FAIL and the copied files were restored. These are controlled failure checks of the verdict path, not a reproduction of the prior live drain timeout.

Two additional `npm run verify` runs in the copy reached an active match and rejected shutdown. A raised error in the final shared disconnect returned exit 1 in `23b68073-9181-4b00-b078-2af2212efaef`. A worker that reported itself alive after join returned exit 1 in `97de0266-0315-4a37-a338-01c71131d0e7`. Both server logs contained the expected failure and omitted the drain marker. The three positive run databases were also queried read-only and each retained the final host `entered=false` state.
