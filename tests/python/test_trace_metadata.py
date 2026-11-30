"""Phase 3C.2 battle timing metadata tests (HB-16 first increment).

Wire protocol is unchanged. The dev-only protocol trace now carries the match
tick and room ID so latency/pacing can be correlated end-to-end without a
versioned wire change.
"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import multiplayer_battle as battle  # noqa: E402


class TraceTimingMetadataTests(unittest.TestCase):
    def setUp(self):
        battle.configure_protocol_trace(True)
        battle.drain_protocol_trace()

    def tearDown(self):
        battle.configure_protocol_trace(False)
        battle.drain_protocol_trace()

    def test_trace_event_carries_match_tick_and_room(self):
        match = SimpleNamespace(ticks=42, room_id=7,
                                state={"battle": {"match_uuid": "match-1"}})
        battle._trace_event(direction="inbound", message_id=501, match=match,
                            profile=3, actor_id=9)
        events = battle.drain_protocol_trace()
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["matchTick"], 42)
        self.assertEqual(event["roomId"], 7)
        self.assertEqual(event["matchId"], "match-1")
        self.assertIn("timestampMs", event)

    def test_trace_event_without_match_keeps_null_metadata(self):
        battle._trace_event(direction="outbound", message_id=1554)
        event = battle.drain_protocol_trace()[0]
        self.assertIsNone(event["matchTick"])
        self.assertIsNone(event["roomId"])


if __name__ == "__main__":
    unittest.main()
