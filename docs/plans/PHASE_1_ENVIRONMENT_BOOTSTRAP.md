# Phase 1 Environment Bootstrap

Baseline on 2026-11-29: `main` at `c1cf0f2b`, with a modified `.gitignore` and untracked Phase 0 `docs/`. Host: Windows NT 10.0.26300, PowerShell 7.6.9, Git 2.52.0.windows.1. See [Phase 0](../CURRENT_STATE.md).

| Milestone | Status | Dependency and acceptance |
| --- | --- | --- |
| 1. Baseline and doctor | PASS for the packaged runtime | Run existing read-only `Choi_Ngay.bat --check` and record runtime, database and accelerator results. Godot executable was not found on PATH. |
| 2. Godot bootstrap | BLOCKED | Requires the intended checkout containing `project.godot`, scene and compatible engine. |
| 3. Multiplayer | BLOCKED for requested target | Existing BangBang server entry and transport identified. Godot client and server integration requires the intended checkout. |
| 4. Web | BLOCKED for requested target | Godot Web exports require the project, compatible templates and presets. Existing BangBang HTML5 is served directly. |
| 5. Automation | Partial | Reuse the existing package launcher and health check. Target-specific editor, export and multiplayer commands require target confirmation. |
| 6. Observability | Partial | Record executed checks and limitations in the report. Per-client and build artifacts depend on runnable target flows. |
| 7. Documentation | Partial | Record the actual environment, recovery steps and acceptance results. Resume target onboarding after the repository is confirmed. |

## Approved continuation

The owner selected this Python/HTML5 repository as the Phase 1 target. The Godot rows above preserve the original baseline. Godot commands, native client and engine export are now N/A. The packaged Web entry, isolated SQLite backup, matching health identity, two browser sessions, room synchronization, disconnect, and owned teardown are the verification milestones for the current stack. See the [verification report](../PHASE_1_REPORT.md) for execution evidence and remaining gaps.

Both the default run and a fresh run with an occupied starting port passed. Phase 1.1 subsequently confirmed in-match movement, match exit, graceful shutdown and editor start/stop. The independent follow-up closed H1 after same-save recovery and negative shutdown verification passed. See [stabilization results](../PHASE_1_1_STABILIZATION.md).
