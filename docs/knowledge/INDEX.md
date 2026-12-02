# Codebase Knowledge Index

This index is the entry point for source-backed engineering context. Load only the rows relevant to the task; `AGENTS.md` routes work here and to the matching skill.

| Need to understand | Read first | Then inspect |
| --- | --- | --- |
| System boundaries and runtime entry | [Architecture](../ARCHITECTURE.md) | [Code map](CODE_MAP.md), `server/portable_launcher.py`, `server/app.py` |
| Which source owns a feature | [Code map](CODE_MAP.md) | Referenced source symbols and focused callers |
| Who owns a piece of state | [State ownership](STATE_OWNERSHIP.md) | [System invariants](SYSTEM_INVARIANTS.md) |
| Match phases and entry/exit | [Match lifecycle](gameplay/MATCH_LIFECYCLE.md) | `server/multiplayer_gate.py`, `server/multiplayer_battle.py`, `server/sixcube_server.py` |
| Movement/prediction | [Movement](gameplay/MOVEMENT.md) | `www/html5/battle_input.js`, `www/html5/combat_state.js`, `server/battle_runtime.py` |
| Packet layout or synchronization | [Protocol overview](../NETWORKING.md), [message catalog](protocol/MESSAGE_CATALOG.md), [state synchronization](protocol/STATE_SYNCHRONIZATION.md), [contract inventory](protocol/CONTRACT_INVENTORY.md) | Client codecs, `server/html5_bridge.py`, authoritative handlers, `dev/protocol_inventory.py` |
| Login/session or disconnect | [Session lifecycle](server/SESSION_LIFECYCLE.md) | `server/auth_store.py`, `server/html5_bridge.py`, `server/sixcube_server.py` |
| SQLite, checkpoint, recovery | [Persistence](server/PERSISTENCE.md) | `server/storage.py`, `server/battle_persistence.py`, `server/multiplayer_battle.py` |
| Known gaps and unverified behavior | [Known limitations](KNOWN_LIMITATIONS.md) | [Accepted local-only constraints](../ACCEPTED_CONSTRAINTS.md), [client composition plan](../plans/CLIENT_COMPOSITION_REFACTOR.md), [protocol timing decision](../plans/PROTOCOL_TIMING_DECISION.md); confirm against current source and runtime before relying on it |
| Local development and verification | [Development](../DEVELOPMENT.md) | `package.json`, `dev/bootstrap.mjs` |
| Runtime inspection and AI playtesting | [Development](../DEVELOPMENT.md) | `.artifacts/runs/<run-id>/`, `dev/bootstrap.mjs`, server inspector hooks |
| Architecture audit, debt and hardening backlog | [Architecture audit](../audits/ARCHITECTURE_AUDIT.md) | [Debt audit](../audits/TECHNICAL_DEBT.md), [performance baseline](../audits/PERFORMANCE_BASELINE.md), [persistence measurements](../audits/PERSISTENCE_MEASUREMENTS.md), [payload budget](../audits/PAYLOAD_BUDGET.md), [lifecycle load notes](../audits/LIFECYCLE_LOAD_NOTES.md), [hardening backlog](../audits/HARDENING_BACKLOG.md), [Phase 3B plan](../plans/PHASE_3B_PLAN.md), [Phase 3C plan](../plans/PHASE_3C_PLAN.md) |
| Ten-player burst and scalability | [Phase 3E.1 audit](../audits/PERFORMANCE_AUDIT.md), [scalability baseline](../audits/SCALABILITY_BASELINE.md), [code review](../audits/PERFORMANCE_CODE_REVIEW.md), [layer map](../audits/PERFORMANCE_LAYER_MAP.html) | [Benchmark plan](../plans/PHASE_3E_PLAN.md), [FE-01/02/03 plan](../plans/FE_SLICES_PLAN.md), [layer solution map](../plans/LAYER_SOLUTION_MAP.md), [solution research](../plans/LAYER_SOLUTION_RESEARCH.md), [combo decision](../plans/OPTIMIZATION_COMBO.md), [optimization backlog](../audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md) |

## Evidence conventions

- “As-is” means observed in current source or a cited execution artifact. A source comment is evidence of intent, not by itself proof that a runtime path executes.
- “Policy” means recommended contributor behavior; it is not claimed to be enforced by code.
- Message IDs below are partial and scenario-focused, not an exhaustive Sixcube protocol specification.
- If source and docs conflict, report the discrepancy and follow the current implementation only for describing behavior. Do not silently reinterpret product requirements.
- Re-check symbol names and line numbers after code changes; links intentionally use repository-relative paths and symbols rather than fragile line ranges.
