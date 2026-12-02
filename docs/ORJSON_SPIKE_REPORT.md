# orjson persistence spike — result

**Status:** spike implemented and **positive for the encode path**; vendored
Windows wheel + optional codec are in the worktree, all gates pass. Not yet
committed. The stdlib fallback is retained.
**Date:** 2026-12-02. **Plan:** [COMBO_SPIKE_PLANS.md](plans/COMBO_SPIKE_PLANS.md)
§Spike 2.

## What was built

- `server/vendor/orjson/` — orjson 3.13.0, CPython 3.13 Windows x64 wheel,
  extracted package + Apache-2.0/MIT/MPL-2.0 licenses; provenance and hashes in
  `server/vendor/README.md`.
- `server/json_codec.py` — optional `dumps()`: orjson when importable, otherwise
  the exact stdlib `json.dumps(ensure_ascii=False, separators=(',', ':'))`.
  Inserts `server/vendor` into `sys.path`; catches missing ABI/platform.
- `server/battle_persistence.py` — native and fallback graph encoding now use
  `json_codec.dumps`.
- `server/multiplayer_battle._json` — canonical/world JSON uses `json_codec.dumps`.
- `tests/python/test_json_codec.py` — format/round-trip/fallback tests.
- `dev/bench_orjson.py` — read-only benchmark against the bundled save.

No protocol, schema, commit ordering or recovery change; stored JSON text is
byte-identical on the sampled states.

## Benchmark

Read-only sample of 11 `multiplayer_matches.state` rows from the bundled save,
36–49 KB each, 20 repetitions per encoder. Orjson through the actual
`server.json_codec` includes the UTF-8 decode (callers require `str`).

| Metric | stdlib `json.dumps` | orjson raw | `json_codec.dumps` |
| --- | ---: | ---: | ---: |
| median per payload | 0.4324 ms | 0.0410 ms | 0.0763 ms |
| speedup | — | **10.55×** | **5.67×** |
| output bytes | baseline | identical | identical |
| round-trip equality | baseline | 11/11 | 11/11 |

Raw evidence: `.artifacts/orjson-bench.json`;
wheel SHA256 `4ee06e53…8ea4`; extension SHA256 `855abf50…f5e4b`.

## Gates

| Gate | Result |
| --- | --- |
| `npm run test:unit` | PASS — 95 Python + 20 Node tests (codec tests included) |
| `npm run build:web` | PASS — `2faf51e6-5150-4430-aed2-f33aae39a26d` |
| `npm run verify` | PASS 15/15 — `0f114943-5d0e-42e0-8529-cc6183f462aa` |
| `perf-browser-2` | PASS — `bdd41543-bc05-4c29-8cc4-9a0c08cabb12` |

The browser scenario is a smoke/latency check; it is not an encode benchmark.
`verify` exercises checkpoint commit, restart/recovery and settlement ordering
with the vendored codec active.

## Caveats before accepting as production dependency

1. **Encode-only evidence.** The measured 5.67× is JSON text encode; full tick
   latency may not scale proportionally. Pair it with the P1 tick/lock A/B.
2. **Windows ABI.** Only cp313-win_amd64 is vendored; Linux/Docker falls back to
   stdlib. Revisit per deployment target and license/packaging review.
3. **Semantic edge cases.** The sample used decoded JSON state; `Decimal`,
   `Shield`, NaN/Infinity and unusual key types need the fallback/round-trip
   tests extended before claiming full equivalence. The codec already falls back
   on encode errors, but fallback is not a substitute for coverage.
4. **Ordering/side effects.** Bytes are identical on the sample, which keeps
   `world_json` equality comparisons stable; re-check after any stdlib-to-orjson
   rollback or mixed-version restart.
5. **Dependency/license review.** orjson is MPL-2.0/Apache-2.0/MIT licensed; the
   three license files are included. The packaging manifest must include
   `server/vendor/orjson`.

## Verdict

**Positive; keep as the candidate P1 encode dependency.** It is a small,
optional, fallback-safe change with a measured encode win and clean gates. Do
not mark the full P1 persistence item accepted until the end-to-end tick/lock
numbers are measured; the next action is a bounded A/B on the server lane or a
commit/cleanup decision for the current worktree.

**Measured follow-up:** [P1 tick/lock A/B report](P1_AB_REPORT.md) — two
interleaved 10-player bursts show the current tree improving checkpoint/persist
and command wait while SQLite commit p95 remains flat/worse; provisional accept
on the isolated path only.
