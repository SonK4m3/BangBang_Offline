# Roadmap Proposal

**Status: proposed, not approved.** This sequence is derived from the source audit. It is not an existing project plan, product commitment, or claim that the listed architecture has been implemented.

## Program status (2026-12-01)

| Phase | Status | Evidence |
| --- | --- | --- |
| Phase 1 — environment and stabilisation | **COMPLETE**; independent review APPROVED for the Python/HTML5 scope | [report](PHASE_1_REPORT.md), [stabilisation](PHASE_1_1_STABILIZATION.md), [review](reviews/PHASE_1_INDEPENDENT_REVIEW.md) |
| Phase 2A — knowledge and skills | **PARTIALLY COMPLETE**; independent review never issued (BLOCKED); evaluation evidence insufficient | [report](PHASE_2A_REPORT.md), [review](reviews/PHASE_2A_REVIEW.md), [evaluation results](evaluations/PHASE_2A_EVALUATION_RESULTS.md) |
| Phase 2B — runtime inspection/playtesting | **ACCEPTED** 2026-11-29 with AC-2B-41 explicit waiver | [report](PHASE_2B_REPORT.md), [review + reconciliation](reviews/PHASE_2B_REVIEW.md) |
| Phase 2C — autonomous development workflow | **NOT COMPLETE**: implementation artifacts and plan/report documentation are missing; no uncommitted/lost work found; review BLOCKED | [review](reviews/PHASE_2C_REVIEW.md), [classification](../docs/plans/PHASE_3B_PLAN.md) §2.2 |
| Phase 3A — architecture and technical audit | **COMPLETE** 2026-11-29 (read-only); hardening backlog revision 2 | [plan](plans/PHASE_3A_PLAN.md), [architecture audit](../docs/audits/ARCHITECTURE_AUDIT.md), [debt audit](../docs/audits/TECHNICAL_DEBT.md), [performance baseline](../docs/audits/PERFORMANCE_BASELINE.md), [backlog](../docs/audits/HARDENING_BACKLOG.md) |
| Phase 3B — hardening implementation | **3B.0 committed/pushed** 2026-11-30 (`850c63ae`, tag `phase-3a-audit-baseline`); **3B.1 committed/pushed** (`12d79ef4`, acceptance 12/12 + review follow-ups `7caa5b4b`/`0c876850`); **3B.2 committed/pushed** (`b4af0b73`); **3B.3 committed/pushed** (`ba5891a7`) | [Phase 3B plan](plans/PHASE_3B_PLAN.md), [3B.0 report](PHASE_3B_0_REPORT.md), [3B.1 report](PHASE_3B_1_REPORT.md), [3B.2 report](PHASE_3B_2_REPORT.md), [3B.3 report](PHASE_3B_3_REPORT.md), [acceptance](PHASE_3B_1_ACCEPTANCE.md) |
| Phase 3C — extensibility and scale | **3C.1 committed/pushed** (`17276e07`); **3C.2 first increments committed/pushed** (`d4b592a3`); **full HB-13 refactor and HB-16 wire extension decision-gated/not started** | [Phase 3C plan](plans/PHASE_3C_PLAN.md), [3C.1 report](PHASE_3C_REPORT.md), [3C.2 report](PHASE_3C_2_REPORT.md), [payload budget](audits/PAYLOAD_BUDGET.md), [load notes](audits/LIFECYCLE_LOAD_NOTES.md), [accepted constraints](../docs/ACCEPTED_CONSTRAINTS.md) |
| Phase 3D — local Docker deployment | **COMPLETE for local use** 2026-11-30 (`a8537737` pushed; local container verified and stopped, SQLite volume retained; image rebuild deferred) | [plan](plans/PHASE_3D_PLAN.md), [report](PHASE_3D_REPORT.md), [runbook](DEPLOYMENT_LOCAL_DOCKER.md) |
| Phase 3E — performance and scalability | **Documentation round 2026-12-01**: audit, [code review](../docs/audits/PERFORMANCE_CODE_REVIEW.md), [plan](plans/PHASE_3E_PLAN.md) and [backlog](../docs/audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md) written and committed in the Phase 3E change set. Code-only follow-up committed but unmeasured; P0 staging and first slices FE-01/02/03 not started. | [audit](../docs/audits/PERFORMANCE_AUDIT.md), [scalability baseline](../docs/audits/SCALABILITY_BASELINE.md), [code review](../docs/audits/PERFORMANCE_CODE_REVIEW.md), [plan](plans/PHASE_3E_PLAN.md) |

**Note on the sections below:** the phase headings in this file are an early
proposal with a different numbering. They are not the current program status and
are retained only as historical direction.

## Phase 1 — Make changes safer

- Add a tracked test harness and safe fixture database; first characterize login/session lifecycle, binary framing/role allowlists, room transitions, arena checkpoint/restore and key economy transactions.
- Add lightweight static checks for Python and browser modules plus a reproducible check for native binary/source manifest agreement.
- Record protocol packet IDs, ownership rules, asset provenance and supported runtime versions in versioned developer docs.

**Exit evidence:** repeatable checks run from a clean checkout without touching `data/bangbang.sqlite3`; protocol and persistence changes have regression coverage.

## Phase 2 — Reduce server coupling without changing behavior

- Extract transport framing from message dispatch in `sixcube_server.py` while preserving packet bytes and ordering.
- Define explicit service boundaries for account, room/match, economy and persistence operations; keep per-connection state ownership visible.
- Separate domain logic from socket loop timing so match rules can be tested deterministically.

**Exit evidence:** packet-level compatibility tests pass and feature modules can be tested without starting the full HTTP/TCP process.

## Phase 3 — Decide deployment and security scope

- Decide whether this remains a one-machine offline package or becomes a trusted-LAN/hosted game. Do not treat a bind-address edit as that decision.
- If network access is in scope, design HTTPS/certificate trust, password hashing migration, session-cookie policy, account recovery, rate limits, operator access and safe asset fetching before exposure.
- Remove or constrain development/test account exceptions based on the chosen product scope.

**Exit evidence:** a written threat/deployment model and end-to-end tests from separate clients on the intended network.

## Phase 4 — Evolve client/runtime only when justified

- Keep current canvas rendering and protocol compatibility unless a product requirement justifies a renderer/engine migration.
- Document resource catalogs, cache/hash behavior, WebGL/Canvas2D fallback and browser compatibility; measure before optimizing.
- Review third-party and original asset rights before redistributing updated bundles.

**Decision gate:** any engine, protocol, database or deployment migration requires an approved compatibility and save-data plan. This is a proposed gate, not an existing approval rule.
