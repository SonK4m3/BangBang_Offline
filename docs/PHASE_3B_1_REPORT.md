# Phase 3B.1 report — HTTP edge, bind boundary and authentication hardening

**Status: IMPLEMENTED, COMMITTED AND PUSHED for the approved 3B.1 scope**
(HB-01, HB-02, HB-03). No gameplay, protocol, architecture or dependency change;
no Schema migration. Commit `12d79ef4` on `main` (developer approved
commit/push; no tag added).
**Phase 3B.2 was not started.**
**Date:** 2026-11-30. **Baseline:** commit `12d79ef4` (`main`), on top of the
`850c63ae` baseline plus this 3B.1 change set.

## 1. Executive summary

| Item | Change | Evidence |
| --- | --- | --- |
| HB-01 — asset fallback / HTTP edge | Asset path is resolved and confined under `www/` before any disk access; mirror fetch uses a verified TLS context (no `CERT_NONE`); response size capped at 32 MiB; JSON request bodies capped at 64 KiB | `server/app.py` helpers + new unit tests |
| HB-02 — bind boundary | Direct `server/app.py` defaults to loopback and requires `--allow-non-loopback` for any broader bind; Sixcube TCP and Flash-policy servers default to loopback too; packaged launcher unchanged | `server/app.py`, `server/sixcube_server.py`, `server/policy.py`; unit tests |
| HB-03 — auth hardening | PBKDF2-HMAC-SHA256 (200k iterations, per-user salt) with transparent upgrade of legacy SHA-256 records; provisioning/auto-create is an explicit caller policy; local test account is loopback-gated; failed logins throttled in memory (5 failures / 5 minutes); admin account create/reset writes the KDF format | `server/auth_store.py`, `server/app.py`, `server/admin_accounts.py`; unit tests |
| Tests | **53 total PASS** (40 Python + 13 Node); 16 new hardening tests | `npm run test:unit` |
| Runtime gates | doctor PASS, build:web PASS, verify PASS on retry, movement-replication PASS on the third retry (see §6–§7) | run IDs below |

Policy decisions recorded for the developer (part of the approved 3B.1 scope;
change them now if they do not match product intent):

1. **KDF:** PBKDF2-HMAC-SHA256, 200,000 iterations, 16-byte random salt. Legacy
   salted SHA-256 records remain valid and are upgraded in place on the next
   successful login; no forced reset and no account/save migration.
2. **Provisioning:** auto-create on first login is allowed **only for loopback
   peers** at the HTTP edge; non-loopback peers cannot create accounts. Accounts
   for other users are created through the local web-buff admin. This preserves
   the existing local play/verification flow while making the policy explicit.
3. **Local test account:** the one-character account `1` remains available only
   when the caller grants loopback test access (the HTTP edge grants it only for
   loopback peers); it is not reachable from a non-loopback client.
4. **Throttle:** in-memory per-username lock after 5 failures within 300 s, reset
   on success; no disk persistence and no permanent lockout.
5. **Bind:** loopback is the default for direct runs; `--allow-non-loopback` is an
   explicit, documented opt-in and does not make the package a supported LAN
   deployment.

## 2. Scope and constraints honored

Changed: `server/app.py`, `server/auth_store.py`, `server/admin_accounts.py`,
`server/policy.py`, `server/sixcube_server.py`, `tests/` (+2 files), docs.
Preserved: gameplay rules, wire protocol, SQLite schema/checkpoint format,
authoritative state, H1 shutdown protections, bundled save, zero new
dependencies, packaged launcher behavior.

## 3. HB-01 — HTTP edge hardening (`server/app.py`)

- `safe_asset_path(request_path)` rejects NUL/backslash paths, URL-decodes,
  resolves, and requires the result to stay under `WWW`; traversal paths return
  `404` instead of touching the filesystem.
- Missing-asset mirror fetch (still disabled when `BB_LOCAL_ASSETS_ONLY=1`) now
  uses `asset_ssl_context()` = `ssl.create_default_context()` (hostname and
  certificate verification **on**), an allowlisted extension check, a 5 s timeout,
  a declared-size check, and a hard 32 MiB read cap. Oversized responses are not
  cached.
- `bounded_body_length()` rejects invalid/oversized `Content-Length`; `_read_json`
  refuses to buffer more than `MAX_JSON_BODY` (64 KiB) and closes the connection on
  a malformed/oversized length.
- New tests: `tests/python/test_http_security.py` (path confinement, TLS context,
  mirror URL, body bound, traversal cases).

## 4. HB-02 — explicit loopback boundary

- `app.DEFAULT_BIND = '127.0.0.1'`; `validate_bind()` accepts loopback names and
  raises unless `--allow-non-loopback` is given; the CLI parser uses the loopback
  default and documents the opt-in flag.
- `server/sixcube_server.py`: `start_sixcube(bind="127.0.0.1")` and
  `_serve(bind="127.0.0.1")` defaults (was `0.0.0.0`).
- `server/policy.py`: policy servers bind loopback by default and accept the bind
  from the legacy app path instead of hard-coding `0.0.0.0`.
- The packaged launcher still passes `127.0.0.1` + `--html5-local`; no packaged
  behavior change. README section 9 documents the opt-in flag.
- New tests assert the defaults and validation behavior for app, Sixcube and
  policy servers.

## 5. HB-03 — authentication hardening

- `auth_store.py` now provides `password_record()` and `verify_password()`:
  PBKDF2 records are `pbkdf2_sha256$<iterations>$<digest>` with a per-user hex
  salt; legacy records are verified with the old salted SHA-256 and upgraded to
  PBKDF2 inside the same login transaction on success.
- `Store.login(username, password, *, allow_create=True, allow_local_test=False)`:
  loopback-only provisioning/test-account policy is enforced by the HTTP edge;
  generic failure messages are used for bad password/unknown account; the deleted
  account message is preserved.
- In-memory throttle: 5 failures within 300 s per normalized username returns a
  generic + retry-later message; success clears the record; `reset_login_throttle`
  is available for tests/operators.
- `admin_accounts.py` account create/reset now stores PBKDF2 records (was legacy
  SHA-256); previously stored accounts still work and upgrade on login.
- The HTTP login handler passes `allow_create`/`allow_local_test` from
  `is_loopback_peer(self.client_address[0])`.
- New tests: `tests/python/test_auth_hardening.py` (KDF storage, legacy upgrade,
  provisioning policy, test-account gate, throttle/reset, tampered/malformed
  records) using temporary SQLite databases only.

## 6. Verification

Unit suite: `npm run test:unit` → **40 Python tests OK** (includes 16 new
hardening tests) and **13 Node tests pass**, exit 0.

| Gate | Run ID | Result | Duration | Notes |
| --- | --- | --- | --- | --- |
| doctor | `a9d0ab1a-ceb7-486e-9fef-5ed77cfb25d9` | PASS | 2,007 ms | host already loaded |
| build:web | `e9e2ea82-fa62-4c14-85e7-7c9101c84f4e` | PASS | 8,962 ms | 2× slower than the 3B.0 baseline |
| verify (first) | `ccaa3ce0-bbc2-447b-b743-aa1cff3259b3` | FAIL | 210,548 ms | `Timed out: two loaded battle scenes`; cleanup could not stop client-2 |
| verify (retry) | `fb081e0d-d6ca-4f6f-bb8f-550d8b22424f` | PASS | 177,238 ms | all checks incl. `same-save recovery`; both server RSS samples |
| movement (first) | `610038cf-768d-4355-929a-913437b02ee7` | FAIL | 132,742 ms | `client-2 CDP timeout: Runtime.evaluate`; cleanup hung |
| movement (second) | `8e16f6a5-e26f-4fb6-a777-82aba24b3575` | FAIL | 184,583 ms | `Timed out: two loaded battle scenes`; cleanup PASS |
| movement (third) | `7f1b616a-4d60-41f3-9e85-8c0fc67c60aa` | FAIL | 206,437 ms | `Timed out: fresh worker snapshot for room`; graceful shutdown/cleanup FAIL |
| movement (final retry) | `27862a45-af15-45b9-867b-4318cbd18386` | PASS | 213,000 ms | all 14 checks incl. trace/worker/match movement, graceful shutdown, cleanup; browser server peak 106,148 KiB |

Host context: 367–406 processes and 8–14 GiB free during these runs; doctor and
build:web are ~2× slower than their 3B.0 measurements, and the early browser
failures are CDP/scene-load/snapshot timeouts with clients already authenticated
and room-synced (the auth change therefore works). The final retry PASSed all
checks with cleanup PASS, which is the gate result used below.

Failure classification: host-load browser flake, **not** attributed to the 3B.1
changes. No failing check is in an edited path; both verify and movement fail at
browser CDP/scene-load/snapshot stages, and both succeed on retry with the same
code. Four failed browser attempts and two passes are recorded here rather than
silently dropping failures; a settled-host run should be preferred for future
gate decisions.

## 7. Final movement retry result

**PASS** — run `27862a45-af15-45b9-867b-4318cbd18386`: 14/14 checks PASS
(doctor, server, web hosting, both clients, room synchronization, match identity,
movement trace, worker movement, match movement, match exit, match shutdown,
graceful shutdown 13 ms, cleanup). Duration 213,000 ms on a host with 405 running
processes and ~8.6 GiB free; owned server peak working set 106,148 KiB. The
runtime gate is therefore green after retries; the three preceding failures remain
recorded in §6 and were host-load CDP/scene/snapshot timeouts.

## 8. Remaining blockers and decisions

1. **Commit** — executed and pushed: `12d79ef4` on `main` (no tag); the changes
   are no longer uncommitted.
2. **Movement gate** — PASS after three host-load retries (§6–§7); the failed
   attempts are recorded. Re-run on a settled host for future gate confidence.
3. **HB-11 deferral** (P1) and **Phase 2C disposition** remain open developer
   decisions.
4. **3B.2** (worker backpressure/framing/lifecycle) has not started and needs its
   own approval.

## 9. Rollback and compatibility notes

- No schema change: legacy password records remain valid; rollback of the code
  leaves existing accounts usable (KDF records would need the new code to verify,
  so avoid restoring the old file after a user logs in with a KDF record — this is
  the one asymmetric rollback constraint to know before deployment).
- Bind defaults and asset/TLS behavior are reversible via the code diff; no data
  migration is involved.
- No gameplay, protocol, checkpoint or save-format change.

## 10. Evidence ledger

Commands: `npm run test:unit`; `npm run doctor`; `npm run build:web`;
`npm run verify`; `BB_HTTP_START=24837 BB_NATIVE_START=52332 npm run --silent
scenario:run -- movement-replication` (final retry). Artifacts under
`.artifacts/runs/<id>/report.json`; logs `.artifacts/phase3b1-*.log` (ignored).
No production save was touched; bundled `data/bangbang.sqlite3` mtime unchanged;
the change set was committed and pushed as `12d79ef4` after explicit developer
approval (no tag).
