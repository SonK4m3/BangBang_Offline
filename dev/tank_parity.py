#!/usr/bin/env python3
"""Check parity of the three tank registries (Phase 3C / HB-12).

Registries:
- server/battle_runtime.py: SUPPORTED_TANKS and tank_action_classes() keys;
- www/html5/m6_control_contract.js: NATIVE_TANK_IDS (inherited list + additions).

`--check` fails when the sets differ; `--write` updates the committed JSON
inventory. This is a parity guard, not a registry unification refactor.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "server"
INVENTORY = ROOT / "docs" / "knowledge" / "gameplay" / "TANK_REGISTRY.json"
CLIENT = ROOT / "www" / "html5" / "m6_control_contract.js"


def _client_ids():
    text = CLIENT.read_text(encoding="utf-8")
    inherited = re.search(r"INHERITED_NATIVE_TANK_IDS\s*=\s*Object\.freeze\(\[([^\]]+)\]\)", text)
    if not inherited:
        raise ValueError("INHERITED_NATIVE_TANK_IDS not found")
    ids = {int(value) for value in re.findall(r"\d+", inherited.group(1))}
    additions = re.search(r"NATIVE_TANK_IDS\s*=\s*Object\.freeze\(\[\.\.\.INHERITED_NATIVE_TANK_IDS\s*,\s*([^\]]+)\]", text)
    if not additions:
        raise ValueError("NATIVE_TANK_IDS additions not found")
    ids |= {int(value) for value in re.findall(r"\d+", additions.group(1))}
    return ids


def build_report():
    sys.path.insert(0, str(SERVER))
    import battle_runtime  # noqa: E402
    supported = {int(value) for value in battle_runtime.SUPPORTED_TANKS}
    actions = {int(value) for value in battle_runtime.tank_action_classes()}
    client = _client_ids()
    sources = {
        "server/battle_runtime.py:SUPPORTED_TANKS": sorted(supported),
        "server/battle_runtime.py:tank_action_classes": sorted(actions),
        "www/html5/m6_control_contract.js:NATIVE_TANK_IDS": sorted(client),
    }
    union = supported | actions | client
    return {
        "schemaVersion": 1,
        "counts": {name: len(values) for name, values in sources.items()},
        "sources": sources,
        "parity": supported == actions == client,
        "missing": {
            "action_classes_vs_supported": sorted(supported - actions),
            "supported_vs_action_classes": sorted(actions - supported),
            "client_vs_server": sorted(union - supported - actions),
            "server_vs_client": sorted(supported - client),
        },
    }


def check_report(report=None):
    report = report or build_report()
    errors = []
    if not report["parity"]:
        for key, values in report["missing"].items():
            if values:
                errors.append(f"{key}: {', '.join(str(value) for value in values)}")
    expected = 91
    for name, count in report["counts"].items():
        if count != expected:
            errors.append(f"{name} has {count} tank IDs; expected {expected}")
    return errors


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
    for name, count in report["counts"].items():
        print(f"{name}: {count} IDs")
    if errors:
        print("TANK PARITY CHECK FAILED", file=sys.stderr)
        for error in errors:
            print(" -", error, file=sys.stderr)
        return 1
    print("tank parity check PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
