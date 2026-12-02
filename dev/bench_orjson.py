#!/usr/bin/env python3
"""Measure orjson vs stdlib json on real multiplayer checkpoint payloads.

Read-only against the bundled save: state rows are copied into memory and
re-encoded, never written back. Use the extracted wheel from the spike dir; the
runtime remains stdlib-only until a separate dependency decision.

Usage:
  python dev/bench_orjson.py --orjson-dir .artifacts/orjson-spike/extracted
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "data" / "bangbang.sqlite3"
sys.path.insert(0, str(ROOT / "server"))
from json_codec import dumps as codec_dumps, info as codec_info  # noqa: E402


def load_orjson(directory: Path):
    sys.path.insert(0, str(directory))
    import orjson  # noqa: PLC0415 - deliberate spike-local import
    return orjson


def read_states(limit: int):
    uri = SOURCE_DB.resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    try:
        rows = db.execute(
            "SELECT room_id, phase, state FROM multiplayer_matches "
            "WHERE state IS NOT NULL AND length(state) > 0 "
            "ORDER BY length(state) DESC LIMIT ?", (limit,)).fetchall()
    finally:
        db.close()
    if not rows:
        raise RuntimeError("bundled save has no multiplayer_matches state rows")
    result = []
    for room_id, phase, text in rows:
        result.append({"room_id": room_id, "phase": phase,
                       "state": json.loads(text), "source_bytes": len(text.encode("utf-8"))})
    return result


def scan_types(value, counts: Counter):
    counts[type(value).__name__] += 1
    if isinstance(value, dict):
        for key, child in value.items():
            counts["_dict_key_" + type(key).__name__] += 1
            scan_types(child, counts)
    elif isinstance(value, (list, tuple)):
        for child in value:
            scan_types(child, counts)


def measure(fn, value, repetitions):
    times, payload = [], None
    for _ in range(repetitions):
        begun = time.perf_counter()
        payload = fn(value)
        times.append((time.perf_counter() - begun) * 1000)
    ordered = sorted(times)
    index = min(len(ordered) - 1, int(len(ordered) * 0.95))
    return {"payload": payload, "median_ms": round(statistics.median(times), 4),
            "p95_ms": round(ordered[index], 4), "min_ms": round(ordered[0], 4)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--orjson-dir", type=Path, default=ROOT / ".artifacts" / "orjson-spike" / "extracted")
    parser.add_argument("--samples", type=int, default=11)
    parser.add_argument("--repetitions", type=int, default=20)
    args = parser.parse_args()
    orjson = load_orjson(args.orjson_dir.resolve())
    payloads = read_states(args.samples)

    def stdlib_encode(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    def fast_encode(value):
        return orjson.dumps(value)

    def codec_encode(value):
        return codec_dumps(value).encode("utf-8")

    report = {"generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "python": sys.version.split()[0], "orjson": orjson.__version__,
              "codec": codec_info(), "sourceDb": str(SOURCE_DB),
              "repetitions": args.repetitions, "rows": []}
    aggregate_std, aggregate_fast, aggregate_codec = [], [], []
    for row in payloads:
        counts = Counter()
        scan_types(row["state"], counts)
        std = measure(stdlib_encode, row["state"], args.repetitions)
        fast = measure(fast_encode, row["state"], args.repetitions)
        codec = measure(codec_encode, row["state"], args.repetitions)
        if json.loads(fast["payload"]) != row["state"]:
            raise RuntimeError(f"orjson round-trip mismatch for room {row['room_id']}")
        if json.loads(codec["payload"]) != row["state"]:
            raise RuntimeError(f"codec round-trip mismatch for room {row['room_id']}")
        aggregate_std.append(std["median_ms"])
        aggregate_fast.append(fast["median_ms"])
        aggregate_codec.append(codec["median_ms"])
        report["rows"].append({
            "room_id": row["room_id"], "phase": row["phase"],
            "source_bytes": row["source_bytes"],
            "stdlib": {k: v for k, v in std.items() if k != "payload"},
            "orjson": {k: v for k, v in fast.items() if k != "payload"},
            "codec": {k: v for k, v in codec.items() if k != "payload"},
            "stdlib_bytes": len(std["payload"]), "orjson_bytes": len(fast["payload"]),
            "codec_bytes": len(codec["payload"]),
            "bytes_equal": std["payload"] == fast["payload"],
            "codec_equal": std["payload"] == codec["payload"],
            "types": dict(counts.most_common()),
        })
    report["aggregate"] = {
        "rows": len(payloads),
        "stdlib_median_ms": round(statistics.median(aggregate_std), 4),
        "orjson_median_ms": round(statistics.median(aggregate_fast), 4),
        "codec_median_ms": round(statistics.median(aggregate_codec), 4),
        "orjson_speedup": round(statistics.median(aggregate_std) / max(statistics.median(aggregate_fast), 1e-9), 2),
        "codec_speedup": round(statistics.median(aggregate_std) / max(statistics.median(aggregate_codec), 1e-9), 2),
        "all_round_trips_equal": True,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
