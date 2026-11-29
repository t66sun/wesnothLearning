from collections import Counter
import json
from pathlib import Path
import unittest

from learning.endgame_freeze import digest, MAPS, restore_host
from learning.endgame_score import load_position, score


PANEL = Path(__file__).resolve().parents[2] / "verification/endgame_freeze_20261129"


class EndgamePanelTests(unittest.TestCase):
    def test_frozen_inputs_and_seeded_restore(self):
        manifest = json.loads((PANEL / "manifest.json").read_bytes())
        rows = manifest["positions"]
        self.assertEqual(Counter(r["map"] for r in rows), dict.fromkeys(MAPS, 8))
        self.assertEqual(len({r["source_id"] for r in rows}), 24)
        schedule = json.loads((PANEL / "schedule.json").read_bytes())
        ids = {r["position_id"] for r in rows}
        self.assertEqual(len(ids), 24)
        self.assertEqual(Counter(r["position_id"] for r in schedule), dict.fromkeys(ids, 32))
        self.assertEqual(len({r["combat_seed"] for r in schedule}), 768)
        predictions = []
        for row in rows:
            position = load_position(PANEL / row["file"])
            self.assertEqual(position["position_id"], row["position_id"])
            self.assertEqual(digest(position["snapshot"]), row["referee_sha256"])
            predictions.append(score(position))
        self.assertEqual(predictions, json.loads((PANEL / "predictions.json").read_bytes()))
        row = rows[0]
        position = load_position(PANEL / row["file"])
        snapshot = position["snapshot"]
        for entry in schedule[:2]:
            seed = entry["combat_seed"]
            restored = restore_host(position, row, seed).snapshot()
            self.assertEqual(restored["game"]["combat_rng"], seed)
            restored["game"]["combat_rng"] = snapshot["game"]["combat_rng"]
            self.assertEqual(restored, snapshot)
