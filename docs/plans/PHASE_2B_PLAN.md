# Phase 2B implementation plan

Developer acceptance of Phase 2A authorizes this phase. The stored Phase 2A report is PARTIALLY COMPLETE and its independent review is BLOCKED. Preserve this distinction.

| Sequence | Dependencies and design | Verification gate |
| --- | --- | --- |
| INS-01–04 | Extend bootstrap's isolated SQLite copy, two Edge profiles and CDP runner. Project allowlisted browser state and request bounded snapshots from the shared worker through local launcher IPC. Correlate room, scene and actor before comparing coordinates. | Live before/after captures around keyboard movement, disabled default, existing verify. AC 01–14, 22–27 |
| NET-01–02, CTL-01 | After observation gate, instrument verified movement boundaries, cap event volume and omit raw frames. Extract existing UI input primitives. | Real input, directions and identities across source boundaries, cleanup and privacy. AC 15–27 |
| SCN, EVD, CLI, AI | After protocol gate, expose existing journeys through a small npm facade, preserve Phase 1 report/checks. | Positive and deliberately failing runs, restart/H1, report retrieval, measurements, fresh agent and independent review. AC 28–45 |

Risks include asynchronous captures, ambiguous packet causality, credentials in browser profile or raw logs, cross-thread arena reads, and false success after forced shutdown. Keep owned run data local, use field projections, preserve H1 checks and surface missing observations. Do not implement optional scenarios until P0 evidence is complete.

## Acceptance ledger from the master prompt

- AC-2B-01 Existing runtime and runner are audited.
- AC-2B-02 Instrumentation is disabled by default.
- AC-2B-03 Debug capabilities are restricted to isolated local development.
- AC-2B-04 Gameplay and protocol semantics remain unchanged.
- AC-2B-05 Snapshot and event schemas are documented and versioned.
- AC-2B-06 Client runtime snapshots are available.
- AC-2B-07 Server authoritative snapshots are available.
- AC-2B-08 Room, match, map and actor identities can be correlated.
- AC-2B-09 Client and server actor positions are observable.
- AC-2B-10 Predicted, observed and authoritative states are distinguished.
- AC-2B-11 Unsupported or missing state is explicitly reported.
- AC-2B-12 Snapshots include source and capture-time metadata.
- AC-2B-13 State comparison handles identity and timing differences.
- AC-2B-14 Inspector output is verified against implementation.
- AC-2B-15 Relevant inbound and outbound events are captured.
- AC-2B-16 Direction, source and transport are identified.
- AC-2B-17 Known message types use verified schemas.
- AC-2B-18 Unknown messages are explicitly identified.
- AC-2B-19 Movement flow can be traced using available evidence.
- AC-2B-20 Sensitive authentication data is excluded.
- AC-2B-21 Capture resource usage is bounded.
- AC-2B-22 Existing browser automation is reused.
- AC-2B-23 Two independent clients can be orchestrated.
- AC-2B-24 Actual gameplay input can be executed.
- AC-2B-25 Readiness waits use observable conditions.
- AC-2B-26 Timeouts and failures are reported explicitly.
- AC-2B-27 Authoritative gameplay rules are not bypassed.
- AC-2B-28 Existing smoke behavior is reusable.
- AC-2B-29 Scenarios can be listed and executed independently.
- AC-2B-30 Scenario lifecycle supports setup, action, assertion and cleanup.
- AC-2B-31 Movement replication uses real input and state evidence.
- AC-2B-32 Persistence and restart verification remain functional.
- AC-2B-33 Negative validation proves failed assertions return non-zero.
- AC-2B-34 Cleanup executes on success and failure.
- AC-2B-35 Existing Phase 1 protections remain intact.
- AC-2B-36 Runs produce structured and correlated artifacts.
- AC-2B-37 CLI commands provide machine-readable results.
- AC-2B-38 Reports distinguish PASS, FAIL, BLOCKED and SKIPPED.
- AC-2B-39 Evidence is retrievable using run IDs.
- AC-2B-40 Existing skills reference verified capabilities.
- AC-2B-41 A fresh Agent can execute a scenario without detailed user guidance.
- AC-2B-42 Instrumentation does not cause unacceptable runtime regression.
- AC-2B-43 Phase 1 verification passes without weakened checks.
- AC-2B-44 Phase 2B report contains the acceptance matrix and actual evidence.
- AC-2B-45 Independent review approves Phase 2B.
