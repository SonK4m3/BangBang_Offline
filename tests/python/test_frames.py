"""Characterization tests for the Sixcube TCP frame helpers (Phase 3B.0).

These tests pin the *current* behavior of server/sixcube_server.py's framing
helpers. They are characterization tests: they must pass before any fix and must
not be used as evidence that the behavior is ideal.
"""
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import sixcube_server  # noqa: E402  (import after sys.path setup)


class FrameTests(unittest.TestCase):
    def test_frame_layout_round_trip(self):
        frame = sixcube_server._frame(501, b"ab")
        self.assertEqual(frame.hex(), "0a00f501000000006162")
        self.assertEqual(len(frame), 10)
        buffer = bytearray(frame)
        self.assertEqual(sixcube_server._pop_frames(buffer), [frame])
        self.assertEqual(buffer, bytearray())

    def test_empty_payload_frame(self):
        frame = sixcube_server._frame(999, b"")
        self.assertEqual(len(frame), 8)
        buffer = bytearray(frame)
        self.assertEqual(sixcube_server._pop_frames(buffer), [frame])
        self.assertEqual(buffer, bytearray())

    def test_fragmented_frame_waits_for_more_bytes(self):
        frame = sixcube_server._frame(123, b"xyz")
        buffer = bytearray(frame[:5])
        self.assertEqual(sixcube_server._pop_frames(buffer), [])
        self.assertEqual(buffer, bytearray(frame[:5]))
        buffer.extend(frame[5:])
        self.assertEqual(sixcube_server._pop_frames(buffer), [frame])
        self.assertEqual(buffer, bytearray())

    def test_multiple_frames_in_one_buffer(self):
        frames = [sixcube_server._frame(1, b"a"), sixcube_server._frame(2, b"bb")]
        buffer = bytearray(b"".join(frames))
        self.assertEqual(sixcube_server._pop_frames(buffer), frames)
        self.assertEqual(buffer, bytearray())

    def test_policy_probe_is_returned_as_a_frame(self):
        probe = b"<policy-file-request/>\x00"
        buffer = bytearray(probe)
        self.assertEqual(sixcube_server._pop_frames(buffer), [probe])
        self.assertEqual(buffer, bytearray())

    def test_length_below_four_drops_one_byte_per_iteration(self):
        buffer = bytearray(b"\x03\x00\x00\x00")
        self.assertEqual(sixcube_server._pop_frames(buffer), [])
        self.assertEqual(buffer, bytearray(b"\x00\x00\x00"))

    def test_zero_length_prefix_drops_one_byte(self):
        buffer = bytearray(b"\x00\x00\xff\xff")
        self.assertEqual(sixcube_server._pop_frames(buffer), [])
        self.assertEqual(len(buffer), 3)


if __name__ == "__main__":
    unittest.main()
