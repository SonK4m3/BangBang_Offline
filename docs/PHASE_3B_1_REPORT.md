# Phase 3B.1 report — HTTP edge, bind boundary and authentication hardening

**Status: IMPLEMENTED.** The original 3B.1 scope (HB-01, HB-02, HB-03) was
committed and pushed as `12d79ef4`; the re-verification and independent-review
follow-ups were committed as `7caa5b4b` (local, not pushed). No gameplay,
protocol, architecture or dependency change; no Schema migration. No tag added.
**Re-verified 2026-11-30 after the later phases:** gates re-run at HEAD
`0c630b62`, an independent review recorded (§12), and its two medium plus
implementable low findings fixed in `7caa5b4b`; the independent follow-up review
of that commit returned **APPROVED WITH NOTES** (no blockers). Acceptance matrix:
`docs/PHASE_3B_1_ACCEPTANCE.md`; see §11–§12.
**Phase 3B.2 was not started in the 3B.1 scope.**
**Date:** 2026-11-30. **Baseline:** commit `12d79ef4` (`main`), on top of the
`850c63ae` baseline plus this 3B.1 change set.

## 1. Executive summary

| Item | Change | Evidence |
| --- | --- | --- |
| HB-01 — asset fallback / HTTP edge | Asset path is resolved and confined under `www/`; raw **and percent-encoded** NUL/backslash and escaping targets are rejected before any file is opened or fetched; mirror fetch uses a verified TLS context (no `CERT_NONE`) and only the configured HTTPS host may supply bytes; response size capped at 32 MiB; JSON request bodies capped at 64 KiB | `server/app.py` helpers + new unit tests |
| HB-02 — bind boundary | Direct `server/app.py` defaults to loopback and requires `--allow-non-loopback` for any broader bind; bind values are parsed as IP addresses (or `localhost`), IPv6 is rejected early, the resolved `server_address` is re-checked after bind and reported at WARNING for the opt-in path; Sixcube TCP and Flash-policy servers default to loopback too; packaged launcher unchanged | `server/app.py`, `server/sixcube_server.py`, `server/policy.py`; unit tests |
| HB-03 — auth hardening | PBKDF2-HMAC-SHA256 (200k iterations, per-user salt) with transparent upgrade of legacy SHA-256 records; provisioning/auto-create requires an explicit caller `allow_create` (off by default); local test account is loopback-gated; failed logins throttled in memory (5 failures / 300 s) with the check re-evaluated under the per-user lock; admin account create/reset writes the KDF format | `server/auth_store.py`, `server/app.py`, `server/admin_accounts.py`; unit tests |
| Tests | **53 total PASS** at the commit (40 Python + 13 Node; 16 new hardening tests); after the review follow-ups in §11.1: **75 Python + 13 Node PASS** | `npm run test:unit` |
| Runtime gates | doctor PASS, build:web PASS, verify PASS on retry, movement-replication PASS on the third retry (see §6–§7); fresh re-verification at HEAD in §11 | run IDs below |

Policy decisions recorded for the developer (part of the approved 3B.1 scope;
change them now if they do not match product intent):

1. **KDF:** PBKDF2-HMAC-SHA256, 200,000 iterations, 16-byte random salt. Legacy
   salted SHA-256 records remain valid and are upgraded in place on the next
   successful login; no forced reset and no account/save migration.
2. **Provisioning:** auto-create on first login is allowed **only for loopback
   peers** at the HTTP edge, and only when the edge passes `allow_create`
   explicitly (the store default is off). Non-loopback peers cannot create
   accounts. Accounts for other users are created through the local web-buff
   admin. This preserves the existing local play/verification flow while making
   the policy explicit.
3. **Local test account:** the one-character account `1` remains available only
   when the caller grants loopback test access (the HTTP edge grants it only for
   loopback peers); it is not reachable from a non-loopback client.
4. **Throttle:** in-memory per-username lock after 5 failures within 300 s,
   re-checked under the per-user lock, reset on success; no disk persistence and
   no permanent lockout.
5. **Bind:** loopback is the default for direct runs; `--allow-non-loopback` is an
   explicit, documented opt-in and does not make the package a supported LAN
   deployment.

**Approval:** the developer confirmed the recorded provisioning policy
(loopback-only provisioning with explicit `allow_create`, loopback-gated test
account, 5-failures/300 s per-user throttle, loopback bind default) on
2026-11-30 during the Phase 3B.1 re-verification session.

## 2. Scope and constraints honored

Changed: `server/app.py`, `server/auth_store.py`, `server/admin_accounts.py`,
`server/policy.py`, `server/sixcube_server.py`, `tests/` (+2 files), docs.
Preserved: gameplay rules, wire protocol, SQLite schema/checkpoint format,
authoritative state, H1 shutdown protections, bundled save, zero new
dependencies, packaged launcher behavior.

## 3. HB-01 — HTTP edge hardening (`server/app.py`)

- `safe_asset_path(request_path)` rejects raw **and percent-encoded** NUL/backslash
  paths, URL-decodes, resolves, and requires the result to stay under `WWW`;
  traversal/UNC/escaping values return `404` before any file is opened (the
  confinement check resolves the local path; no outside-`www` content is read).
- Missing-asset mirror fetch (still disabled when `BB_LOCAL_ASSETS_ONLY=1`) now
  uses `asset_ssl_context()` = `ssl.create_default_context()` (hostname and
  certificate verification **on**), an allowlisted extension check, a 5 s timeout,
  a declared-size check, a hard 32 MiB read cap, and a final-URL guard so only the
  configured HTTPS mirror host may supply bytes; oversized or redirected responses
  are not cached, and swallowed fetch failures are logged at DEBUG.
- `bounded_body_length()` rejects invalid/oversized `Content-Length`; `_read_json`
  refuses to buffer more than `MAX_JSON_BODY` (64 KiB) and closes the connection on
  a malformed/oversized length.
- `/api/login` rejects a non-loopback `Origin` header (CSRF guard for
  provisioning); non-browser clients that send no `Origin` are unchanged.
- New tests: `tests/python/test_http_security.py` (path confinement incl.
  encoded NUL/backslash, TLS context, mirror URL/host guard/size cap, body bound,
  traversal cases, bind validation, origin guard).

## 4. HB-02 — explicit loopback boundary

- `app.DEFAULT_BIND = '127.0.0.1'`; `validate_bind()` parses IP addresses (only
  loopback is accepted), trusts only the `localhost` name, rejects IPv6 early
  (listeners are AF_INET-only), and raises unless `--allow-non-loopback` is given;
  the CLI parser uses the loopback default and documents the opt-in flag. After
  bind, `server_address` is re-checked for loopback and the effective bind is
  reported (side servers at INFO, opt-in non-loopback at WARNING).
- `server/sixcube_server.py`: `start_sixcube(bind="127.0.0.1")` and
  `_serve(bind="127.0.0.1")` defaults (was `0.0.0.0`).
- `server/policy.py`: policy servers bind loopback by default and accept the bind
  from the legacy app path instead of hard-coding `0.0.0.0`.
- The packaged launcher still passes `127.0.0.1` + `--html5-local`; no packaged
  behavior change. README section 9 documents the opt-in flag.
- New tests assert the defaults, IP/hostname validation, early IPv6 rejection and
  explicit opt-in behavior for app, Sixcube and policy servers.

## 5. HB-03 — authentication hardening

- `auth_store.py` now provides `password_record()` and `verify_password()`:
  PBKDF2 records are `pbkdf2_sha256$<iterations>$<digest>` with a per-user hex
  salt; legacy records are verified with the old salted SHA-256 and upgraded to
  PBKDF2 inside the same login transaction on success.
- `Store.login(username, password, *, allow_create=False, allow_local_test=False)`:
  provisioning is off unless the caller explicitly enables it; the HTTP edge
  enables both flags only for loopback peers; generic failure messages are used
  for bad password/unknown account; the deleted account message is preserved.
- In-memory throttle: at most 5 failures within 300 s per trimmed username
  (usernames are case-sensitive), checked and re-checked under the per-user
  account lock so a parallel burst cannot exceed the bound; unknown accounts spend
  one dummy PBKDF2 verification before the generic failure; the failure table is
  capped (`LOGIN_MAX_TRACKED_USERS`) with expired-window pruning; success clears
  the record; `reset_login_throttle` is available for tests/operators.
- `admin_accounts.py` account create/reset now stores PBKDF2 records (was legacy
  SHA-256); previously stored accounts still work and upgrade on login.
- The HTTP login handler passes `allow_create`/`allow_local_test` from
  `is_loopback_peer(self.client_address[0])` and rejects non-loopback `Origin`.
- New tests: `tests/python/test_auth_hardening.py` (KDF storage, legacy upgrade,
  provisioning policy incl. the safe default, test-account gate, throttle/reset,
  serialized concurrent throttle, bounded table, dummy-KDF call,
  tampered/malformed records) using temporary SQLite databases only.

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

## 11. Re-verification and review follow-ups (2026-11-30, session after 3C.2)

The 3B.1 deliverables were re-checked from a clean worktree at HEAD `0c630b62`
(which includes the later approved 3B.2/3B.3/3C changes) to confirm the controls
still hold, and an independent security review was run (§12). The review produced
two medium findings plus low/INFO findings; the fixes are in commit `7caa5b4b`
on `main` (not pushed, developer approved the commit) and are covered by new
tests.

| Gate | Run ID | Result | Duration | Notes |
| --- | --- | --- | --- | --- |
| unit (before follow-ups) | `npm run test:unit` | PASS | 40.8 s | 65 Python + 13 Node, exit 0 |
| doctor (before follow-ups) | `7890afbe-34c3-48a7-82d2-b610b1b52680` | PASS | 4,236 ms | 359–408 host processes |
| build:web (before follow-ups) | `bfc3acc3-5ff7-422e-976e-5add24b5b949` | PASS | 9,745 ms | no regression |
| verify (first) | `e54368bf-2b57-4d68-84b5-3d172e5e818d` | FAIL | 196,737 ms | restart stage: `Timed out: client-1 exit before restart`; cleanup could not exit client-1; every functional check before restart PASSed |
| verify (retry) | `97f3b174-630b-46e4-afd9-c0e4821d4572` | PASS | 148,377 ms | all checks incl. `same-save recovery`, both graceful shutdowns and cleanup; `env.localAssetsOnly=true` |
| unit (after review fixes) | `npm run test:unit` | PASS | 5.9 s | 74 Python + 13 Node, exit 0 |
| doctor (after review fixes) | `68df8543-5573-4e23-887e-2ab36e43e495` | PASS | 866 ms | host 368 processes, 11.6 GiB free |
| build:web (after review fixes) | `976b8da5-5143-47fd-94f0-e9edf94adb9d` | PASS | 4,504 ms | all checks PASS |
| verify (after review fixes) | `6838437a-2f89-4259-af35-56eed19726ad` | PASS | 102,955 ms | all 15 checks incl. same-save recovery; 368 processes, 11.5 GiB free; cleanup PASS |
| unit (frozen tree) | `npm run test:unit` | PASS | 6.5 s | **75 Python + 13 Node**, exit 0 |
| doctor (frozen tree) | `480e1876-14c7-4839-a1c0-c039e908b3cc` | PASS | 1,437 ms | host 367 processes, 11.8 GiB free |
| build:web (frozen tree) | `9e75a3fb-b6f3-47e4-b62d-ede69e54ee3e` | PASS | 6,703 ms | all checks PASS |
| verify (frozen tree, first) | `5ab93b73-9724-4b13-ab57-1552de97174a` | FAIL | 86,442 ms | `client-1 CDP timeout: Runtime.evaluate` + cleanup could not exit client-1; browser stall at client login (host 370→397 processes, 11.8→9.4 GiB) |
| verify (frozen tree, retry) | `50e51474-62f5-42dc-974e-00f3171fba0a` | PASS | 74,807 ms | 15/15 checks incl. same-save recovery; host 358 processes, 12.5 GiB free; cleanup PASS |

Two browser attempts failed in this re-verification session: the first verify
failed at the restart stage (`client-1 exit`/cleanup), and the frozen-tree first
attempt failed with a CDP stall at client login; both retries on unchanged code
PASSed. Both are the host-load browser/cleanup class recorded in §6 (process
count and free-memory deltas above), not a security-path failure: whenever the
browser reached login, both clients authenticated and the app-side checks PASSed.

### 11.1 Follow-ups applied after re-verification and independent review

- **Encoded asset paths:** `safe_asset_path` now rejects `%00` and `%5c` after
  decoding; the raw-only check let them through (confinement still held, so this
  was an intent/defense-in-depth gap, not an escape). Tests:
  `test_asset_path_traversal_is_rejected`,
  `test_percent_encoded_separators_are_rejected`.
- **Throttle race:** the blocked-check is re-evaluated under the per-user account
  lock, so a parallel burst cannot exceed 5 attempts; threaded test
  `test_throttle_check_is_serialized_under_concurrency` (8 threads → exactly 5
  generic + 3 throttled).
- **Bind validation/reporting:** `validate_bind` parses IP addresses, trusts only
  `localhost` as a name, rejects IPv6 early, and the resolved `server_address` is
  re-checked after bind; side servers log their effective bind, and the HTTP server
  logs the resolved `server_address` at WARNING on every start (non-loopback is
  flagged value-based, not flag-based).
- **Throttle table bound:** capped at `LOGIN_MAX_TRACKED_USERS`; at the cap only
  expired windows are reclaimed, so an active victim lockout is never evicted
  (`test_throttle_table_stays_bounded`,
  `test_throttle_cap_does_not_evict_a_live_lockout`).
- **Timing mitigation:** unknown accounts spend one dummy PBKDF2 verification
  (`test_unknown_account_still_spends_kdf_time`).
- **Provisioning default:** `Store.login(..., allow_create=False)` by default; the
  HTTP edge passes the loopback decision explicitly.
- **CSRF/provisioning:** `/api/login` rejects a non-loopback `Origin`
  (`test_loopback_origin_guard`).
- **Mirror fetch:** the final response URL must be the configured HTTPS mirror
  host, and the read/cap is a tested helper
  (`test_only_the_https_mirror_host_may_supply_bytes`,
  `test_mirror_response_is_capped`); fetch failures are logged at DEBUG instead of
  being silently swallowed.

Accepted residuals (detail in `docs/audits/PHASE_3B_1_REVIEW.md` §5): mirror fetch
is opt-out for direct/packaged runs (the dev harness sets
`BB_LOCAL_ASSETS_ONLY=1`); mirror cache writes stay inside `www/` but not only
`www/rez` (packaged asset behavior preserved); `urllib` follows redirects before
the final-URL guard, so a mirror-controlled redirect can still cause a blind
outbound GET (bytes are discarded unless the final host is the mirror); static
serving re-parses the request path through the stdlib `translate_path` (safety
relies on both parsers agreeing; review probes found no outside-`www` read);
PBKDF2 200k is below OWASP guidance and kept as the recorded policy; throttle is
per-username with a 300 s lockout window, and a spray beyond
`LOGIN_MAX_TRACKED_USERS` can make new usernames temporarily untracked (existing
lockouts are never evicted); legacy records verify faster until first upgrade; a
local reverse proxy remains a loopback client; there are no in-process `Handler`
integration tests for the origin/body/traversal responses (helper-level tests plus
the live `verify` flow cover them).

### 11.2 Evidence

Commands: `npm run test:unit`; `npm run doctor`; `npm run build:web`;
`npm run verify`; `runtime\python\python.exe -I -B -X utf8 .artifacts\phase3b1_probe.py`;
`... .artifacts\phase3b1_probe2.py`. Logs:
`.artifacts/phase3b1-gates-final.log`, `.artifacts/phase3b1-gates-frozen.log`,
`.artifacts/phase3b1-verify-frozen-retry.log`, `.artifacts/phase3b1-recheck.log`
(ignored). Frozen implementation hashes (SHA256 prefix): `server/app.py`
`13D2395C1EF6C90E`, `server/auth_store.py` `9260FE04EEADCC2C`,
`tests/python/test_http_security.py` `BF6F6BD185FDF526`,
`tests/python/test_auth_hardening.py` `E42242D3DD1C5F7E`; no source edits were
made while the frozen gate set ran. No production save or `data/bangbang.sqlite3`
touch (mtime unchanged). The follow-up changes were committed as `7caa5b4b` on
`main` with developer approval (not pushed); a status follow-up records that
commit in the docs. Phase 3B.1 is complete for its approved scope.

## 12. Independent technical review (2026-11-30)

A fresh-context, read-only independent reviewer reviewed commit `12d79ef4` (and
the worktree follow-ups in a second pass) against HB-01/02/03 and this report.
Full record: `docs/audits/PHASE_3B_1_REVIEW.md`.

- **Verdicts:** HB-01 PASS WITH FINDINGS, HB-02 PASS WITH FINDINGS, HB-03 PASS
  WITH FINDINGS; no outside-`www` file read/write and no header-forgeable loopback
  gate were found.
- **Findings:** two medium (encoded-NUL/backslash path check; check-then-act
  throttle race) and ten low/INFO items (fetch default-on, cache target inside
  `www/`, `127.*` hostname bind, IPv6 acceptance, weak bind reporting, unbounded
  throttle table, timing oracle, provisioning default-on, missing Origin guard,
  per-username-only throttle). All medium and the implementable low items were
  fixed in commit `7caa5b4b` with tests; the rest are recorded as accepted
  residuals.
- **Report overclaims corrected:** §1/§3/§5 wording now states raw+encoded path
  rejection, per-user-lock throttle enforcement, the `allow_create=False` default,
  and that the confinement check resolves the local path.
- **Follow-up review of `7caa5b4b`:** **APPROVED WITH NOTES** — no blocker; F1
  (encoded path rejection) and F2 (throttle race) confirmed fixed, the frozen
  hashes in §11.2 matched the committed files, and the added bind/throttle/origin/
  mirror hardening passed focused review (15 HTTP + 11 auth tests OK). Notes were
  documentation status (fixed by the status commit), throttle-table saturation,
  non-loopback browser `Origin` returning 403 by design, and a dead
  `LOOPBACK_BINDS` constant (cleanup only).
- The reviewer did not run the browser gates; all §11 gate evidence is Lead-run.
