# Phase 3D report — local Docker deployment

**Status: COMPLETE for local Docker deployment.** The game is running locally in
a Docker container at **http://127.0.0.1:18083/html5/**; only the manual
two-window multiplayer playtest is left to the owner (transport, auth, assets and
persistence are verified).
**Date:** 2026-11-30. **Baseline:** `main` @ `0c876850` (Phase 3B.1 accepted
12/12; 3B.2 committed).
**Cloud hosting:** not deployed, not purchased, and dropped from scope at the
owner's request after the preliminary Railway preparation; no Railway project,
account or secret exists. Railway-specific manifests were removed.

## 1. What was delivered

| Item | Result |
| --- | --- |
| Linux image | `bangbang-preview:local`, built from root `Dockerfile` (`python:3.13-slim-bookworm`), 9 min 23 s build, 2,837,925,998 bytes (~2.64 GiB) |
| Local run | `docker run` with only `127.0.0.1:18083 -> 8080` published; health `healthy`; idle 58.6 MiB RAM, 0.12% CPU |
| Native acceleration | `linux-x86_64` `libbb_geometry.so` active (ABI 1, startup self-test passed), Python fallback available |
| Sixcube TCP | `127.0.0.1:49119` inside the container, not reachable from the host |
| Persistence | named volume `bangbang-local-data` at `/data`; survives restart |
| Accounts | private preview accounts provisioned from `BB_PREVIEW_ACCOUNTS`; seeded sessions revoked and seeded passwords randomized at every boot |
| Security | preview mode disables self-registration and the dev test account; login/WebSocket Origin allowlist; optional per-IP login rate limit; admin/debug endpoints not served; mirror fetch disabled |
| Shutdown | SIGTERM drains and exits 0 (`docker stop` returned in 821 ms) |
| Docs | `docs/DEPLOYMENT_LOCAL_DOCKER.md`, `docs/plans/PHASE_3D_PLAN.md`, `deploy/local-docker.ps1` |

## 2. Verification evidence (all run on this machine, 2026-11-30)

Environment: Windows host, Docker Desktop 29.6.2 using the Linux engine
(`29.6.2 linux x86_64`), `hello-world` PASS.

### 2.1 Image build

`docker build --progress=plain -t bangbang-preview:local .` → exit 0.
Layers: `COPY www/` 3.31 GB (the browser asset packs), `COPY server/` 7.21 MB,
`COPY data/bangbang.sqlite3` 13.4 MB. Build log:
`.artifacts/phase3d-build.log` (ignored).

### 2.2 Automated container probes

`.artifacts/phase3d_local_verify.py` — **ALL LOCAL DEPLOYMENT CHECKS PASS**:

| Check | Result |
| --- | --- |
| `/health` returns the BangBang service identity | PASS |
| `/html5/` returns 200 `text/html`; `/html5/net.js` 200 `text/javascript` | PASS |
| Missing asset returns 404 | PASS |
| `/../server/app.py` traversal returns 404 | PASS |
| `player1` login from the allowed Origin returns `success: true` | PASS |
| Session cookie is `HttpOnly` + `SameSite=Lax` | PASS |
| Wrong password rejected | PASS |
| Unknown account rejected and not provisioned (two attempts) | PASS |
| Development test account `1` rejected in preview mode | PASS |
| Login from foreign Origin rejected (403) | PASS |
| `/admin/buff/` and `/api/admin/*` not served (403) | PASS |
| WebSocket `/html5/ws?role=GATE` upgrades with cookie + allowed Origin (`101`) | PASS |
| WebSocket with foreign Origin rejected (403) | PASS |
| Native TCP 49119 unreachable from the host | PASS |

Both provisioned accounts authenticate (`player1`, `player2`) through
`/api/login` with the allowed Origin.

### 2.3 Persistence and lifecycle

| Check | Evidence |
| --- | --- |
| First boot seeds volume + revokes sessions | logs: `[preview] seeding SQLite database`, `[preview] provisioned 2 account(s); seeded sessions revoked` |
| Database state | 8 users (6 seeded with randomized passwords + 2 preview), 0 sessions at boot, 6 worlds |
| `docker restart` | health ready in 8 s; users/world preserved; sessions cleared by design; login after restart `success: true` |
| `docker stop` (SIGTERM) | container exit code **0**, HTTP port released, logs `stop signal received: 15`; stop returned in 821 ms |
| Docker healthcheck | `Up (healthy)` after startup |

### 2.4 Browser evidence

- Headless Edge screenshot of the served client:
  `.artifacts/phase3d-local-page2.png` — the real login screen
  ("BANG BANG / Đăng nhập để vào sảnh", account/password fields, "Vào game")
  rendered from `http://127.0.0.1:18083/html5/`.
- Automated headless *typing* into the canvas-style login was attempted but the
  visible fields are canvas-drawn; the automation can see the hidden inputs with
  zero-size rects, so the final UI login is the owner's manual step.
- A normal browser was opened at the game URL on the host for the manual check.

### 2.5 Existing gates

`npm run test:unit` → **84 Python + 13 Node PASS**, exit 0 (75 Phase 3B.1 +
9 new `test_preview_config.py`). The server change is opt-in via `BB_PREVIEW_*`
variables; a normal local run keeps the Phase 3B.1 behavior (verified by the
existing characterization tests).

## 3. Changes (uncommitted)

| Path | Change |
| --- | --- |
| `server/preview_config.py` | new opt-in helpers: preview flag, Origin allowlist, proxy-aware scheme/Secure cookie, client IP, bounded login rate limiter |
| `server/app.py` | login Origin allowlist integration, preview disables provisioning/test account, rate limit, `Secure` cookie, SIGTERM→stop event when `BB_GRACEFUL_STOP=1` |
| `server/html5_bridge.py` | WebSocket same-origin check accepts configured preview origin and proxy scheme |
| `tests/python/test_preview_config.py` | 9 tests for the preview helpers |
| `Dockerfile`, `.dockerignore` | Linux image, excludes `.git`, docs, dev tools, Windows runtime, unused data |
| `deploy/entrypoint.sh` | volume seed, account provisioning, bind/port/env wiring |
| `deploy/preview_accounts.py` | idempotent account provisioning, session revocation, seeded password randomization |
| `deploy/local-docker.ps1` | start/stop/restart/status/logs helper |
| `docs/DEPLOYMENT_LOCAL_DOCKER.md`, `docs/plans/PHASE_3D_PLAN.md` | runbook and plan/decision record |

No gameplay, protocol-semantics, SQLite schema, save-format or dependency
change. No commit or push was made for this phase yet.

## 4. Acceptance criteria (local Docker)

| # | Criterion | Status |
| --- | --- | --- |
| 1 | Docker container runs on Linux | PASS (built + running) |
| 2 | No Windows executable dependency | PASS (container runs `server/app.py` on Python 3.13; `msvcrt` launcher excluded) |
| 3 | HTTP and WebSocket work through the published port | PASS (`/html5/`, WS upgrade verified) |
| 4 | Native TCP is not exposed publicly | PASS (port 49119 unreachable from host) |
| 5 | Two players can join the same match | PARTIAL — two accounts + WS transport verified; canvas-UI login and room/match check is manual |
| 6 | Multiplayer synchronization works | PARTIAL — Phase 1/2/3B live gates already cover sync on the normal server; container transport verified, live match check manual |
| 7 | SQLite keeps data across redeployment/restart | PASS (volume restart test) |
| 8 | Debug/admin endpoints are not exposed | PASS (403, admin not enabled) |
| 9 | Graceful shutdown works | PASS (SIGTERM exit 0, <1 s) |
| 10 | Security and regression gates PASS | PASS (84 Python + 13 Node; Phase 3B.1 controls preserved) |
| 11 | Resource usage and latency measurements exist | PARTIAL — idle memory/CPU measured (58.6 MiB / 0.12%); no latency benchmark or load test |
| 12 | Rollback and backup are documented | PASS (`docs/DEPLOYMENT_LOCAL_DOCKER.md` §5, plan §6) |

Overall: **COMPLETE for deployment; 3 of 12 criteria remain partially manual**
(two-window match, live sync check, latency/load measurements). The owner can
finish 5/6 by logging in with two profiles; 11 needs a separate load test.

## 5. Remaining risks and follow-ups

1. **Manual playtest required** for the canvas login → lobby → two-player match
   path; automation reached the login screen but not the canvas input.
2. **Image is large** (~2.64 GiB; `www` is 3.1 GB): rebuilds take ~9 minutes;
   trimming unused asset packs is a separate task, not done here.
3. **Session revocation on restart** is intentional; players log in again.
4. **Single replica only** (in-memory match state + single-writer SQLite).
5. **Latency/load** are not measured; only idle container resources.
6. Asset redistribution licensing remains an owner decision if the image is
   shared outside this machine (unchanged from earlier phases).
7. Docker Desktop port proxy kept the host listener briefly after stop; the
   container itself exited 0 and the port was free on restart. Not a game issue.

## 6. How to operate

```powershell
# current running container
docker ps --filter name=bangbang-local
docker logs -f bangbang-local

# helper
powershell -File deploy\local-docker.ps1 -Action status
powershell -File deploy\local-docker.ps1 -Action stop
powershell -File deploy\local-docker.ps1 -Action start -Accounts "you:Password1!,friend:Password2!"

# open the game
start http://127.0.0.1:18083/html5/
```

Rebuild after code changes: `docker build -t bangbang-preview:local .` then
`deploy/local-docker.ps1 -Action restart` (or remove and start with the same
volume to keep data).

## 7. Rollback

- Stop the container; the volume keeps accounts/saves.
- Rebuild/start with the previous image tag to roll back code.
- Remove container + `bangbang-local-data` volume for a full reset (next start
  re-seeds and provisions accounts again).
