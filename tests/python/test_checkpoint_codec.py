"""Characterization tests for the data-only arena checkpoint codec (Phase 3B.0).

Only the codec is exercised; no BattleArena is constructed and no live save is
read. The tests pin current accept/reject behavior so later checkpoint changes can
show a byte-compatible diff.
"""
import json
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / "server"
sys.path.insert(0, str(SERVER))

import battle_persistence  # noqa: E402


class CheckpointCodecTests(unittest.TestCase):
    def test_checkpoint_version_is_one(self):
        self.assertEqual(battle_persistence.VERSION, 1)

    def test_decode_requires_a_graph_root(self):
        with self.assertRaises(KeyError):
            battle_persistence.decode("{}")

    def test_decode_rejects_invalid_json(self):
        with self.assertRaises(json.JSONDecodeError):
            battle_persistence.decode("not json")

    def test_supported_graph_round_trips(self):
        original = {
            "version": battle_persistence.VERSION,
            "numbers": [1, 2.5, -3],
            "nested": {"flag": True, "missing": None, "text": "x"},
        }
        encoded = battle_persistence.encode(original)
        self.assertEqual(battle_persistence.decode(encoded), original)

    def test_decode_does_not_validate_version_itself(self):
        # restore_arena is the version gate; decode merely decodes the graph.
        decoded = battle_persistence.decode(battle_persistence.encode({"version": 2}))
        self.assertEqual(decoded, {"version": 2})

    def test_encode_rejects_unsupported_python_objects(self):
        with self.assertRaises(TypeError):
            battle_persistence.encode({"bad": object()})


if __name__ == "__main__":
    unittest.main()
