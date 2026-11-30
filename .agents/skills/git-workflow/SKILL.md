---
name: git-workflow
description: Use when inspecting or preparing BangBang changes, reviewing scope, staging/committing, or handing off implementation evidence.
---

# Purpose

Keep source changes scoped, reversible and reviewable while preserving developer work.

## When to use / when not to use

Use for Git status/diff review, commit preparation or change handoff. This skill does not select a branch strategy; inspect existing conventions and user instructions.

## Required context and preconditions

Read repository `AGENTS.md`, task plan and only the affected domain docs. Capture `git status --short --branch` before editing. Identify existing modified, staged, untracked and ignored files; do not treat them as yours.

## Decision workflow

1. Separate baseline user changes from task-owned changes.
2. Inspect scoped diff including untracked files; check for generated state, secrets, save DBs, keys and binary asset rewrites.
3. Confirm docs/source references and verification evidence support the handoff.
4. Stage only paths requested for a commit; use concise imperative commit subjects if a commit is requested.
5. Recheck status after any staging/commit and report exact resulting state.

## Constraints and verification

Never reset, clean, force checkout, rewrite history or push unless explicitly requested and scoped. Do not assume all current modifications belong to the active task. Do not put credentials or private runtime artifacts in a commit. Review `.gitignore` and `git diff --check` for relevant text changes.

## Failure, stop and deliver

Stop before destructive Git operations when ownership or target is ambiguous. If a requested commit includes unrelated changes, isolate only when safe and explain any remaining blocker. Deliver changed paths, preservation check, verification and commit/branch status; do not claim a commit or push that did not occur. Done means the proposed diff is reviewable and unrelated work remains intact.
