"""Unit coverage for the optional checkpoint JSON codec (orjson fallback)."""
import json
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import json_codec  # noqa: E402


class JsonCodecTests(unittest.TestCase):
    def test_compact_output_matches_stdlib_semantics(self):
        value = {"z": 1, "a": ["Đ", None, True, 1.5], "nested": {"b": 2}}
        text = json_codec.dumps(value)
        self.assertIsInstance(text, str)
        self.assertEqual(json.loads(text), value)
        self.assertNotIn(", ", text)
        self.assertIn("Đ", text)

    def test_stdlib_fallback_when_orjson_is_unavailable(self):
        previous = json_codec._orjson
        try:
            json_codec._orjson = None
            value = {"a": [1, 2], "b": "Đ"}
            self.assertEqual(json_codec.dumps(value),
                             json.dumps(value, ensure_ascii=False, separators=(",", ":")))
        finally:
            json_codec._orjson = previous

    def test_round_trip_of_checkpoint_like_payload(self):
        value = {"battle": {"serial": 42, "actions": []},
                 "multiplayer_players": [{"object_id": 7, "camp": 1,
                                          "state": {"room": {"camp": 1}, "x": 3.25}}],
                 "flags": [True, False, None]}
        self.assertEqual(json.loads(json_codec.dumps(value)), value)


if __name__ == "__main__":
    unittest.main()
