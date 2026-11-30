# Phase 3D plan — local Docker deployment

**Status:** COMPLETE for local Docker deployment (2026-11-30). Cloud hosting was
dropped from scope at the owner's request; no Railway project, service or
purchase exists. Local Windows development is unchanged.
**Date:** 2026-11-30. **Baseline:** `main` @ `0c876850` (Phase 3B.1 accepted
12/12; Phase 3B.2 committed `b4af0b73`).
**Prerequisites verified first:** `docs/PHASE_3B_1_ACCEPTANCE.md` (12/12,
review APPROVED WITH NOTES) and `docs/PHASE_3B_2_REPORT.md`.

## 1. Objective and target architecture

Run the existing game locally from one Docker container, without touching the
Windows portable launcher and without exposing anything beyond loopback:

| Item | Choice |
| --- | --- |
| Hosting | Local Docker Desktop (Linux engine), single container, 1 replica |
| Build | `Dockerfile` (root), `python:3.13-slim-bookworm` |
| Client | Existing HTML5 client served by the same Python HTTP server |
| Networking | One published port, bound to `127.0.0.1` only (default 18083); WebSocket same port |
| Sixcube TCP | `127.0.0.1:49119` inside the container, not published |
| Database | SQLite on the named volume `bangbang-local-data` at `/data` |
| Accounts | Preview accounts provisioned from the start command; no self-registration |
| Local dev | Unchanged: Windows portable launcher, `npm run doctor/build:web/verify` |

## 2. Deployment readiness audit

### 2.1 Runtime and dependencies

- Server is pure Python standard library; no third-party runtime packages are
  needed (verified by reading `server/*.py` imports and building the image).
- The only Windows-specific runtime import is `msvcrt` in
  `server/portable_launcher.py`, which is not used in the container; the
  container runs `server/app.py` directly.
- The repository ships both `bb_geometry.dll` and `libbb_geometry.so` with a
  build manifest; the Linux image loads `libbb_geometry.so` and reports
  `active=cpp`, `platform=linux-x86_64`, startup self-test passed. If the native
  build were absent, `server/cpp_backend.py` falls back to Python in `auto` mode.
- Bundled portable Windows Python under `runtime/` is excluded from the image.

### 2.2 Startup, binding, signals

- HTTP defaults to loopback; the entrypoint passes
  `--html5-local --bind 0.0.0.0 --allow-non-loopback` (the explicit opt-in added
  in Phase 3B.1) and an internal `--port` (8080), published only to
  `127.0.0.1:18083`.
- `--html5-local` keeps the Sixcube TCP server on `127.0.0.1` and skips the Flash
  policy/HTTPS side servers.
- `BB_GRACEFUL_STOP=1` converts SIGTERM into the existing bounded drain path;
  verified with `docker stop` (exit code 0, HTTP stopped, no owned process left).
- `/health` is used by the image `HEALTHCHECK`.

### 2.3 Persistence

- `BB_DATABASE` is set to `/data/bangbang.sqlite3` on the named volume.
- First start copies the bundled sample database to the volume, deletes all
  seeded sessions, randomizes every seeded account password, then creates the
  configured preview accounts. Later starts reuse the volume; a container
  restart was verified to keep accounts/world state and to revoke live sessions
  (players log in again).
- `storage_import.initialize()` cannot rebuild a fresh DB from tracked seed
  files in this repository state, so the bundled database is the supported seed;
  recorded as a known limitation, not changed in 3D.

### 2.4 Local browser networking and auth

- Browser runs on `http://127.0.0.1:18083`, so the Phase 3B.1 loopback `Origin`
  guard already accepts login; preview mode is still enabled to disable
  self-registration and the `1` test account.
- `server/preview_config.py` is inert unless `BB_PREVIEW_*` variables are set:
  - exact configured `BB_ALLOWED_ORIGINS` accepted by `/api/login` and the
    WebSocket handshake;
  - preview mode never provisions accounts and never enables the local test
    account;
  - `BB_TRUST_PROXY` (off locally) gates `X-Forwarded-*` trust; loopback
    authorization never uses proxy headers;
  - optional per-client-IP login attempt limit
    (`BB_LOGIN_RATE_MAX`/`BB_LOGIN_RATE_WINDOW`);
  - session cookies get `Secure` when the effective request scheme is HTTPS.
- WebSocket transport verified with a real handshake (`101 Switching Protocols`,
  allowed origin + session cookie; foreign origin rejected 403).

### 2.5 Security posture preserved

- No `--enable-admin-buff`, no inspector/protocol-trace files, no admin key.
- Missing assets confined under `www/`; external mirror fetch disabled with
  `BB_LOCAL_ASSETS_ONLY=1`.
- Sixcube TCP loopback-only; only one loopback-bound HTTP port is published.
- Phase 3B.1 controls (KDF, legacy upgrade, throttle, asset/TLS/body bounds,
  Origin guard, loopback defaults) remain in force.

### 2.6 Blockers and risks found

| # | Risk | Severity | Handling |
| --- | --- | --- | --- |
| R1 | Browser asset payload is ~3.1 GB; image ~2.6 GB; rebuild/export takes minutes | P2 | Accepted for local play; trimming unused packs is a separate task |
| R2 | Restarting the container revokes sessions (entrypoint always deletes them) | P2 | Intentional security behavior; documented |
| R3 | Real two-window multiplayer playtest is manual | P2 | Transport + auth verified; owner plays with `player1`/`player2` in two profiles |
| R4 | `storage_import.initialize()` cannot build a fresh DB from tracked seeds | P3 | Volume seeds from the bundled DB; documented |
| R5 | Container memory/CPU measured only under local idle/verification load | P3 | Idle ~58 MiB; no sustained-load benchmark in this phase |

### 2.7 Decision record

- Railway cloud preview was proposed and prepared halfway, then **dropped at the
  owner's request on 2026-11-30** before any account, project or deployment was
  created. The Dockerfile/entrypoint remain generic and could be reused later;
  Railway-specific manifests were removed.

## 3. Scope and status

| ID | Task | Deliverable | Status |
| --- | --- | --- | --- |
| DEP-01 | Linux compatibility | image runs server, C++ backend active on Linux | DONE + verified |
| DEP-02 | Dockerization | `Dockerfile`, `.dockerignore` | DONE + built/verified |
| DEP-03 | Runtime configuration | entrypoint, `PORT`, bind, preview env, local helper script | DONE + unit/integration verified |
| DEP-04 | Persistent storage | volume seed, session revocation, preview accounts, restart test | DONE + verified |
| DEP-05 | Deployment security | preview mode, Origin allowlist, rate limit, Secure cookie path, admin/debug disabled | DONE + verified locally |
| DEP-06 | Local deployment | image built and running at `http://127.0.0.1:18083`, runbook/verification | DONE; manual two-window playtest pending owner |

Deliverables also include `docs/DEPLOYMENT_LOCAL_DOCKER.md` and
`docs/PHASE_3D_REPORT.md`.

## 4. Verification plan and results

All checks below were run locally on 2026-11-30; exact output is in
`docs/PHASE_3D_REPORT.md`.

1. `docker build` succeeds on the local Linux engine.
2. `/health`, `/html5/` and `/html5/net.js` return 200 with correct MIME types.
3. Missing assets and path traversal return 404.
4. Preview login succeeds; wrong password, unknown account, dev test account `1`
   and foreign `Origin` are rejected; unknown accounts are not provisioned.
5. Login rate limiter enforced (unit test; container configured with a limit).
6. WebSocket upgrade succeeds with cookie + allowed origin, rejected otherwise.
7. Only the HTTP port is published; native TCP 49119 is unreachable from host.
8. SQLite survives `docker restart`; seeded sessions revoked at start.
9. `docker stop` drains and exits 0; port released.
10. Idle resource sample and image size recorded.
11. Existing unit suite PASS (Python 84 + Node 13) with the new preview tests.

## 5. Out of scope

- Cloud hosting, LAN/remote play, multiple replicas, public TCP exposure.
- Gameplay, protocol-semantics or save-format changes.
- Asset-licensing resolution (unchanged owner decision).
- Full browser-based two-window playtest automation (manual step).

## 6. Rollback and reset

- Stop/start: `deploy/local-docker.ps1 -Action stop|start`; data stays on the
  `bangbang-local-data` volume.
- Rollback to previous image: `docker rm -f bangbang-local`, then start with the
  previous `bangbang-preview:<tag>` image and the same volume.
- Full reset: remove container and volume (`docker volume rm
  bangbang-local-data`); the next start re-seeds accounts and world state.
- Backup: copy `/data/bangbang.sqlite3` from the volume while the container is
  stopped (`docker cp`) or use SQLite's backup API inside a one-off container.
