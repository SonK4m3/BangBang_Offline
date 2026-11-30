# Phase 3B.1 acceptance matrix

**Date:** 2026-11-30
**Scope:** HB-01 (asset/HTTP edge), HB-02 (bind boundary), HB-03 (authentication).
**Revisions:** implementation `12d79ef4`; re-verification/review follow-ups
`7caa5b4b` (local, not pushed). Evidence record: `docs/PHASE_3B_1_REPORT.md`;
independent review: `docs/audits/PHASE_3B_1_REVIEW.md`.
**Result: 12/12 accepted.** Item 12 is recorded as "approved with notes" (the
reviewer confirmed no blocker; the notes are non-blocking and listed in §3).

## 1. Acceptance criteria

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Asset paths confined to the intended scope | PASS | `safe_asset_path` URL-decodes, rejects raw/decoded NUL and backslash, resolves and requires the target under `www/`; traversal/UNC/absolute cases return 404 before any file is opened. Tests: `test_asset_path_traversal_is_rejected`, `test_percent_encoded_separators_are_rejected`, `test_safe_asset_path_stays_under_www`. Independent probes found no outside-`www` read; static serving re-parsing the path is a documented defense-in-depth residual. |
| 2 | TLS verification enabled | PASS | `asset_ssl_context()` returns `ssl.create_default_context()`; `test_asset_tls_context_verifies_certificates` asserts `CERT_REQUIRED` + `check_hostname`. Mirror bytes are only accepted from the configured HTTPS host (`allowed_mirror_response_url`, `test_only_the_https_mirror_host_may_supply_bytes`); a mirror-controlled redirect can still cause a blind outbound GET (bytes discarded) — documented residual. |
| 3 | HTTP request/response bounded | PASS (scoped) | JSON POST bodies capped at 64 KiB (`bounded_body_length`, `_read_json` closes on malformed/oversized length; `test_body_length_parser`, `test_json_body_bound_is_bounded`); admin JSON capped separately; mirror responses capped at 32 MiB declared + actual read (`read_mirror_asset`, `test_mirror_response_is_capped`). Local static assets are trusted package files and intentionally not size-capped. |
| 4 | External asset fetching off by default in development | PASS (dev harness) | `dev/bootstrap.mjs:155` sets `BB_LOCAL_ASSETS_ONLY=1` for every managed dev/gate run; all frozen gate reports show `env.localAssetsOnly=true`. A direct `python server/app.py` or packaged run keeps the opt-out mirror fetch enabled — documented residual (packaged behavior preserved). |
| 5 | Server defaults to loopback only | PASS | `app.DEFAULT_BIND='127.0.0.1'`; Sixcube `start_sixcube`/`_serve` and policy `start_policy_servers`/`_serve` default `127.0.0.1` (were `0.0.0.0`); packaged launcher passes `--bind 127.0.0.1 --html5-local`. Test: `test_default_bind_is_loopback`. |
| 6 | Non-loopback binding requires explicit opt-in | PASS | `validate_bind` parses IP literals, trusts only `localhost` as a name, rejects `127.*` hostname spoofing and IPv6 early, and raises without `--allow-non-loopback`; the resolved `server_address` is re-checked after bind. Tests: `test_loopback_binds_are_accepted`, `test_broad_bind_requires_explicit_opt_in`, `test_ipv6_bind_is_rejected_early`. |
| 7 | Password KDF and migration verified | PASS | PBKDF2-HMAC-SHA256, 200,000 iterations, 16-byte per-user salt; legacy salted SHA-256 records verify and are upgraded in place inside the login transaction; admin create/reset writes KDF records; `hmac.compare_digest` used. Tests: `test_new_account_uses_kdf_not_plaintext`, `test_legacy_sha256_is_upgraded_on_login`, `test_verify_password_rejects_tampered_and_malformed_records`. |
| 8 | Account provisioning policy approved | PASS | Developer approved the recorded policy 2026-11-30: loopback-only provisioning with explicit `allow_create` (store default off), loopback-gated test account `1`, 5-failures/300 s per-user throttle, loopback bind default. Recorded in `docs/PHASE_3B_1_REPORT.md` §1 (Approval), `docs/plans/PHASE_3B_PLAN.md` row 7, README §8/§9. |
| 9 | Login protection works correctly | PASS | At most 5 failures per 300 s per trimmed username, check re-evaluated under the per-user account lock (race fixed); unknown accounts spend a dummy PBKDF2 verify; failure table bounded and never evicts a live lockout. Tests: `test_repeated_failures_are_throttled_and_success_resets`, `test_throttle_check_is_serialized_under_concurrency` (8 parallel → 5 generic + 3 throttled), `test_throttle_table_stays_bounded`, `test_throttle_cap_does_not_evict_a_live_lockout`, `test_unknown_account_still_spends_kdf_time`. |
| 10 | All security regression tests PASS | PASS | Full suite 75 Python + 13 Node PASS, exit 0 (frozen tree); focused modules 15/15 HTTP-security and 11/11 auth; independent reviewer reproduced 15/15 + 11/11 and matched the frozen SHA256 prefixes. |
| 11 | Multiplayer, persistence and H1 protections still PASS | PASS | `npm run verify` `50e51474-62f5-42dc-974e-00f3171fba0a` 15/15: both clients authenticated, room sync, match identity/movement/exit/shutdown, same-save recovery (persistence/restart), server graceful shutdown exit 0 with ports released, cleanup PASS. Lifecycle/checkpoint unit tests also PASS. Two browser attempts failed earlier (host-load CDP/cleanup stalls) and both retries PASSed; failures recorded in report §11. |
| 12 | Independent review APPROVED | PASS (approved with notes) | Reviewer verdict at `12d79ef4`: PASS WITH FINDINGS (HB-01/02/03); the two medium findings were fixed in `7caa5b4b`, and the follow-up review of that commit returned **APPROVED WITH NOTES** — no blocker, F1/F2 confirmed fixed, frozen hashes matched. Notes: documentation status (fixed by the status record), throttle-table saturation in unsupported non-loopback mode, non-loopback browser `Origin` returns 403 by design, dead `LOOPBACK_BINDS` constant (cleanup only). |

## 2. Evidence commands

- `npm run test:unit` → 75 Python (`unittest`, exit 0) + 13 Node (`node --test`, pass 13/fail 0).
- `npm run doctor` → PASS `480e1876-14c7-4839-a1c0-c039e908b3cc`.
- `npm run build:web` → PASS `9e75a3fb-b6f3-47e4-b62d-ede69e54ee3e`.
- `npm run verify` → FAIL `5ab93b73-9724-4b13-ab57-1552de97174a` (browser CDP stall),
  PASS retry `50e51474-62f5-42dc-974e-00f3171fba0a` (15/15).
- Demonstration probes (`.artifacts/`, ignored): `phase3b1_probe.py`,
  `phase3b1_probe2.py` — all legitimate/rejected cases PASS.
- `data/bangbang.sqlite3` mtime unchanged (2026-11-27 15:42); no production save touched.

## 3. Non-blocking notes and residual risks

Reviewer notes (no blocker): throttle-table saturation only matters in the
unsupported non-loopback mode; `--allow-non-loopback` remote browser origins get
403 on login by design (documented); dead `LOOPBACK_BINDS` constant can be removed
in cleanup; the first unknown-account attempt pays a one-time extra KDF cost.

Accepted residual risks (full list in `docs/audits/PHASE_3B_1_REVIEW.md` §5):
mirror fetch is opt-out for direct/packaged runs; cache writes stay inside `www/`
but not only `www/rez`; redirect blind GET; static-serving re-parse; PBKDF2 200k
below current OWASP guidance (recorded policy); per-username 300 s lockout;
legacy-record timing; local reverse-proxy loopback caveat; no in-process Handler
integration tests.

## 4. Commit / push status

- `12d79ef4` — original 3B.1 implementation (pushed).
- `7caa5b4b` — re-verification and independent-review follow-ups (local, **not
  pushed**; developer approved the commit).
- This status/acceptance record is a follow-up commit; no push was requested.
