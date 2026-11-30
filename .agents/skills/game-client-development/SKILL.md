---
name: game-client-development
description: Use when changing BangBang browser JavaScript, DOM UI, battle canvas rendering, input, client-observed state, prediction, or audio.
---

# Purpose

Change the HTML5 client while preserving protocol contracts and server-owned state boundaries.

## When to use / when not to use

Use for files under `www/`, especially `www/html5/`. If the change alters packet layout, server acceptance or gameplay rules, also use protocol or server development. Do not treat this as a Godot scene/node workflow.

## Required context and preconditions

Read `docs/ARCHITECTURE.md`, relevant `docs/knowledge/CODE_MAP.md` and `STATE_OWNERSHIP.md`; for battle state/input read `gameplay/MOVEMENT.md` and `protocol/STATE_SYNCHRONIZATION.md`. Identify the existing module and producer/consumer before editing. Check `git status` and preserve packed assets.

## Decision workflow

1. Classify the change as DOM/UI, input, codec, reducer/state, renderer, asset/audio, or presentation prediction.
2. Trace page import → input/network message → decoder/reducer → view/render path that applies.
3. Keep presentation-only state in the client; server replies determine accepted account, room, movement and combat state.
4. Reuse existing feature modules and lifecycle cleanup patterns; handle disconnect, hidden-tab and focus behavior where input is involved.
5. Check WebGL/Canvas2D and asset compatibility if rendering/resources change.

## Constraints and verification

Do not add local combat authority or infer a successful action from a sent packet. Preserve frame/message schema. Use `npm run build:web` for static entry/MIME checks and a browser/runtime scenario for visible or interactive behavior; use `npm run verify` for its supported two-client movement path. A static check does not prove rendered behavior.

## Failure, stop and deliver

If server acceptance or protocol behavior is uncertain, inspect the counterpart or involve the relevant skill before editing. Stop before changing message semantics without an agreed compatibility plan. Report UI/state behavior, files changed, browser evidence/checks and uncovered browser/device cases. Done means the observed client path renders the server's resulting state correctly.
