"""Offline probability of side 1 winning a saved Lite duel under Astra play."""
import argparse
import gzip
import json
import math
from pathlib import Path

VERSION = "material-leader-v1"


def load_position(path):
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def score(position):
    game = position["snapshot"]["game"]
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
    return dict(position_id=position["position_id"], scorer_version=VERSION,
                p_win_side1=round(probability if margin >= 0 else 1 - probability, 8))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("position")
    print(json.dumps(score(load_position(parser.parse_args().position))))
