"""Phase 3B.2 lifecycle-constant coverage (HB-14 slice).

The browser-level disconnect/reconnect scenario is not automated in 3B.2 (host
load made the two-client browser runner flaky and a socket-level reconnect hook
does not exist yet); this file pins the documented server-side grace/timeout
constants so the scenario work and docs cannot drift apart.
"""
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import multiplayer_battle as battle  # noqa: E402
import multiplayer_rooms as rooms  # noqa: E402
import sixcube_server  # noqa: E402


class LifecycleConstantTests(unittest.TestCase):
    def test_documented_grace_and_timeout_values(self):
        self.assertEqual(rooms.RECONNECT_SECONDS, 120)
        self.assertEqual(battle.DISCONNECT_GRACE, 120.0)
        self.assertEqual(battle.LOADING_TIMEOUT, 20.0)
        self.assertEqual(battle.COMMAND_TIMEOUT_SECONDS, 30.0)
        self.assertEqual(battle.FAILED_MATCH_RETIRE_SECONDS, 30.0)
        self.assertEqual(sixcube_server.DRAIN_DEADLINE_SECONDS, 25.0)
        self.assertLess(battle.LOADING_TIMEOUT, battle.DISCONNECT_GRACE)
        self.assertLess(battle.COMMAND_TIMEOUT_SECONDS, battle.DISCONNECT_GRACE)
        self.assertLessEqual(sixcube_server.DRAIN_DEADLINE_SECONDS, 25.0)

    def test_hub_defaults_to_same_reconnect_grace(self):
        hub = rooms.RoomHub()
        self.assertEqual(hub.reconnect_grace, float(rooms.RECONNECT_SECONDS))


if __name__ == "__main__":
    unittest.main()
