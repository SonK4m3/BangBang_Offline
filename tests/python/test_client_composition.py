"""Phase 3C.2 client composition guard tests (HB-13, first increment)."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dev"))

import client_composition  # noqa: E402


class ClientCompositionTests(unittest.TestCase):
    def test_committed_inventory_matches_source(self):
        self.assertEqual(client_composition.check_report(), [])

    def test_chain_and_battle_view_are_tracked(self):
        report = client_composition.build_report()
        self.assertGreaterEqual(report["transport_chain"]["depth"], 8)
        self.assertEqual(report["transport_chain"]["leaf"], "M81337Connection")
        self.assertGreaterEqual(report["battle_view"]["lines"], 1000)
        self.assertGreaterEqual(report["battle_view"]["methods"], 25)
        self.assertTrue(report["dual_room_protocols"]["legacy_files"])
        self.assertTrue(report["dual_room_protocols"]["managed_files"])

    def test_seeded_chain_growth_is_detected(self):
        report = copy.deepcopy(client_composition.build_report())
        report["transport_chain"]["depth"] += 1
        self.assertTrue(client_composition.check_report(report))

    def test_committed_json_is_parseable(self):
        path = ROOT / "docs" / "knowledge" / "CLIENT_COMPOSITION.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("transport_chain", data)


if __name__ == "__main__":
    unittest.main()
