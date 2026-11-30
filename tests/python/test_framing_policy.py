"""Phase 3B.2 framing policy parity tests (HB-08).

The native server parser, the HTML5 bridge guard and the browser parser must all
reject invalid Sixcube frame lengths loudly instead of silently resynchronizing.
Canonical frame: u16 length (8..65535), u16 message id, u32 flags, payload.
"""
import struct
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import html5_bridge  # noqa: E402
import sixcube_server  # noqa: E402


class FramingPolicyTests(unittest.TestCase):
    def test_native_rejects_short_length_without_byte_drop(self):
        buffer = bytearray(struct.pack("<H", 7) + b"\x00" * 8)
        before = bytes(buffer)
        with self.assertRaises(ValueError):
            sixcube_server._pop_frames(buffer)
        self.assertEqual(bytes(buffer), before)

    def test_native_accepts_minimum_eight_byte_frame(self):
        frame = sixcube_server._frame(1, b"")
        self.assertEqual(len(frame), 8)
        buffer = bytearray(frame)
        self.assertEqual(sixcube_server._pop_frames(buffer), [frame])
        self.assertEqual(buffer, bytearray())

    def test_native_keeps_partial_frame(self):
        frame = sixcube_server._frame(501, b"ab")
        buffer = bytearray(frame[:5])
        self.assertEqual(sixcube_server._pop_frames(buffer), [])
        self.assertEqual(bytes(buffer), frame[:5])

    def test_bridge_rejects_short_length(self):
        guard = html5_bridge.NativeGuard("GATE", None)
        with self.assertRaises(html5_bridge.WebSocketError):
            guard.feed(struct.pack("<H", 7) + b"\x00" * 6)

    def test_bridge_keeps_partial_frame(self):
        frame = sixcube_server._frame(501, b"ab")
        guard = html5_bridge.NativeGuard("GATE", None)
        self.assertEqual(guard.feed(frame[:5]), [])
        self.assertEqual(bytes(guard.buffer), frame[:5])


if __name__ == "__main__":
    unittest.main()
