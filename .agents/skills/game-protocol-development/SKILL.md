---
name: game-protocol-development
description: Use when changing Sixcube frames, message IDs, role allowlists, encoders/decoders, payload validation, or client/server synchronization.
---

# Purpose

Make protocol changes only after establishing the existing wire contract and both endpoints.

## When to use / when not to use

Use for client/server message changes, frame parsing, role routing or synchronization bugs. For a UI change using unchanged packets, use client development. For gameplay rule changes behind unchanged packets, use server/feature development.

## Required context and preconditions

Read `docs/NETWORKING.md`, `docs/knowledge/protocol/MESSAGE_CATALOG.md`, `STATE_SYNCHRONIZATION.md`, and `SYSTEM_INVARIANTS.md`. Identify direction, role, exact encoder, decoder, guard/allowlist and authoritative handler. Verify IDs and field layouts in code; the catalog is partial.

## Decision workflow

1. Follow framing from `sixcube.js` / `protocol.js` through `html5_bridge.NativeGuard` to native dispatch.
2. Find both producer and consumer and document byte order, field sizes, optional/trailing bytes and message ordering.
3. Check authentication/profile/scene/room ownership validation and compatibility with existing clients.
4. Keep simulation decisions server-side; distinguish control-plane room extensions from native game messages.
5. Add or update focused codec/handler checks when available, then run the real scenario using the message.

## Constraints and verification

Never invent IDs/layouts or assume one WebSocket frame equals one Sixcube frame. Preserve AUTH/GATE/CHAT boundaries and do not weaken allowlists to make a test pass. There is no universal protocol test command in the baseline; `npm run build:web` checks static serving only. `npm run verify` covers its bounded two-client scenario, not every protocol branch.

## Failure, stop and deliver

Stop if the counterpart, schema evidence or compatibility requirement cannot be established. Report observed wire contract, both endpoint references, validation changes, exact verification and which message cases remain untested. Done means both directions agree and the authorized end-to-end flow is observed.
