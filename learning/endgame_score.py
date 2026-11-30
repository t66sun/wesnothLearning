"""Offline probability of side 1 winning a saved Lite duel under Astra play."""
import argparse
import gzip
import json
import math
from pathlib import Path

VERSION = "material-leader-v1"
REWARD_FORMULA = "v5-official-score-scorer-1"


def load_position(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def win_probability(game):
    sides = game["sides"]
    if len(sides) != 2 or sides[0]["team"] == sides[1]["team"] or game["finished"]:
        raise ValueError("expected a nonterminal Lite duel")
    current = game["current"]
    if current not in (1, 2):
        raise ValueError("invalid side to move")
    strength = {side["id"]: 0.25 * max(0, side["gold"]) for side in sides}
    for owner in game["village_owner"]:
        if owner:
            strength[owner] += 4
    for unit in game["units"]:
        if unit["hp"] <= 0:
            continue
        kind = game["rules"]["units"][unit["unit_type"]]
        maximum = (unit["resolved_max_hp"] or kind["hp"]) + unit["feeding_bonus"]
        health = unit["hp"] / maximum
        strength[unit["side"]] += kind["cost"] * (0.3 + 0.7 * health)
        if unit["leader"]:
            strength[unit["side"]] += 60 * health
    strength[current] += 3
    margin = (strength[1] - strength[2]) / 35
    probability = 1 / (1 + math.exp(-abs(margin)))
    return round(probability if margin >= 0 else 1 - probability, 8)


def score(position):
    return dict(position_id=position["position_id"], scorer_version=VERSION,
                p_win_side1=win_probability(position["snapshot"]["game"]))


class DuelScorerFeedback:
    """Referee-owned potential, sampled before side 1's first action of each due round."""

    def __init__(self, learner):
        self.learner = learner
        self.next_round = 10
        self.baseline = self.potential = self.recorded = 0.
        self.deltas = []

    def observe(self, host, turn, side):
        if side == 1 and turn == self.next_round and turn <= 26:
            probability = win_probability(host.snapshot()["game"])
            if self.learner == 2:
                probability = 1 - probability
            if turn == 10:
                self.baseline = probability
            self.potential = .05 * (probability - self.baseline)
            self.next_round += 4

    def record(self, raw):
        raw['scorer'] = self.potential
        if self.potential != self.recorded:
            self.deltas.append(self.potential - self.recorded)
            self.recorded = self.potential


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("position")
    print(json.dumps(score(load_position(parser.parse_args().position))))
