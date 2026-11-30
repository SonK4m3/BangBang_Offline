"""Phase 3B.3 protocol contract inventory tests (HB-07).

The inventory is derived from source by dev/protocol_inventory.py; these tests
prove the committed inventory matches current source and that a seeded drift is
detected. Code generation is out of scope.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dev"))

import protocol_inventory  # noqa: E402


class ProtocolInventoryTests(unittest.TestCase):
    def test_committed_inventory_matches_current_source(self):
        errors = protocol_inventory.check_inventory()
        self.assertEqual(errors, [])

    def test_seeded_dispatch_drift_is_detected(self):
        current = copy.deepcopy(protocol_inventory.build_inventory())
        dispatch = current["sources"]["server/sixcube_server.py"]["dispatch"]
        dispatch["9001"] = [1]
        errors = protocol_inventory.check_inventory(current=current)
        self.assertTrue(any("9001" in error for error in errors), errors)

    def test_seeded_bridge_role_drift_is_detected(self):
        current = copy.deepcopy(protocol_inventory.build_inventory())
        bridge = current["sources"]["server/html5_bridge.py"]
        bridge["roles"]["GATE"] = bridge["roles"]["GATE"][1:]
        errors = protocol_inventory.check_inventory(current=current)
        self.assertTrue(any("bridge" in error.lower() or "gate" in error.lower()
                            for error in errors), errors)

    def test_client_combat_outbound_is_allowed_by_bridge_gate(self):
        inventory = protocol_inventory.build_inventory()
        role_ids = set(inventory["sources"]["server/html5_bridge.py"]["roles"]["GATE"])
        outbound = {int(key) for key in
                    inventory["sources"]["www/html5/combat_protocol.js"]["client_outbound"]}
        self.assertTrue({501, 503, 510, 514, 613} <= outbound)
        self.assertEqual(outbound - role_ids, set())


if __name__ == "__main__":
    unittest.main()
