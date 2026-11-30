# Local Docker deployment

Status: working locally on this machine (Phase 3D, prepared 2026-11-30).
No cloud deployment is required or configured; the container binds only
`127.0.0.1` and is not reachable from other machines.

## 1. URL and accounts

- Game: **http://127.0.0.1:18083/html5/**
- Health: http://127.0.0.1:18083/health
- Preview accounts are created by the start command (`BB_PREVIEW_ACCOUNTS`); the
  local running container uses two accounts the owner received in chat. Replace
  them with `-Accounts "you:YourPassword1!,friend:YourPassword2!"` on first
  start; passwords are never committed to the repository.

Use two browser profiles/windows (one per account) to test local multiplayer.
There is no self-registration in this mode; the password for the bundled demo
accounts is randomized at every start.

## 2. What runs

One Linux container built from the repository `Dockerfile`:

- Existing Python stdlib server, `--html5-local` (Sixcube TCP stays on
  `127.0.0.1:49119` inside the container and is never published).
- HTTP + WebSocket on container port 8080, published only on
  `127.0.0.1:18083` on this machine.
- SQLite lives on the named Docker volume `bangbang-local-data` at
  `/data/bangbang.sqlite3`; saves/accounts survive container restarts.
- First start seeds the volume from the bundled sample database, revokes all
  seeded sessions, randomizes seeded account passwords and creates the preview
  accounts. Later starts reuse the volume.
- C++ native acceleration is active in the Linux image (`linux-x86_64`,
  startup self-test passed); it falls back to Python automatically if missing.
- SIGTERM is drained through the same bounded shutdown path as the owned local
  server (exit code 0).

## 3. Commands

Build once (after code changes):

```powershell
docker build -t bangbang-preview:local .
```

Start / stop / status / logs (the helper script, from the repo root):

```powershell
powershell -File deploy\local-docker.ps1 -Action start
powershell -File deploy\local-docker.ps1 -Action status
powershell -File deploy\local-docker.ps1 -Action logs
powershell -File deploy\local-docker.ps1 -Action stop
```

First start through the script needs the accounts parameter:

```powershell
powershell -File deploy\local-docker.ps1 -Action start -Accounts "you:YourPassword1!,friend:YourPassword2!"
```

Port `18083` is only a default; pass `-Port 18084` to use another port (also
update the browser URL). Port 8080 on this machine is used by another project,
so it must not be used for BangBang.

To change accounts or passwords: remove the container (the volume keeps saves)
and start again with new `-Accounts`:

```powershell
docker rm -f bangbang-local
powershell -File deploy\local-docker.ps1 -Action start -Accounts "alice:NewPass1!,bob:NewPass2!"
```

To reset the whole playtest state (accounts, saves, world state), remove the
container and the volume:

```powershell
docker rm -f bangbang-local
docker volume rm bangbang-local-data
```

## 4. Verification evidence

The prepared image was verified locally on 2026-11-30:

- `docker build` succeeded; image runs on Linux Python 3.13 with the bundled
  SQLite and the native C++ backend active.
- `/health`, `/html5/` (HTML MIME), `/html5/net.js` (JS MIME) return 200;
  missing assets and `/../server/app.py` return 404.
- Preview account login succeeds; wrong password and unknown accounts are
  rejected (no self-registration); the development test account `1` is disabled.
- Login from a foreign `Origin` is rejected with 403; `/admin/*` is not served.
- WebSocket `/html5/ws?role=GATE` upgrades with the session cookie and an
  allowed origin, and is rejected with a foreign origin.
- Only port 18083 is published; native TCP 49119 is not reachable from the host.
- SQLite data survives `docker restart`; accounts and world state are kept.
- `docker stop` sends SIGTERM, the server drains and exits 0 in under a second.
- Idle container memory is ~58 MiB; CPU is idle after startup.

## 5. Notes and limitations

- Restarting the container revokes active sessions (players must log in again);
  this is intentional so seeded sessions can never be reused.
- Single container/single replica only: match state is in memory and SQLite is
  single-writer. Do not scale horizontally.
- The container is bound to `127.0.0.1`; LAN/remote play is out of scope for this
  deployment and remains unsupported (see `README.md` section 9).
- The image is large (~2.6 GB, mostly browser asset packs). Rebuilds after
  asset changes take a few minutes.
- Railway/cloud hosting is explicitly out of scope for this phase; the
  `Dockerfile` is generic if that is revisited later.
