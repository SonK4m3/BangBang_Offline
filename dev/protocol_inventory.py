#!/usr/bin/env python3
"""Generate and check the protocol contract inventory (Phase 3B.3 / HB-07).

The inventory is derived from current source, not hand-maintained:
- Python dispatch comparisons (`mid == ...`, `mid in (...)`) in the native
  server and the HTML5 bridge;
- frames emitted by the native server (`_frame(...)`);
- HTML5 bridge role/message allowlists;
- client outbound frame IDs (`encodeFrame(...)`, `frame(...)`) and decoder
  switch labels (`case ...:`) in the tracked protocol modules.

`--check` (default) fails when source-derived IDs differ from the committed
`docs/knowledge/protocol/PROTOCOL_INVENTORY.json`, or when a client combat frame
is not accepted by any bridge role. Code generation is deliberately out of scope.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "docs" / "knowledge" / "protocol" / "PROTOCOL_INVENTORY.json"
SERVER = ROOT / "server"
CLIENT = ROOT / "www" / "html5"
PYTHON_SOURCES = ("server/sixcube_server.py", "server/html5_bridge.py")
CLIENT_SOURCES = (
    "www/html5/combat_protocol.js",
    "www/html5/m81332_economy_protocol.js",
    "www/html5/m81337_rooms_protocol.js",
    "www/html5/m81329_mail_protocol.js",
    "www/html5/m81345_shop_protocol.js",
)


def _int(node):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        value = _int(node.operand)
        return -value if value is not None else None
    return None


def _record(target, message_id, line):
    target.setdefault(str(message_id), []).append(line)


def _dispatch_ids(tree):
    """Map message ID -> sorted source lines for `mid == N` / `mid in (...)`."""
    result = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1:
            continue
        if not isinstance(node.left, ast.Name) or node.left.id not in ("mid", "msg_id", "message_id"):
            continue
        op, right = node.ops[0], node.comparators[0]
        if isinstance(op, ast.Eq):
            value = _int(right)
            if value is not None:
                _record(result, value, node.lineno)
        elif isinstance(op, ast.In):
            for element in getattr(right, "elts", ()):
                value = _int(element)
                if value is not None:
                    _record(result, value, node.lineno)
    for lines in result.values():
        lines.sort()
    return dict(sorted(result.items(), key=lambda item: int(item[0])))


def _emitted_frames(tree):
    result = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "_frame" and node.args):
            value = _int(node.args[0])
            if value is not None:
                _record(result, value, node.lineno)
    for lines in result.values():
        lines.sort()
    return dict(sorted(result.items(), key=lambda item: int(item[0])))


def _bridge_roles(tree):
    env = {}
    assignment = None
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        name = None
        for target in targets:
            if isinstance(target, ast.Name):
                name = target.id
        if name is None or node.value is None:
            continue
        value = _eval_ids(node.value, env)
        if value is not None:
            env[name] = value
        if name == "ALLOWED_MESSAGES" and isinstance(node.value, ast.Dict):
            assignment = node.value
    roles = {}
    if assignment is not None:
        for key, value in zip(assignment.keys, assignment.values):
            role = _int(key)
            if role is None and isinstance(key, ast.Constant) and isinstance(key.value, str):
                ids = _eval_ids(value, env)
                if ids is not None:
                    roles[key.value] = sorted(ids)
    return roles


def _eval_ids(node, env):
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return {node.value}
    if isinstance(node, ast.Name):
        return set(env.get(node.id, ())) or None
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        values = set()
        for element in node.elts:
            value = _eval_ids(element, env)
            if value is None:
                return None
            values |= value
        return values
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "frozenset":
        if not node.args:
            return set()
        return _eval_ids(node.args[0], env)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left, right = _eval_ids(node.left, env), _eval_ids(node.right, env)
        if left is None or right is None:
            return None
        return left | right
    return None


def _python_source(rel):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    if rel.endswith("html5_bridge.py"):
        return {"roles": _bridge_roles(tree), "dispatch": _dispatch_ids(tree)}
    return {"dispatch": _dispatch_ids(tree), "server_emit": _emitted_frames(tree)}


_CONSTANT = re.compile(r"(?:const|let|var)\s+([A-Z][A-Z0-9_]+)\s*=\s*(0x[0-9A-Fa-f]+|\d+)\s*[;,]")
_ENCODE_FRAME = re.compile(r"encodeFrame\(\s*([A-Z][A-Z0-9_]*|\d+)\s*[,)]")
_FRAME_CALL = re.compile(r"(?<![\w.])frame\(\s*(\d+)\s*,")
_CASE = re.compile(r"case\s+(\d+)\s*:")


def _js_source(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    constants = {name: int(value, 0) for name, value in _CONSTANT.findall(text)}
    outbound, inbound = {}, {}

    def add(target, value, line):
        target.setdefault(str(value), []).append(line)

    for match in _ENCODE_FRAME.finditer(text):
        token = match.group(1)
        value = constants.get(token)
        if value is None and token.isdigit():
            value = int(token)
        if value is not None:
            add(outbound, value, text.count("\n", 0, match.start()) + 1)
    for match in _FRAME_CALL.finditer(text):
        add(outbound, int(match.group(1)), text.count("\n", 0, match.start()) + 1)
    for match in _CASE.finditer(text):
        add(inbound, int(match.group(1)), text.count("\n", 0, match.start()) + 1)
    for lines in list(outbound.values()) + list(inbound.values()):
        lines.sort()
    return {
        "client_outbound": dict(sorted(outbound.items(), key=lambda item: int(item[0]))),
        "client_inbound": dict(sorted(inbound.items(), key=lambda item: int(item[0]))),
    }


def build_inventory():
    sources = {}
    for rel in PYTHON_SOURCES:
        sources[rel] = _python_source(rel)
    for rel in CLIENT_SOURCES:
        sources[rel] = _js_source(rel)
    return {"schemaVersion": 1, "sources": sources}


def _ids(record):
    return {int(key) for key in record}


def parity_errors(inventory):
    errors = []
    bridge = inventory["sources"]["server/html5_bridge.py"]
    roles = bridge.get("roles", {})
    if not roles:
        errors.append("bridge allowlist inventory is empty")
        return errors
    allowed = set()
    for ids in roles.values():
        allowed |= set(ids)
    combat = inventory["sources"]["www/html5/combat_protocol.js"]["client_outbound"]
    missing = sorted(_ids(combat) - allowed)
    if missing:
        errors.append("client combat outbound IDs missing from bridge roles: "
                      + ", ".join(str(value) for value in missing))
    server_emit = inventory["sources"]["server/sixcube_server.py"]["server_emit"]
    if not server_emit:
        errors.append("native server emit inventory is empty")
    return errors


def _diff(expected, actual):
    errors = []
    expected_sources = expected.get("sources", {})
    actual_sources = actual.get("sources", {})
    for rel in sorted(set(expected_sources) | set(actual_sources)):
        left = expected_sources.get(rel)
        right = actual_sources.get(rel)
        if left is None:
            errors.append(f"new source in inventory: {rel}")
            continue
        if right is None:
            errors.append(f"source missing from derived inventory: {rel}")
            continue
        if left == right:
            continue
        for section in sorted(set(left) | set(right)):
            left_section, right_section = left.get(section), right.get(section)
            if left_section == right_section:
                continue
            if isinstance(left_section, dict) and isinstance(right_section, dict):
                if section == "roles":
                    for role in sorted(set(left_section) | set(right_section)):
                        left_ids = set(left_section.get(role, ()))
                        right_ids = set(right_section.get(role, ()))
                        if left_ids == right_ids:
                            continue
                        added = sorted(right_ids - left_ids)
                        removed = sorted(left_ids - right_ids)
                        if added:
                            errors.append(f"{rel} [roles:{role}] added IDs: "
                                          + ", ".join(str(value) for value in added))
                        if removed:
                            errors.append(f"{rel} [roles:{role}] removed IDs: "
                                          + ", ".join(str(value) for value in removed))
                    continue
                left_ids, right_ids = set(left_section), set(right_section)
                added = sorted(right_ids - left_ids, key=int)
                removed = sorted(left_ids - right_ids, key=int)
                if added:
                    errors.append(f"{rel} [{section}] added IDs: {', '.join(added)}")
                if removed:
                    errors.append(f"{rel} [{section}] removed IDs: {', '.join(removed)}")
                for key in sorted(left_ids & right_ids, key=int):
                    if left_section[key] != right_section[key]:
                        errors.append(f"{rel} [{section}] line change for ID {key}")
            else:
                errors.append(f"{rel} [{section}] changed")
    return errors


def check_inventory(current=None, committed=None):
    current = current if current is not None else build_inventory()
    if committed is None:
        if not INVENTORY.exists():
            return ["committed inventory is missing: " + str(INVENTORY.relative_to(ROOT))]
        committed = json.loads(INVENTORY.read_text(encoding="utf-8"))
    errors = _diff(committed, current)
    errors.extend(parity_errors(current))
    return errors


def _summary(inventory):
    lines = []
    for rel, sections in inventory["sources"].items():
        for section, values in sections.items():
            if section == "roles":
                text = ", ".join(f"{role}={len(ids)}" for role, ids in sorted(values.items()))
                lines.append(f"{rel} [{section}] {text}")
            else:
                lines.append(f"{rel} [{section}] {len(values)} IDs")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify source against the committed inventory (default)")
    parser.add_argument("--write", action="store_true", help="rewrite the committed inventory from current source")
    parser.add_argument("--print", action="store_true", help="print the derived inventory JSON")
    args = parser.parse_args(argv)
    inventory = build_inventory()
    if args.print:
        print(json.dumps(inventory, indent=2, sort_keys=True))
        if not args.write:
            return 0
    if args.write:
        INVENTORY.parent.mkdir(parents=True, exist_ok=True)
        INVENTORY.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", INVENTORY.relative_to(ROOT))
        return 0
    errors = check_inventory(current=inventory)
    for line in _summary(inventory):
        print(line)
    if errors:
        print("INVENTORY CHECK FAILED", file=sys.stderr)
        for error in errors:
            print(" -", error, file=sys.stderr)
        return 1
    print("inventory check PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
