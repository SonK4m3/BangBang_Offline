"""Characterization tests for combat packet builders (Phase 3B.0).

Locks the current wire bytes produced by server/combat_protocol.py so future
combat changes can show an exact before/after diff. Golden values are the current
output, not a claim that the layout is ideal.
"""
import struct
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import combat_protocol  # noqa: E402


class CombatProtocolTests(unittest.TestCase):
    def test_move_event_golden_bytes(self):
        payload = combat_protocol.move_event((100, 200), 8, 0, owner=1)
        self.assertEqual(payload.hex(), "010000006400c80008000800")
        self.assertEqual(len(payload), 12)
        self.assertEqual(struct.unpack("<IhhhBB", payload), (1, 100, 200, 8, 8, 0))

    def test_stop_move_layout(self):
        msg_id, payload = combat_protocol.stop_move(354554, 1, (516, 372))
        self.assertEqual(msg_id, 1554)
        self.assertEqual(len(payload), 12)
        self.assertEqual(struct.unpack("<IIhh", payload), (354554, 1, 516, 372))

    def test_empty_scene_body_has_ten_zero_counts(self):
        msg_id, body = combat_protocol.scene()
        self.assertEqual(msg_id, 1564)
        self.assertEqual(body, b"\x00" * 20)

    def test_scene_with_one_move_vector(self):
        move = struct.pack("<IhhhBB", 1, 100, 200, 8, 8, 0)
        msg_id, body = combat_protocol.scene(moves=(move,))
        self.assertEqual(msg_id, 1564)
        self.assertEqual(len(body), 32)
        count, = struct.unpack_from("<H", body, 0)
        self.assertEqual(count, 1)
        self.assertEqual(body[2:14], move)

    def test_immediate_positions_converts_stop_into_1554(self):
        stop_move = struct.pack("<IhhhBB", 1, 100, 200, 0, 8, 5)
        _, body = combat_protocol.scene(moves=(stop_move,))
        result = combat_protocol.immediate_positions([(1564, body)], 354554)
        self.assertEqual([msg_id for msg_id, _ in result], [1554])
        self.assertEqual(struct.unpack("<IIhh", result[0][1]), (354554, 1, 100, 200))

    def test_immediate_positions_keeps_walks_and_splits_stops(self):
        walk = struct.pack("<IhhhBB", 1, 100, 200, 8, 8, 0)
        stop = struct.pack("<IhhhBB", 2, 300, 400, 0, 8, 5)
        _, body = combat_protocol.scene(moves=(walk, stop))
        result = combat_protocol.immediate_positions([(1564, body)], 354554)
        self.assertEqual([msg_id for msg_id, _ in result], [1564, 1554])
        walk_count, = struct.unpack_from("<H", result[0][1], 0)
        self.assertEqual(walk_count, 1)


if __name__ == "__main__":
    unittest.main()
