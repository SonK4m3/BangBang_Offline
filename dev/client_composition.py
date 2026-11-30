#!/usr/bin/env python3
"""Client composition guard (Phase 3C.2 / HB-13 first increment).

Records the transport inheritance chain, BattleView size and the two room-control
families from source. `--check` fails when the committed inventory changes, so a
new inheritance layer or a large BattleView growth requires an explicit review
and plan update. This is a guard/planning tool; it does not refactor the client.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "www" / "html5"
INVENTORY = ROOT / "docs" / "knowledge" / "CLIENT_COMPOSITION.json"
LEAF = "M81337Connection"

_CLASS = re.compile(r"(?:export\s+)?class\s+([A-Za-z_$][\w$]*)\s+extends\s+([A-Za-z_$][\w$]*)")
_METHOD = re.compile(r"^  ([A-Za-z_$][\w$]*)\s*\(", re.MULTILINE)


def _chain():
    parents, files = {}, {}
    for path in sorted(CLIENT.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        for name, parent in _CLASS.findall(text):
            parents[name] = parent
            files[name] = path.name
    classes = []
    current = LEAF
    while current in parents:
        classes.append(current)
        if parents[current] not in parents:
            classes.append(parents[current])
            break
        current = parents[current]
    return {"leaf": LEAF, "depth": len(classes), "classes": classes,
            "files": [files.get(name, "") for name in classes]}


def _battle_view():
    path = CLIENT / "battle_view.js"
    text = path.read_text(encoding="utf-8")
    return {
        "path": "www/html5/battle_view.js",
        "lines": len(text.splitlines()),
        "imports": len([line for line in text.splitlines() if line.startswith("import ")]),
        "methods": len(_METHOD.findall(text)),
    }


def _room_families():
    legacy, managed = [], []
    for path in sorted(CLIENT.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        if "room_protocol.js" in text:
            legacy.append(path.name)
        if "m81337_rooms_protocol" in text:
            managed.append(path.name)
    return {"legacy_files": legacy, "managed_files": managed}


def build_report():
    return {
        "schemaVersion": 1,
        "transport_chain": _chain(),
        "battle_view": _battle_view(),
        "dual_room_protocols": _room_families(),
    }


def check_report(report=None):
    report = report or build_report()
    if INVENTORY.exists():
        committed = json.loads(INVENTORY.read_text(encoding="utf-8"))
        if committed != report:
            return ["client composition changed; review the HB-13 plan and run --write"]
    else:
        return ["committed client composition inventory is missing; run --write"]
    chain = report["transport_chain"]
    if chain["depth"] > 9:
        return [f"transport chain depth grew to {chain['depth']} (budget 9)"]
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--print", action="store_true")
    args = parser.parse_args(argv)
    report = build_report()
    if args.print:
        print(json.dumps(report, indent=2, sort_keys=True))
    if args.write:
        INVENTORY.parent.mkdir(parents=True, exist_ok=True)
        INVENTORY.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", INVENTORY.relative_to(ROOT))
        return 0
    if args.print:
        return 0
    errors = check_report(report)
    chain = report["transport_chain"]
    print(f"transport chain: {chain['depth']} classes ({chain['leaf']})")
    print(f"battle_view.js: {report['battle_view']['lines']} lines, "
          f"{report['battle_view']['methods']} methods, {report['battle_view']['imports']} imports")
    if errors:
        print("CLIENT COMPOSITION CHECK FAILED", file=sys.stderr)
        for error in errors:
            print(" -", error, file=sys.stderr)
        return 1
    print("client composition check PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
