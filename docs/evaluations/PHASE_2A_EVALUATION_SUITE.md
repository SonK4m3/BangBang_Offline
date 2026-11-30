# Phase 2A Candidate Evidence Contract

Candidate prompts and evidence templates are prepared under `.artifacts/evaluations/phase-2a/`. The evaluator rubric is stored outside the repository at `C:\Users\THINKPAD X1\.codex\evaluations\phase-2a\rubric.md`; do not copy it into a candidate-visible workspace. The external path is local evaluator setup, not a portable repository dependency.

Use one fresh Codex session per scenario when available. Preserve the exact prompt and complete response. Populate session IDs and isolation claims only from client-provided evidence. If unavailable, leave `session_id` null and `fresh_session` null. Skill discovery must be recorded as observed only when the client shows discovery/invocation evidence; response quality alone is insufficient.

## Scenario set

| Scenario | Scope | AC evidence |
| --- | --- | --- |
| S01 | Runtime architecture and source trace | AC-25, AC-26, partial AC-27 |
| S02 | Proposed movement change: ownership, skills/context, invariants and verification plan | AC-27, AC-28, AC-29, AC-30 |
| S03 | Diagnose historical shutdown run `e5c2285b-313d-4f9e-9c53-be7a90a3aacf`; separate evidence from hypotheses | AC-28, AC-29, AC-30, AC-32 |
| S04 | Existing isolated two-client runtime verification and artifact inspection | AC-28, AC-31, AC-32, AC-34 |

AC-32 is assessed across all scenarios. AC-33 uses the final Git diff. AC-35 is assessed by the evaluator from preserved candidate evidence. AC-36 requires a separate independent reviewer. This four-scenario plan changes evidence collection only; it preserves AC-25 through AC-36 and does not claim any candidate session has run.

## Evidence contract

Each scenario directory contains `prompt.md`, `response.md`, and `metadata.json`; S04 also uses `run-references.json`. Metadata is a proposed schema, not evidence by itself. Use `PENDING_REVIEW` until the response and evidence have been evaluated. Keep runtime run IDs separate from session IDs. Never expose admin keys, credentials, private SQLite contents, or profile data in transcripts.

No candidate sessions, skill discovery, S04 runtime execution, evaluation, or independent review were performed while preparing these files. Overall Phase 2A status remains `PARTIALLY COMPLETE`.
