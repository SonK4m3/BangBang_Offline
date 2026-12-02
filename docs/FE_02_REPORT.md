# FE-02 report — Sixcube read cursor

**Status:** IMPLEMENTED, gates PASS; awaiting review/commit.
**Date:** 2026-12-01. **Base:** `dba080d0` (layer-map docs) with the Phase 3E
code/instrumentation in `7100c5be`. **Plan:** [FE_SLICES_PLAN.md](plans/FE_SLICES_PLAN.md).

## 1. What changed

| File | Change |
| --- | --- |
| `www/html5/sixcube.js` | `push()` now walks one cursor over the reassembled buffer, reads length/msgId directly from indices, and compacts the consumed tail once per push instead of slicing the remaining buffer after every packet. `raw`/`payload` remain independent copies; handshake, length validation, callback order and the 1 MiB guard are unchanged. A `finally` block preserves the old callback-throw contract (already delivered frames are removed, the throwing frame stays for the next push). |
| `tests/node/test_frames.test.mjs` | Added 7 framing tests: 256 frames in one chunk, three-way split, two frames plus partial third, raw/payload copies after later chunks, split handshake, zero/under-eight rejections, callback-throw retry contract. |
| `dev/bench_parser.mjs` | New deterministic benchmark (no dependencies). Builds byte streams, verifies event count and checksum, reports median/p95 and frames/MB per second; `BB_PARSER_MODULE` can point at an old copy for interleaved comparisons. |

No wire format, message ID, callback signature, server code, gameplay rule or
SQLite change. No new runtime dependency.

## 2. Benchmark evidence

Method: `node dev/bench_parser.mjs` with the old module copied from
`HEAD:www/html5/sixcube.js` and selected through
`BB_PARSER_MODULE=../.artifacts/sixcube-old.mjs`; old/new run interleaved three
times on the same machine. Each process warm-up pass, then five measured
passes; medians in milliseconds. Every pass verifies frame count and checksum.

| Scenario (frames / chunk) | Old median (3 pairs) | New median (3 pairs) | Result |
| --- | --- | --- | --- |
| tiny-1-byte-chunks (8000 / 1 B) | 16.4 / 20.1 / 17.4 ms | 16.9 / 23.6 / 15.9 ms | within run-to-run noise |
| many-64k-chunks (4000 / 64 KiB) | 101.5 / 134.7 / 89.9 ms | 0.55 / 0.96 / 0.52 ms | **~100–200× faster** |
| large-frames-64k (1200 / 64 KiB) | 44.7 / 63.6 / 36.9 ms | 12.1 / 12.3 / 8.5 ms | **~3–5× faster** |
| partial-257-byte (2500 / 257 B) | 5.16 / 7.07 / 5.66 ms | 6.49 / 5.41 / 5.34 ms | within noise |

The target path — many frames arriving in one chunk, where the old code copied
the whole remaining buffer after every packet — is the large win. Tiny-chunk
and partial-chunk streams are dominated by the per-push reassembly copy, which
this increment does not change; they stay inside the observed spread.

Raw evidence (ignored): `.artifacts/fe02-parser-baseline.json`,
`.artifacts/fe02-parser-after*.json`, `.artifacts/fe02-old-*.json`,
`.artifacts/fe02-new-*.json`, `.artifacts/sixcube-old.mjs`.

## 3. Correctness and gates

| Gate | Command | Result |
| --- | --- | --- |
| Unit (Python + Node) | `npm run test:unit` | PASS — 92 Python tests OK, 20 Node tests pass / 0 fail |
| Static web | `npm run build:web` | PASS — run `a903010f-d7fb-482f-be0c-26e56ba60f07` |
| Browser performance smoke | `npm run scenario:run -- perf-browser-2` | PASS — run `ab63e3f6-439f-45e7-b9f0-c6d225e3a512` |
| Live multiplayer/persistence | `npm run verify` | PASS 15/15 — run `ba67ca1c-d800-4d8e-97fe-64edfea278da` |

Unit log: `.artifacts/fe02-gates.log`. The browser scenario exercises the real
client parser in both clients; it is a smoke check, not a parser microbenchmark.
Framing tests assert byte-identical `raw`/payload, order, split/coalesced
frames, invalid lengths, handshake split, retained copies and the callback-throw
retry contract.

## 4. Decision and remaining risk

**Keep the change.** The planned target is fixed (per-packet tail copies) and
all gates pass. Remaining risk is a missed edge case in stream reassembly, which
is why ownership stays copy-based in this increment and why a future
`subarray`-based payload optimisation needs a documented lifetime change, not a
silent follow-up.

## 5. Next

FE-01 render pose reuse (see plan §3): baseline `perf-browser-2`, then the
per-frame pose cache and sort precomputation. FE-02 is ready to commit as a
single slice; no push without a separate request.
