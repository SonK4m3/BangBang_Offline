# Current State

**Historical audit date:** 2026-11-29 · **Audited revision:** `c1cf0f2` (`main`)
**Current snapshot:** 2026-12-01 · committed HEAD `c9600f43` (Phase 1–3D plus
asset-caching/gzip increment; baseline tag `phase-3a-audit-baseline` on
`850c63ae`). The Phase 3E performance instrumentation/docs and its code-only
follow-up are part of the Phase 3E change set (see the Phase 3E row below).

## Program status and worktree (2026-12-01)

| Phase | Status |
| --- | --- |
| Phase 1 — environment/stabilisation | COMPLETE; independent review APPROVED for the Python/HTML5 scope |
| Phase 2A — knowledge/skills | PARTIALLY COMPLETE; independent review never issued (BLOCKED); evaluation evidence insufficient |
| Phase 2B — runtime inspection/playtesting | ACCEPTED 2026-11-29 with AC-2B-41 explicit waiver |
| Phase 2C — autonomous workflow | NOT COMPLETE: implementation artifacts and plan/report documentation missing; no uncommitted/lost 2C work found; review BLOCKED |
| Phase 3A — architecture/technical audit | COMPLETE 2026-11-29 (read-only); see `docs/audits/` |
| Phase 3B — hardening | 3B.0 committed 2026-11-30 (`850c63ae`, tag `phase-3a-audit-baseline`); 3B.1 committed/pushed (`12d79ef4`, acceptance 12/12 + review follow-up `7caa5b4b`/`0c876850`); 3B.2 committed/pushed (`b4af0b73`); 3B.3 committed/pushed (`ba5891a7`) |
| Phase 3C — extensibility and scale | 3C.1 committed/pushed (`17276e07`); 3C.2 first increments committed/pushed (`d4b592a3`); full HB-13 refactor and HB-16 wire extension decision-gated/not started |
| Phase 3D — local Docker deployment | COMPLETE for local use 2026-11-30: commit `a8537737` pushed, container verified and stopped, SQLite volume retained. Docker image rebuild is deferred (host `C:` was full) and the previous image must not be used for Docker play. |
| Phase 3E — performance and scalability | Audit + [code review](audits/PERFORMANCE_CODE_REVIEW.md) + [plan](plans/PHASE_3E_PLAN.md) + [backlog](audits/PERFORMANCE_OPTIMIZATION_BACKLOG.md) written 2026-12-01 and committed in the Phase 3E change set. Code-only follow-up (`server/battle_persistence.py`, `server/multiplayer_battle.py`, `dev/bootstrap.mjs`, `dev/scenarios/cli.mjs`) is committed with it but has **no post-change measurement**; P0 staging and the three first slices (FE-01 render pose reuse, FE-02 Sixcube cursor, FE-03 snapshot/HUD/input feedback) are not started. |

The committed HEAD is `c9600f43` (Phase 1–3D + asset caching/gzip). The Phase 3E
material is documentation/worktree only. Verification evidence is under
`.artifacts/runs/` (ignored/private) and in the phase reports; the master prompt
`AGENTS.md` is the entry point.

## Project identity

BangBang Offline is a Windows package for a browser-based BangBang tank game. It combines a Python server, a JavaScript/HTML5 client, the game's packed resources, a SQLite save database, and a portable CPython 3.13.15 runtime. The supported packaged workflow is local play on one machine.

This is **not a Godot project**. The repository has no `project.godot`, Godot plugin declarations, scene files, or export presets. Godot version, autoloads, node scene tree, and engine networking therefore do not apply. The web client is not a Godot export.

## Runtime at a glance

`Choi_Ngay.bat` starts `server/portable_launcher.py`. The launcher checks the bundled runtime and database, chooses local ports, sets the database path and acceleration mode, then calls `server/app.py`. The app initializes persistent/domain modules, serves `www/` over HTTP, and starts the native Sixcube TCP listener. The browser uses HTTP for login and assets, then opens AUTH, GATE, and CHAT WebSocket roles that relay the binary protocol to the loopback TCP service.

Persistent account/world state is in `data/bangbang.sqlite3`. Python owns authentication, protocol handling, rooms, combat rules, and persistence. Browser JavaScript presents server packets and sends player input. C++ binaries are optional, hash/ABI-checked accelerators for selected geometry and checkpoint operations; they do not own combat rules.

## Repository map

| Path | Purpose |
| --- | --- |
| `server/` | HTTP/TCP servers, WebSocket bridge, auth, protocol handlers, gameplay, bots, admin, SQLite storage |
| `server/native/` | C++ sources, platform binaries, and build manifest for optional acceleration |
| `www/html5/` | HTML client, modular JavaScript, CSS, canvas renderer, catalogs and client assets |
| `www/rez/`, root `www/` | Packed/original game resources, SWF files, configuration and fallback pages |
| `www/admin/buff/` | Local account/item administration UI |
| `data/` | Bundled database, XML-derived game tables, operator/runtime data |
| `runtime/python/` | Portable Python interpreter, standard library and license |
| `README.md` | End-user setup, play, backup, troubleshooting and network limits |

## Quality and audit limits

**Committed baseline (`c1cf0f2`):** no tracked test suite, root dependency
manifest, build system or CI workflow was found; the only committed `package.json`
belonged to vendored Ruffle. **Current worktree (2026-11-30):** adds the root
`package.json` and `dev/` harness (uncommitted Phase 1/2B work), documentation and
skills, and the Phase 3B.0 minimum characterization tests under `tests/` run by
`npm run test:unit`; no CI workflow exists yet. The historical audit inspected
source and the GitNexus graph and did not run game flows or claim test coverage.
GitNexus indexed 21,352 nodes, 77,198 edges, 418 clusters and 989 flows; its FTS
extension did not load and its analyzer reported omitted/truncated flow
candidates, so graph paths are navigation evidence, not proof of completeness.

## As-is versus proposed direction

The runtime and boundaries above describe **as-is** behavior. Any future design ideas are explicitly labeled as proposals in [ARCHITECTURE.md](ARCHITECTURE.md) and [ROADMAP.md](ROADMAP.md); they are not approved product decisions or implemented code.
