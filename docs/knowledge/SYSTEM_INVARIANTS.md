# System Invariants

“Enforced” means source contains a specific check or ownership mechanism. “Harness-verified” means the Phase 1 scenario exercised a behavior. “Policy” is a contributor constraint and is not automatically enforced. References are current source entry points; read the exact call path before changing it.

| ID | Invariant | Status and evidence | Change impact / verification |
| --- | --- | --- | --- |
| INV-01 | Server owns accepted match/combat state and settlement. | Enforced by server handlers and `BattleArena`; browser codecs/reducers parse and present packets. | Gameplay changes: trace both server rule and client display; live scenario where applicable. |
| INV-02 | Client prediction is presentation and must reconcile to server results. | Enforced by separation in `combat_state.js:beginPredictedStep` and authoritative packet reduction; server clips movement in `battle_runtime.py`. | Movement changes: inspect C501, server validation, collision and remote packet path; `npm run verify` for covered movement. |
| INV-03 | A managed client session's identity/role is checked at the WebSocket boundary and native handlers check game ownership/state. | Enforced by `SessionLease`, `NativeGuard`, `MultiplayerGate.handle`, and handler checks. | Auth/protocol changes require role, ownership, malformed payload and session-expiry review. |
| INV-04 | One shared room's state cannot be advanced concurrently by separate GATE handlers. | Enforced by one `BattleService` worker and queued operations/input frames; each `Match` has its own state. | Multiplayer changes: preserve serialization, match/profile correlation and mailbox behavior. |
| INV-05 | Packet IDs, field order, framing and direction are compatibility contracts. | Enforced only at codecs/guards/handlers, not by a universal schema registry. | Protocol changes must trace both client and server encoders/decoders and role allowlists; run a relevant live scenario. |
| INV-06 | Disconnect and restart must preserve the established persistence lifecycle; shared worker owns shared-match checkpointing. | Enforced by separate shared and solo checkpoint paths; Phase 1 runner asserts restart on same isolated DB. | Changes to disconnect/checkpoints require `npm run verify` and isolated DB evidence. |
| INV-07 | Successful development shutdown requires actual owned-process and worker cleanup, with cleanup errors surfaced. | H1 remediation in `server/app.py`, `server/sixcube_server.py`, `server/multiplayer_battle.py`; tested with successful and injected negative checks in Phase 1 report/review. | Do not suppress cleanup exceptions or weaken drain/exit assertions. Run verify and inspect exit/artifact evidence. |
| INV-08 | Checkpoints are versioned data, not executable serialized objects. | Enforced by codecs/allowlists in `server/battle_persistence.py:encode`, `decode`, `restore_arena`. | Persistence format changes require compatibility/recovery validation on disposable DB copies. |
| INV-09 | Development automation must not mutate the bundled player save. | Enforced by runner isolation/backup workflow as documented in `docs/DEVELOPMENT.md`; harness-verified by Phase 1 runs. | Use runner-created `.artifacts/runs/` state and never target `data/bangbang.sqlite3` for experiments. |
| INV-10 | Verification failure must remain visible as a non-zero exit and cannot be promoted to PASS by cleanup fallback. | Harness-verified by Phase 1 negative tests and runner checks in `dev/bootstrap.mjs`. | Keep failure propagation, negative tests, and exit-code aggregation intact. |
| INV-11 | Optional native acceleration cannot silently replace authoritative game rules. | Enforced structurally: Python imports/selects checked acceleration in `cpp_backend.py`; game rules remain server Python. | Native changes: run doctor and verify manifest/hash/ABI/fallback behavior. |
| INV-12 | Preserve packed resource bytes and manifests unless an asset change is intentional. | Repository policy; hash manifests exist for selected data. | Asset edits require explicit scope, exact diff review and affected browser check. |

## Proposed policies, not current enforcement

- Add focused automated tests for protocol and domain behavior as those areas change; the baseline has no repository-wide test suite.
- Require two-sided protocol evidence for every future message/schema change.
- Keep the game local-only until a separate deployment/security decision is made.

Do not describe these policies as code-enforced acceptance checks.
