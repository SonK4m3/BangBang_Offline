# Known Limitations and Unknowns

This is a navigation aid, not a complete bug list or security certification. Re-check current source before acting on a limitation.

## Verified limitations

- The supported packaged environment is Windows 10/11 x64 with bundled CPython 3.13.15 and local loopback play. No Godot project, engine plugin, scene tree or web export pipeline exists. See `docs/CURRENT_STATE.md` and `docs/ENVIRONMENT.md`.
- The package does not support LAN/hosted operation merely by changing a bind address; browser secure-context requirements and deployment security are unresolved. See `README.md` and `docs/NETWORKING.md`.
- `server/sixcube_server.py` is a large integration/dispatch module with per-connection session and lifecycle logic, so apparently local changes can cross many concerns.
- The Sixcube codecs and message handlers are distributed across server and browser modules. The catalog in `docs/knowledge/protocol/MESSAGE_CATALOG.md` is intentionally limited to core scenarios; it is not exhaustive.
- A minimum tracked characterization suite exists under `tests/` (Phase
  3B.0/3B.1/3B.2, `npm run test:unit`) covering frame parsing and strict
  malformed-input parity, combat packet builders, storage guards, checkpoint
  codec, HTTP asset/bind guards, auth KDF/provisioning/throttle, worker timeout/
  cancellation, lifecycle grace bounds, browser frame parsing and snapshot
  comparator. There
  is still no general unit/integration/gameplay/protocol suite: Phase 1 scripts
  and the Phase 2B scenarios remain the only live coverage of the bounded
  multiplayer path, and they do not cover all modes, tank abilities, economy or
  combat outcomes.
- Browser-level mid-match disconnect/reconnect is not automated; Phase 3B.2
  covers the server-side grace/worker bounds with unit tests and documents the
  remaining scenario gap.
- Phase 2C (autonomous development workflow) is missing: no implementation
  artifacts and no plan/report documentation exist, no uncommitted/lost 2C work
  was found, and its review verdict is BLOCKED. This is tracked as process debt
  in `docs/audits/HARDENING_BACKLOG.md` (HB-06/§6).
- GitNexus local index is a navigation aid, but its historical audit noted FTS loading/flow truncation limits. Source tracing and runtime evidence remain necessary.
- Original game asset provenance is not comprehensively recorded. Review redistribution rights before packaging changes; preserve bundled bytes and license files.

## Unknown or not claimed

- Exact behavior for every legacy Sixcube message, mode, tank skill and edge-case branch is not cataloged here.
- Browser support beyond the tested Windows/Edge setup is not claimed by Phase 1 artifacts.
- Native accelerator parity for every geometry/checkpoint workload is not established by the Phase 1 smoke scenario.
- Whether repository skills are discovered automatically in every Codex client/build is not inferred from files alone; the discovery convention is `.agents/skills/` per current Codex documentation, but validate in the target client.
- No full gameplay regression or load/concurrency limit is established by the multiplayer smoke run.

## Update rule

Replace an unknown only after source inspection or reproducible execution. When evidence is narrow, record the condition and scope rather than generalizing the claim.
