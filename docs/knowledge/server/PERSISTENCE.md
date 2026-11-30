# Persistence, Checkpoints and Recovery

## Durable account/world data

`server/storage.py:database_path` selects `BB_DATABASE` (otherwise the bundled save); `connection` opens SQLite and applies connection settings. `save_world` persists world/profile state and optional arena snapshot through the current profile context. Domain modules such as `auth_store.py`, `ranked_matches.py`, `offline_mail.py`, `guilds.py` and progression/economy stores own their schemas and transactions. Use parameterized queries and existing transaction helpers.

The Phase 1 runner makes an isolated copy/backup and supplies its path to a dedicated process. Never run destructive experiments against `data/bangbang.sqlite3`; keep admin keys and generated DB artifacts in ignored run directories.

## Arena checkpoint

`battle_persistence.py:dump_arena` encodes a versioned, data-only snapshot; `restore_arena` validates the version and rebuilds runtime objects, while `resume_packets` creates packets for a reconnecting client. The codec rejects unsupported values rather than loading arbitrary executable objects. Timed events are rebased when restored to account for process downtime.

For shared rooms `BattleService._persist` commits match/checkpoint state in the worker-owned serialized path. For a solo/local arena, `_client_handler`'s `checkpoint` closure calls the appropriate world/ranked persistence path. These are different writers and must not be conflated.

## Recovery behavior and limits

`BattleService._recover` reads persisted shared match records and reconstructs/reconciles process-local match state. The Phase 1 stabilization scenario proves one interrupted shared match retains match identity/checkpoint hash across restart and returns the authenticated host to the lobby on the same isolated DB. It does not prove every match/mode recovery edge case or guarantee that all abandoned states are resumable.

When changing schemas or snapshots, inspect transaction boundaries, version compatibility and disconnect order. Verify on a disposable DB copy and run `npm run verify`; preserve the H1 cleanup error propagation and worker shutdown checks.
