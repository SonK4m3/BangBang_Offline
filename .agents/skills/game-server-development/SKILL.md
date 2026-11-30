---
name: game-server-development
description: Use when changing Python HTTP/TCP handlers, room coordination, authoritative simulation, sessions, SQLite persistence, checkpoints, recovery, or shutdown.
---

# Purpose

Preserve server authority, session isolation, transactional data and lifecycle guarantees while changing Python behavior.

## When to use / when not to use

Use for `server/*.py` changes affecting HTTP, GATE/TCP, gameplay, rooms, persistence or worker lifecycle. For wire encoding/roles also use `game-protocol-development`; for source-level root-cause work use `game-debugging`. Do not assume all modes use `BattleService`: solo/local paths may live in `_client_handler`.

## Required context and preconditions

Read the relevant `CODE_MAP.md`, `STATE_OWNERSHIP.md`, `SYSTEM_INVARIANTS.md`; load match/session/persistence pages as applicable. Inspect exact callers, shared-room versus solo path, `git status`, current database selection, transaction and cleanup boundaries.

## Decision workflow

1. Locate the owning handler/service and identify state lifetime and owner.
2. Trace validation from HTTP/WebSocket/native protocol boundary to domain rule and persistence.
3. Preserve account/profile/room/actor ownership checks and serialize shared-match operations through its service worker.
4. Define transaction, idempotency, checkpoint and disconnect effects before changing writes.
5. Use a disposable DB and focused checks; choose `npm run verify` only when its scenario covers the path.

## Constraints and verification

Never trust client coordinates, rewards, ownership or settlement. Preserve Phase 1 H1 cleanup error propagation, worker close/join and meaningful non-zero exits. Do not use `data/bangbang.sqlite3` for destructive tests. Do not widen listener/network scope as an incidental code change. Run applicable doctor/build/verify commands and inspect logs plus isolated artifacts.

## Failure, stop and deliver

Stop before schema/protocol migration or public-network exposure without a compatibility/security decision. If a check fails, retain the failure and identify whether it is environment, source, or test evidence. Deliver state-owner reasoning, transaction/lifecycle impact, changed files, verification results and remaining coverage gaps. Done means persisted and in-memory behavior agree across the tested lifecycle.
