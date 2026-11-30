"""Phase 3B.2 worker resilience tests (HB-04).

No worker thread or database is started: the tests exercise the bounded call
contract, cancellation marker, queue-full behavior and failed-match retire bound.
"""
import queue
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import multiplayer_battle as battle  # noqa: E402


class WorkerResilienceTests(unittest.TestCase):
    def setUp(self):
        self.service = battle.BattleService()
        self.service._ensure = lambda: None

    def test_call_times_out_and_marks_command_cancelled(self):
        with mock.patch.object(battle, "COMMAND_TIMEOUT_SECONDS", 0.05):
            with self.assertRaises(ValueError):
                self.service._call("noop")
        command = self.service._commands.get_nowait()
        self.assertEqual(command[0], "noop")
        self.assertTrue(command[4].is_set())

    def test_execute_skips_cancelled_command(self):
        executed = []
        self.service._noop = lambda: executed.append(1)
        done, result, cancelled = threading.Event(), [], threading.Event()
        cancelled.set()
        self.service._execute(("noop", (), done, result, cancelled))
        self.assertEqual(executed, [])
        self.assertTrue(done.is_set())
        self.assertFalse(result[0][0])

    def test_execute_runs_command_without_cancel(self):
        executed = []
        self.service._noop = lambda: executed.append(1)
        done, result = threading.Event(), []
        self.service._execute(("noop", (), done, result))
        self.assertEqual(executed, [1])
        self.assertTrue(done.is_set())
        self.assertEqual(result[0], (True, None))

    def test_submit_input_reports_queue_full(self):
        for _ in range(self.service._commands.maxsize):
            self.service._commands.put_nowait(("noop", (), None, None))
        self.assertFalse(self.service.submit_input(1, 501, b"\x00" * 9))

    def test_failed_match_expiry_boundary(self):
        match = SimpleNamespace(error="storage failed", error_since=100.0)
        deadline = 100.0 + battle.FAILED_MATCH_RETIRE_SECONDS
        self.assertFalse(battle.failed_match_expired(match, deadline - 0.01))
        self.assertTrue(battle.failed_match_expired(match, deadline))
        match.error = ""
        self.assertFalse(battle.failed_match_expired(match, deadline + 1))
        match.error = "x"
        match.error_since = 0.0
        self.assertFalse(battle.failed_match_expired(match, deadline + 1))


if __name__ == "__main__":
    unittest.main()
