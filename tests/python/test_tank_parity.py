"""Phase 3C tank registry parity tests (HB-12).

Server SUPPORTED_TANKS, tank_action_classes() keys and the browser
NATIVE_TANK_IDS must agree; a seeded mismatch must be detected.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "dev"))

import tank_parity  # noqa: E402


class TankParityTests(unittest.TestCase):
    def test_registries_agree(self):
        report = tank_parity.build_report()
        self.assertEqual(tank_parity.check_report(report), [])
        self.assertTrue(report["parity"])
        self.assertEqual(set(report["counts"].values()), {91})

    def test_seeded_client_drift_is_detected(self):
        report = copy.deepcopy(tank_parity.build_report())
        report["sources"]["www/html5/m6_control_contract.js:NATIVE_TANK_IDS"].append(99999999)
        report["counts"]["www/html5/m6_control_contract.js:NATIVE_TANK_IDS"] += 1
        report["parity"] = False
        report["missing"]["client_vs_server"] = [99999999]
        errors = tank_parity.check_report(report)
        self.assertTrue(any("client_vs_server" in error for error in errors), errors)

    def test_seeded_count_drift_is_detected(self):
        report = copy.deepcopy(tank_parity.build_report())
        report["parity"] = True
        report["counts"]["server/battle_runtime.py:SUPPORTED_TANKS"] = 90
        errors = tank_parity.check_report(report)
        self.assertTrue(any("90" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
