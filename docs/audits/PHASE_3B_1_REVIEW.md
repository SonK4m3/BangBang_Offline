# Independent technical review — Phase 3B.1 (HB-01, HB-02, HB-03)

**Date:** 2026-11-30
**Reviewer:** fresh-context independent reviewer (read-only subagent; no shared
history with the implementation session). Two independent passes were run; the
record below is the consolidated result against commit `12d79ef4` plus the final
worktree. The Lead only consolidated the findings and applied fixes; no reviewer
wrote to the repository.
**Reviewed revision:** commit `12d79ef4` (implementation) on baseline `850c63ae`,
HEAD `0c630b62`; current worktree follow-ups were inspected separately and are
called out as "worktree fix".
**Verdict:** **PASS WITH FINDINGS for HB-01, HB-02 and HB-03** — no outside-`www`
file read/write and no header-forgeable loopback gate were found; the two
medium findings were fixed in the worktree and are covered by new tests.

## 1. Verdicts

| Item | Verdict | Justification |
| --- | --- | --- |
| HB-01 asset/TLS/body bounds | PASS WITH FINDINGS | Confinement, verified TLS and the 32 MiB/64 KiB caps are real and tested; at `12d79ef4` post-decode validation was missing (encoded NUL accepted; encoded backslash formed a UNC path before `resolve`). Worktree fix closes both. Mirror fetch is opt-out via the dev harness, not default-off for direct runs. |
| HB-02 bind boundary | PASS WITH FINDINGS | Loopback defaults for app/Sixcube/policy, explicit `--allow-non-loopback`, unchanged packaged launcher and README documentation are in place. At `12d79ef4` validation was string-prefix only (`127.*` hostnames accepted) and effective-bind reporting was INFO-only. Worktree fix parses addresses, rejects IPv6 early, verifies `server_address` after bind and warns at WARNING for non-loopback. |
| HB-03 authentication | PASS WITH FINDINGS | PBKDF2 (200k), verified legacy upgrade, HMAC comparisons and loopback-gated provisioning are correct. The 5/300 s throttle was a check-then-act race (24/24 concurrent attempts verified). Worktree fix re-checks under the per-user lock, defaults provisioning off, spends KDF time for unknown accounts and bounds the throttle table, with a threaded regression test. |

## 2. Findings and disposition

| # | Sev | Finding (reviewed revision) | Evidence | Disposition |
| --- | --- | --- | --- | --- |
| F1 | medium | `safe_asset_path` checked NUL/backslash only on the raw path before `unquote`; `%00` produced a NUL path and `%5c%5cHOST%5c...` produced a UNC path handed to `resolve()` (SMB/NTLM egress + thread stall) before rejection. | Exec of committed source: `/a%00.png` returned a path containing NUL; `WWW / '\\\\192.0.2.10\\share\\x.png'` discarded the base; `send_head` raised `ValueError: embedded null character`. No outside-`www` read found. | **Fixed in worktree:** decoded `\x00`/`\` rejected before `resolve`; negative cases added (`test_asset_path_traversal_is_rejected`, `test_percent_encoded_separators_are_rejected`). |
| F2 | medium | Throttle check ran before `account_lock` while failures were recorded inside it: a concurrent burst could exceed `LOGIN_MAX_FAILURES`. | Barrier probe, 24 threads, wrong password for an existing user: 24 verified generic failures, 0 throttled. | **Fixed in worktree:** re-check inside the per-user lock; threaded test `test_throttle_check_is_serialized_under_concurrency` (8 threads, exactly 5 generic + 3 throttled). |
| F3 | low | External asset fetch is default-on in code; only `dev/bootstrap.mjs:155` sets `BB_LOCAL_ASSETS_ONLY=1`. Direct `app.py` and the packaged launcher leave it enabled. | `grep`; launcher args carry no env flag. | **Accepted / documented:** the documented development path (and every gate run, `env.localAssetsOnly=true`) disables it; changing the packaged default would alter packaged behavior. Recorded as residual risk. |
| F4 | low | Mirror cache write target can be any non-existent path under `www/` reachable through the `/rez/` gate (e.g. `/rez/../evil.html` → `www\evil.html`); content comes from the fixed HTTPS mirror, no overwrite, no outside-`www` write. | Helper probe; actual write requires a 200 from the mirror (not exercised). | **Accepted / documented:** writes stay inside the served tree and would require the mirror to serve attacker-chosen bytes; restricting to `www/rez` would change packaged asset behavior. Residual risk recorded. |
| F5 | low | `validate_bind` accepted any string starting with `127.`, including DNS names that could resolve off-host. | `validate_bind('127.0.0.1.nip.io')` and `('127.evil.example')` returned the value. | **Fixed in worktree:** `ipaddress.ip_address` parsing; only `localhost` is trusted as a name; `server_address` re-verified after bind; tests added. |
| F6 | low | `::1` was accepted as loopback although all listeners are AF_INET-only, so `--bind ::1` validated then failed. | Code inspection. | **Fixed in worktree:** IPv6 binds rejected early with a clear error (`test_ipv6_bind_is_rejected_early`). |
| F7 | low | Effective bind was INFO-only (hidden at default WARNING), printed the requested string rather than `server_address`, and side-server logs omitted the bind. | Code inspection. | **Fixed in worktree:** side servers log effective bind; the HTTP server logs the resolved `server_address` at WARNING on every start and flags non-loopback separately (value-based, not flag-based). |
| F8 | low | Throttle key set was unbounded for arbitrary usernames; a naive cap that evicts the oldest key can drop a live victim's lockout record. | 1500 distinct unknown users → 1500 retained keys; cap-32 probe showed victim eviction with an eviction-style cap. | **Fixed in worktree:** `LOGIN_MAX_TRACKED_USERS` cap; at the cap only expired windows are reclaimed, so an active lockout is never evicted (`test_throttle_cap_does_not_evict_a_live_lockout`). Trade-off: a spray beyond the cap may fail to track new names (bounded memory), documented as residual. |
| F9 | low | Timing oracle: unknown accounts and legacy SHA-256 records verified faster than PBKDF2 records. | `password_record` measured ≈180 ms; end-to-end timing not measured (unverified). | **Fixed in worktree:** unknown accounts now spend one dummy PBKDF2 verification (`test_unknown_account_still_spends_kdf_time`); legacy-record timing difference remains (upgraded on first success). |
| F10 | low | `Store.login` defaulted `allow_create=True`, so a caller forgetting the flag inherited auto-provisioning. | Code. | **Fixed in worktree:** default is now `False`; HTTP edge already passes the loopback decision explicitly; tests assert the safe default. |
| F11 | low | Loopback gate is peer-IP only: a page in the user's browser is loopback, `/api/login` had no Origin check, so any visited site could auto-create an account. No `X-Forwarded-*` trust exists (not header-forgeable). | Code inspection. | **Fixed in worktree:** `/api/login` rejects non-loopback `Origin` values (`loopback_origin_allowed`, tests); absent Origin (non-browser clients) is unchanged. Local reverse-proxy caveat documented. |
| F12 | low | Throttle is per-username only: no per-peer/global bucket; a known username can be locked out for 5 minutes by 5 bad attempts. | Code/probe. | **Accepted / documented:** local-only threat model; policy records "no permanent lockout". Residual risk recorded. |

## 3. Reviewer-confirmed coverage (not findings)

- Traversal/absolute/encoded traversal rejected; symlink escape reasoned safe via
  `resolve()` + `relative_to(WWW)`.
- TLS certificate and hostname verification restored (`ssl.create_default_context`);
  the sole `urlopen` uses it.
- JSON body bound and mirror size cap helpers; loopback defaults and explicit
  opt-in; IPv6-mapped loopback peer detection; no proxy-header trust.
- PBKDF2 record format, transparent legacy upgrade inside the login transaction,
  `hmac.compare_digest` in both branches, tampered/malformed records rejected.
- Loopback-gated provisioning and test account; case/whitespace cannot bypass the
  throttle key (usernames are case-sensitive; only outer whitespace is stripped).
- No schema or dependency change; `data/bangbang.sqlite3` mtime unchanged.

## 4. Report assessment (`docs/PHASE_3B_1_REPORT.md` at `12d79ef4`)

Overclaims found and corrected in the worktree report:

1. §3 "rejects NUL/backslash paths" — false for `%00`/`%5c` at the commit; the
   worktree fix and §11.1 disclose it.
2. §3 "return 404 instead of touching the filesystem" — `resolve()` touches the
   local filesystem and an encoded UNC path could start network resolution; no
   content was read. Report wording corrected.
3. §5 "per normalized username" — only outer whitespace is stripped; usernames
   are case-sensitive (no bypass, but wording corrected).
4. §1/§5 "5 failures / 5 minutes" presented as a hard bound — it was not under
   concurrency at the commit; the worktree fix makes it a real bound and the
   report states the per-user-lock enforcement.

Accurate at the commit: PBKDF2/migration/admin KDF writes, TLS verification,
32 MiB/64 KiB caps, loopback defaults + opt-in, packaged launcher unchanged,
40 Python + 13 Node test counts, no schema/dependency change, policy decisions
recorded, rollback asymmetry note.

## 5. Remaining risks after the worktree fixes

1. Mirror fetch remains opt-out for direct `app.py`/packaged runs; development and
   every gate run disable it via `BB_LOCAL_ASSETS_ONLY=1`.
2. Mirror cache writes stay inside `www/` but not only inside `www/rez`; content
   is mirror-controlled and the packaged asset path is preserved.
3. PBKDF2-HMAC-SHA256 at 200,000 iterations is below current OWASP guidance
   (≈600,000); recorded policy decision, not changed without developer approval.
4. Per-username throttle only (no per-peer/global bucket); a known account can be
   locked out for the 300 s window.
5. Legacy SHA-256 records verify faster than PBKDF2 records until first successful
   login upgrades them (timing signal reduced but not removed).
6. A local reverse proxy (or any local origin allowed by the loopback gate) can
   still act as a loopback client if it sends a loopback `Origin`.
7. Gate retry classification (`verify` first attempt FAIL then PASS) is Lead-run
   evidence; the independent reviewer did not run browser gates.
8. `urllib` follows redirects before the final-URL guard runs: a mirror-controlled
   redirect can still cause a blind outbound GET to another host. Response bytes
   are discarded unless the final host is the configured mirror, and the mirror is
   TLS-verified, so this is low risk; a blocking redirect handler was not added.
9. Confinement is validated once for `exists()`/mirror caching, while static
   serving re-parses `self.path` through the stdlib `translate_path`; safety relies
   on the two parsers agreeing. Review probes (`%00`, `%5c`, UNC, `/C:/...`,
   `//server/share`, `..%20`) found no outside-`www` read. Defense-in-depth only;
   serving directly from the validated path was not implemented.
10. No in-process `Handler` integration tests (cross-origin login → 403, oversized
    `Content-Length`, traversal → 404); those behaviors are covered at the helper
    level plus the live `verify` flow.
11. A throttle spray that exceeds `LOGIN_MAX_TRACKED_USERS` can make new usernames
    temporarily untracked (bounded-memory trade-off); existing lockouts are never
    evicted and the dummy-KDF cost makes filling the table slow.

## 6. Frozen-tree re-check (Lead-run, after the fixes)

The worktree was frozen (no source/test edits) for the final gate set. Frozen
SHA256 prefixes: `server/app.py` `13D2395C1EF6C90E`, `server/auth_store.py`
`9260FE04EEADCC2C`, `tests/python/test_http_security.py` `BF6F6BD185FDF526`,
`tests/python/test_auth_hardening.py` `E42242D3DD1C5F7E`. Results: full unit suite
**75 Python + 13 Node PASS**; `doctor` PASS (`480e1876-14c7-4839-a1c0-c039e908b3cc`);
`build:web` PASS (`9e75a3fb-b6f3-47e4-b62d-ede69e54ee3e`); `verify` PASS on retry
(`50e51474-62f5-42dc-974e-00f3171fba0a`, 15/15 checks) after one host-load browser
CDP stall (`5ab93b73-9724-4b13-ab57-1552de97174a`). The fixes were committed as
`7caa5b4b` on `main` (not pushed), and a follow-up independent review of that
commit returned **APPROVED WITH NOTES** (no blocker; F1/F2 confirmed fixed, frozen
hashes matched, focused modules 15/15 + 11/11 OK). Remaining notes: throttle-table
saturation, non-loopback browser `Origin` returning 403 by design, dead
`LOOPBACK_BINDS` constant, and the accepted residuals above. See
`docs/PHASE_3B_1_REPORT.md` §11 for the full evidence table.
