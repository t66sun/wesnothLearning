import json
from pathlib import Path
import subprocess
import sys
import unittest

from learning.endgame_score import load_position, score
from tests.v5.helpers import engine


EXAMPLE = Path(__file__).with_name("endgame_example.json.gz")
EXPECTED = dict(position_id="example", scorer_version="material-leader-v1", p_win_side1=0.53565367)


class EndgameScoreTests(unittest.TestCase):
    def test_saved_example(self):
        position = load_position(EXAMPLE)
        core = engine()
        core.restore(json.dumps(position["snapshot"]))
        self.assertEqual(json.loads(core.snapshot()), position["snapshot"])
        for _ in range(2):
            out = subprocess.check_output([sys.executable, "-m", "learning.endgame_score", EXAMPLE])
            self.assertEqual(json.loads(out), EXPECTED)

    def test_referee_strength_and_turn_ignore_future_rng(self):
        position = load_position(EXAMPLE)
        game = position["snapshot"]["game"]
        game["combat_rng"] += 99
        self.assertEqual(score(position), EXPECTED)
        game["current"] = 2
        self.assertLess(score(position)["p_win_side1"], EXPECTED["p_win_side1"])
        before = score(position)["p_win_side1"]
        game["units"][0]["hp"] -= 15
        self.assertLess(score(position)["p_win_side1"], before)
