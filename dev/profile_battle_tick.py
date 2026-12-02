#!/usr/bin/env python3
"""Profile the isolated BattleService worker tick.

This wraps `dev/bench_battle.py` and enables cProfile only for the worker
`_tick` method. It is a profiling aid, not a gate: cProfile inflates absolute
timings and includes lazy imports on the first tick. Use it to rank authority
hot spots, then confirm any change with the normal bench/gates.

Usage:
  runtime\\python\\python.exe -I -B -X utf8 dev\\profile_battle_tick.py --seconds 15
"""
from __future__ import annotations

import argparse
import cProfile
import pstats
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dev"))
sys.path.insert(0, str(ROOT / "server"))

import bench_battle  # noqa: E402
import multiplayer_battle as battle  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--players", type=int, choices=(1, 2, 5, 10), default=10)
    parser.add_argument("--pattern", choices=("idle", "normal", "burst"), default="burst")
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--top", type=int, default=30)
    parser.add_argument("--stats", type=Path,
                        default=ROOT / ".artifacts" / "tick-profile.prof")
    args = parser.parse_args()

    profile = cProfile.Profile()
    original_tick = battle.BattleService._tick

    def profiled_tick(self, match, now):
        profile.enable()
        try:
            return original_tick(self, match, now)
        finally:
            profile.disable()

    battle.BattleService._tick = profiled_tick
    options = SimpleNamespace(players=args.players, pattern=args.pattern,
                              seconds=args.seconds, probes="full", output=None)
    args.stats.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bb-tick-profile-",
                                     dir=str(ROOT / ".artifacts")) as directory:
        report = bench_battle.benchmark(options, Path(directory) / "isolated.sqlite3")
    print(f"status={report['status']} tickHz={report['tickHz']:.2f} "
          f"over20Ms={report['over20Ms']}")
    profile.dump_stats(str(args.stats))
    stats = pstats.Stats(profile)
    print(f"\nProfile: {args.stats}")
    print("\nTop by cumulative time:")
    stats.sort_stats("cumulative").print_stats(args.top)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
