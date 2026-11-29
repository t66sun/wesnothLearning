"""Recount the paired turn-4, turn-8 and endgame forecast experiment."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

from learning.endgame_metrics import metrics, position_table, read
from .freeze import ORIGINAL

ROOT = Path(__file__).parent
OLD = Path("verification/endgame_validation_20261129")
BINS = ("0-4", "5-9", "10-19", "20+")


def distance_bin(distance):
    if distance < 0:
        raise ValueError("victory predates forecast")
    return BINS[sum(distance >= lower for lower in (5, 10, 20))]


def credit(p, winner):
    if p == .5:
        return .5
    return float((p > .5) == (winner == 1))


def analyze_panel(panel, raw, late=False):
    manifest, predictions, schedule = [read(panel / (name + ".json"))
                                       for name in ("manifest", "predictions", "schedule")]
    table = position_table(manifest, predictions, schedule, raw)
    states = {r["position_id"]: r for r in manifest["positions"]}
    games = defaultdict(list)
    by_stage = defaultdict(list)
    buckets = {stage: {b: [] for b in BINS} for stage in ("turn4", "turn8", "endgame")}
    for game in raw:
        games[game["position_id"]].append(game)
    for row in table:
        state = states[row["position_id"]]
        p = row["predicted"]
        stage = "endgame" if late else f"turn{state['turn']}"
        hits, distances = [], []
        for g in games[row["position_id"]]:
            if g["winner"] is None:
                continue
            d = g["turn"] - state["turn"]
            h = credit(p, g["winner"])
            distances.append(d)
            hits.append(h)
            buckets[stage][distance_bin(d)].append((h, int(g["winner"] == 2)))
        by_stage[stage].append(dict(row, source_id=state["source_id"], turn=state["turn"],
                                    hit_rate=float(np.mean(hits)) if hits else None,
                                    distances=distances))
    return by_stage, buckets


def summarize(rows, buckets):
    summary = metrics(rows)
    distances = [d for r in rows for d in r["distances"]]
    valid = [r for r in rows if r["hit_rate"] is not None]
    sources_per_bin = {b: sum(any(distance_bin(d) == b for d in row["distances"])
                              for row in rows) for b in BINS}
    summary.update(decided=len(distances), unresolved=sum(r["unresolved"] for r in rows),
                   side1_wins=sum(r["wins1"] for r in rows), side2_wins=sum(r["wins2"] for r in rows),
                   hit_rate=float(np.mean([r["hit_rate"] for r in valid])),
                   always_side2=float(np.mean([r["decisive_rate2"] for r in valid])),
                   remaining_quartiles=np.percentile(distances, [25, 50, 75]).tolist(),
                   distance_bins={k: dict(decided=len(v), sources=sources_per_bin[k], hit_rate=sum(h for h,_ in v)/len(v),
                                          always_side2=sum(s for _,s in v)/len(v)) if v else
                                       dict(decided=0, sources=0, hit_rate=None, always_side2=None)
                                  for k,v in buckets.items()})
    return summary


def paired_contrasts(stages):
    # Reuse each map's sampled source IDs for every stage within each replicate.
    by_source = {k: {r["source_id"]: r for r in v} for k,v in stages.items()}
    sources = sorted(by_source["endgame"])
    if any(set(sources) != set(rows) for rows in by_source.values()):
        raise ValueError("unmatched source IDs")
    strata = defaultdict(list)
    for i, s in enumerate(sources):
        strata[by_source["endgame"][s]["map"]].append(i)
    assert sorted(map(len, strata.values())) == [8, 8, 8]
    rng = np.random.default_rng(386)
    indices = np.concatenate([rng.choice(g, (10000, len(g)), replace=True)
                              for g in strata.values()], axis=1)
    contrasts = {}
    for later, earlier in (("endgame", "turn8"), ("turn8", "turn4")):
        changes = []
        for s in sources:
            a, b = by_source[later][s], by_source[earlier][s]
            if a["hit_rate"] is None or b["hit_rate"] is None:
                raise ValueError(f"undefined paired rate: {s}")
            changes.append([a["hit_rate"] - b["hit_rate"],
                            abs(a["predicted"] - a["decisive_rate1"])
                            - abs(b["predicted"] - b["decisive_rate1"])])
        draws = np.asarray(changes)[indices].mean(axis=1)
        contrasts[later+" minus "+earlier] = {
            label: dict(difference=float(np.mean(changes, axis=0)[i]),
                        interval=np.percentile(draws[:, i], [2.5, 97.5]).tolist())
            for i,label in enumerate(("hit_rate", "mae"))}
    return contrasts


def recount(early_results):
    raw = read(early_results)
    early, early_bins = analyze_panel(ROOT / "early", raw)
    late, late_bins = analyze_panel(ORIGINAL, read(OLD / "results.json"), True)
    stages = dict(early, **late)
    summary = {k: summarize(rows, (late_bins if k == "endgame" else early_bins)[k])
               for k,rows in stages.items()}
    for k in ("mae", "spearman", "stratified_95"):
        assert np.allclose(summary["endgame"][k], read(OLD / "metrics.json")[k])
    result = dict(stages=summary, paired=paired_contrasts(stages),
                  unresolved=[r for r in raw+read(OLD / "results.json") if r["winner"] is None],
                  positions={s:[{k:v for k,v in row.items() if k != "distances"} for row in rows]
                             for s,rows in stages.items()})
    return result


if __name__ == "__main__":
    print(json.dumps(recount(Path(sys.argv[1])), indent=2))
