# Technical Debt and Risks

> **Superseded/expanded (2026-11-30):** the Phase 3A audit re-verifies these
> claims and adds 21 findings in [docs/audits/TECHNICAL_DEBT.md](audits/TECHNICAL_DEBT.md);
> the prioritized remediation order is in
> [docs/audits/HARDENING_BACKLOG.md](audits/HARDENING_BACKLOG.md). This file is
> kept as the Phase 1-era inventory.

This is a source-based inventory, not a security certification or a list of confirmed runtime failures. Priorities reflect risk if development expands beyond the current local package.

| Priority | Finding | Evidence and consequence |
| --- | --- | --- |
| High before network exposure | Local-only deployment boundary | The packaged launcher uses loopback and README says LAN is unsupported. Direct `app.py` defaults bind broadly; exposing the service without an approved HTTPS/auth deployment design increases attack surface. |
| High before network exposure | Password storage and test-account exception | `auth_store.hash_pw()` is salted SHA-256 without a password-specific work factor; `Store.login()` has a special short-password path for username `1`. Review/migrate before treating accounts as internet-facing credentials. |
| High before remote asset use | Upstream TLS verification disabled | The missing-resource fallback in `app.py` creates an SSL context with hostname and certificate checks disabled. A fetched asset is not authenticated by normal TLS verification. |
| Medium | No tracked automated test suite | No tracked tests or test runner were found. Protocol, combat, account lifecycle, concurrency and transactional behavior are difficult to change safely without characterization tests. |
| Medium | Large protocol handler owns many concerns | `sixcube_server.py` is a very large module with per-connection closures for protocol dispatch, session state, room/match flow, features, tick work and persistence. Changes have broad coupling and are hard to isolate. |
| Medium | Combat core and feature fan-out | `BattleArena` is a large class, while tank abilities and many `m*` UI modules are split across numerous files. Cross-cutting packet/layout changes require synchronized source and client updates. |
| Medium before redistribution | Asset provenance is incomplete in the repository | Ruffle and Python licenses are bundled, but no repository-wide provenance/license ledger was found for original game art, audio, SWFs and packed data. Verify redistribution rights and source hashes before repackaging. |
| Low/operational | Local database is production-like user state | The bundled SQLite file contains playable data and is the default save. A test/maintenance action can damage user progress unless every tool uses an isolated database and the SQLite backup API. |
| Audit limitation | Graph search/flow coverage is partial | GitNexus FTS was unavailable and the analyzer reported omitted/truncated flow candidates. Use source references and runtime tests in addition to graph output. |

## Existing safeguards worth preserving

The WebSocket bridge has role/message allowlists, payload validation and periodic session checks. Admin routes have strict loopback/Host/Origin/CSRF guards and explicit enablement. SQLite helpers use foreign keys and explicit write transactions; economy/admin operations include preview/confirmation and receipts. These controls do not make the package a supported public server.
