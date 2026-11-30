#!/usr/bin/env python3
"""Measure persistence write behavior on real checkpoint payloads (HB-09).

Read-only against the bundled save: representative `multiplayer_matches.state`
and `.arena` blobs are copied into a temporary WAL database and written back with
the same single-transaction pattern used by BattleService._persist_many. Reports
per-row payload sizes, batch commit latency, WAL growth/write amplification and
checkpoint cost. No behavior change and no write to data/bangbang.sqlite3.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import statistics
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / "data" / "bangbang.sqlite3"
DEFAULT_JSON = ROOT / ".artifacts" / "persistence-bench.json"
BATCH_SIZES = (1, 5, 10)
REPETITIONS = 3
WRITES_PER_BATCH = 30
SAMPLE_LIMIT = 11
DDL = ("CREATE TABLE multiplayer_matches (room_id INTEGER PRIMARY KEY,"
       "match_uuid TEXT UNIQUE NOT NULL,phase TEXT NOT NULL,state TEXT NOT NULL,"
       "arena BLOB,updated_ms INTEGER NOT NULL)")


def _read_payloads():
    source = sqlite3.connect(SOURCE_DB.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        rows = source.execute(
            "SELECT room_id, phase, state, arena, length(state), length(arena) "
            "FROM multiplayer_matches ORDER BY length(state)+length(arena) DESC LIMIT ?",
            (SAMPLE_LIMIT,)).fetchall()
    finally:
        source.close()
    if not rows:
        raise RuntimeError("bundled save has no multiplayer_matches rows to measure")
    return [
        {"room_id": row[0], "phase": row[1], "state": row[2], "arena": row[3],
         "state_bytes": row[4], "arena_bytes": row[5],
         "payload_bytes": row[4] + (row[5] or 0)}
        for row in rows
    ]


def _new_db(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute(DDL)
    db.commit()
    return db


def _wal_size(db_path):
    wal = Path(str(db_path) + "-wal")
    return wal.stat().st_size if wal.exists() else 0


def _stats(values):
    values = sorted(values)
    if not values:
        return {}
    index = min(len(values) - 1, int(len(values) * 0.95))
    return {
        "median_ms": statistics.median(values),
        "p95_ms": values[index],
        "max_ms": values[-1],
        "mean_ms": statistics.fmean(values),
    }


def run_bench():
    payloads = _read_payloads()
    measurements = []
    with tempfile.TemporaryDirectory(prefix="bb-persist-", dir=ROOT / ".artifacts") as tmp:
        for repetition in range(REPETITIONS):
            for batch_size in BATCH_SIZES:
                db_path = Path(tmp) / f"bench-{repetition}-{batch_size}.sqlite3"
                db = _new_db(db_path)
                for payload in payloads:
                    db.execute("INSERT INTO multiplayer_matches VALUES(?,?,?,?,?,?)",
                               (payload["room_id"], f"bench-{payload['room_id']}",
                                payload["phase"], payload["state"], payload["arena"], 0))
                db.commit()
                wal_before = _wal_size(db_path)
                batches, writes = [], 0
                order = payloads * ((WRITES_PER_BATCH // len(payloads)) + 1)
                while writes < WRITES_PER_BATCH:
                    chunk = order[writes:writes + batch_size]
                    started = time.perf_counter_ns()
                    db.execute("BEGIN IMMEDIATE")
                    for payload in chunk:
                        db.execute(
                            "INSERT INTO multiplayer_matches VALUES(?,?,?,?,?,?) "
                            "ON CONFLICT(room_id) DO UPDATE SET phase=excluded.phase,"
                            "state=excluded.state,arena=excluded.arena,updated_ms=excluded.updated_ms",
                            (payload["room_id"], f"bench-{payload['room_id']}",
                             payload["phase"], payload["state"], payload["arena"], time.time_ns() // 1_000_000))
                    db.commit()
                    batches.append((time.perf_counter_ns() - started) / 1e6)
                    writes += len(chunk)
                wal_after = _wal_size(db_path)
                payload_bytes = sum(payload["payload_bytes"] for payload in order[:writes])
                checkpoint_started = time.perf_counter_ns()
                db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                checkpoint_ms = (time.perf_counter_ns() - checkpoint_started) / 1e6
                db.close()
                measurements.append({
                    "repetition": repetition,
                    "batch_rooms": batch_size,
                    "rows_written": writes,
                    "batches": len(batches),
                    "batch_latency": _stats(batches),
                    "ms_per_row": statistics.fmean(batches) / batch_size,
                    "wal_delta_bytes": max(0, wal_after - wal_before),
                    "payload_bytes": payload_bytes,
                    "wal_over_payload": (wal_after - wal_before) / payload_bytes if payload_bytes else 0,
                    "checkpoint_truncate_ms": checkpoint_ms,
                })
    single_row_items = [item for item in measurements if item["batch_rooms"] == 1]
    summary = {
        "source_db_read_only": str(SOURCE_DB.relative_to(ROOT)),
        "sample_rows": len(payloads),
        "state_bytes": {"min": min(p["state_bytes"] for p in payloads),
                        "max": max(p["state_bytes"] for p in payloads),
                        "total": sum(p["state_bytes"] for p in payloads)},
        "arena_bytes": {"min": min(p["arena_bytes"] or 0 for p in payloads),
                        "max": max(p["arena_bytes"] or 0 for p in payloads),
                        "total": sum(p["arena_bytes"] or 0 for p in payloads)},
        "combined_payload_bytes": {"min": min(p["payload_bytes"] for p in payloads),
                                   "median": statistics.median(p["payload_bytes"] for p in payloads),
                                   "max": max(p["payload_bytes"] for p in payloads),
                                   "total": sum(p["payload_bytes"] for p in payloads)},
        "journal_mode": "WAL",
        "synchronous": "FULL (production storage.py does not override the default)",
        "writes_per_batch": WRITES_PER_BATCH,
        "measurements": measurements,
        "single_row_batch_median_ms": _stats([item["batch_latency"]["median_ms"]
                                               for item in single_row_items]),
        "proposed_checkpoint_cap_bytes": 512 * 1024,
        "conclusion": "measurement only; no persistence behavior change in 3B.3",
    }
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Measure WAL/checkpoint persistence behavior")
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    args = parser.parse_args(argv)
    summary = run_bench()
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    rows = summary["sample_rows"]
    combined = summary["combined_payload_bytes"]
    print(f"measured {rows} real checkpoint payloads: state {summary['state_bytes']['total']} B, "
          f"arena {summary['arena_bytes']['total']} B, combined max {combined['max']} B")
    print("batch_rooms  batched_median_ms  ms_per_row  wal/payload  checkpoint_ms")
    for item in sorted(summary["measurements"], key=lambda value: (value["batch_rooms"], value["repetition"])):
        print(f"{item['batch_rooms']:>11}  {item['batch_latency']['median_ms']:>16.3f}  "
              f"{item['ms_per_row']:>10.3f}  {item['wal_over_payload']:>11.3f}  "
              f"{item['checkpoint_truncate_ms']:>13.3f}")
    print("json:", args.json.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
