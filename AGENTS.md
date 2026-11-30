# Repository Guidelines

## Project Context

BangBang is a Windows HTML5 package: JavaScript client, Python 3.13.15 server, Sixcube, SQLite and optional C++ acceleration. It is not Godot. Play is local loopback.

## Source of Truth and Rules

Source describes current behavior; approved requirements describe intent. Report conflicts, cite paths/symbols, and label assumptions. Preserve developer changes, asset bytes, protocol compatibility, save isolation and Phase 1 shutdown checks. Client prediction is not authority. Never destructively test on the bundled save or expose credentials.

## Context Routing

Start with the [knowledge index](docs/knowledge/INDEX.md); load only what the task needs.

| Task | Read | Skill | Check |
| --- | --- | --- | --- |
| Cross-domain feature | Code map, owners, invariants | `game-feature-development` | Affected gates |
| Browser UI/input/render | Architecture, code map; movement if relevant | `game-client-development` | `build:web`; browser flow |
| Server/gameplay/data | Owners, invariants; relevant lifecycle docs | `game-server-development` | Focused check; `verify` if covered |
| Wire/protocol/sync | Networking, catalog, synchronization | `game-protocol-development` | Both endpoints; live scenario |
| Defect/investigation | Code map, limitations, artifacts | `game-debugging` | Reproduce; regression-check |
| Multiplayer playtest | Development guide, match lifecycle | `game-playtesting` | Existing smoke/verify |
| Git scope/handoff | Status, affected docs, diff | `git-workflow` | Tracked and untracked scope |

## Skill Routing

Skills live in `.agents/skills/<name>/SKILL.md`. Select by description, then read the workflow. Skills do not invent commands or authorize external writes. Confirm discovery in the target client when evaluating it.

## Development Commands

- `npm run doctor` — check prerequisites.
- `npm run dev:editor` — start isolated server and open client.
- `npm run dev:web:multiplayer` — run two-client smoke.
- `npm run dev:stop` — stop owned development runs.
- `npm run build:web` — check HTML/JS serving and MIME types.
- `npm run verify` — verify multiplayer, persistence/restart, shutdown and cleanup on isolated state.

See [development](docs/DEVELOPMENT.md); do not assume pytest or extra packages.

## Verification and Stop Conditions

Match checks to changed paths and limit claims to their coverage. Preserve failure exit codes and Phase 1 H1 assertions. If safe state or prerequisites are missing, report BLOCKED; fixtures do not prove live behavior.

## Knowledge Maintenance

Update the canonical doc, index and affected skill. Recheck references, separate facts from proposals, label unknowns, and avoid duplicates. Do not mark fresh-session evaluations or reviews PASS from this session alone.
