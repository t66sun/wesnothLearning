"""Regenerate position-level calibration error, stratified rank interval and scatter."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def position_table(manifest, predictions, schedule, results):
    positions = manifest["positions"]
    ids = {r["position_id"] for r in positions}
    by_id = {r["position_id"]: r["p_win_side1"] for r in predictions}
    if len(ids) != len(positions) or ids != by_id.keys() or len(predictions) != len(ids):
        raise ValueError("position and prediction IDs differ")
    def pairs(rows):
        return Counter((r["position_id"], r["combat_seed"]) for r in rows)
    expected = pairs(schedule)
    if (pairs(results) != expected or any(n != 1 for n in expected.values()) or
            Counter(r["position_id"] for r in schedule) != dict.fromkeys(ids, 32)):
        raise ValueError("expected all 32 distinct scheduled pairs per position exactly once")
    counts = defaultdict(Counter)
    for row in results:
        winner = row["winner"]
        if ((winner not in (None, 1, 2)) or
                row["status"] != ("unresolved" if winner is None else "decided") or
                not row["termination_reason"]):
            raise ValueError("invalid game outcome")
        counts[row["position_id"]][winner] += 1
    table = []
    for r in positions:
        pid = r["position_id"]
        wins, losses, unresolved = (counts[pid][side] for side in (1, 2, None))
        decisive = wins + losses
        table.append(dict(position_id=pid, map=r["map"], predicted=by_id[pid],
                          wins1=wins, wins2=losses, unresolved=unresolved,
                          decisive_rate1=wins / decisive if decisive else None,
                          decisive_rate2=losses / decisive if decisive else None,
                          all_starts_range1=[wins / 32, (wins + unresolved) / 32]))
    return table


def ranks(values):
    # Average ranks in each tie group (the additive rank origin cancels).
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    return (np.cumsum(counts) - (counts + 1) / 2)[inverse]


def spearman(p, q):
    if len(p) < 2:
        return None
    a, b = ranks(p), ranks(q)
    a -= a.mean()
    b -= b.mean()
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.clip((a @ b) / norm, -1, 1)) if norm else None


def metrics(table, repetitions=10000, seed=386):
    p = np.array([r["predicted"] for r in table])
    q = np.array([r["decisive_rate1"] for r in table], dtype=float)
    valid = np.isfinite(q)
    groups = defaultdict(list)
    for i, row in enumerate(table):
        groups[row["map"]].append(i)
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(repetitions):
        indices = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups.values()])
        indices = indices[valid[indices]]
        estimate = spearman(p[indices], q[indices])
        if estimate is not None:
            estimates.append(estimate)
    return dict(positions_estimated=int(valid.sum()), spearman=spearman(p[valid], q[valid]),
                stratified_95=np.percentile(estimates, [2.5, 97.5]).tolist() if estimates else None,
                mae=float(np.mean(np.abs(p[valid] - q[valid]))) if valid.any() else None,
                bootstrap_seed=seed, bootstrap_replicates=repetitions,
                undefined_replicates=repetitions-len(estimates))


def scatter(table, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.8, 5.8), layout="constrained")
    ax.plot([0, 1], [0, 1], color="0.55", linestyle="--", linewidth=1)
    for name, marker in zip(dict.fromkeys(r["map"] for r in table), ("o", "s", "^")):
        rows = [r for r in table if r["map"] == name and r["decisive_rate1"] is not None]
        ax.scatter([r["predicted"] for r in rows], [r["decisive_rate1"] for r in rows],
                   label=name.replace("_", " ").title(), marker=marker, s=46,
                   edgecolors="white", linewidths=.6, zorder=3)
    ax.set(xlim=(-.03, 1.03), ylim=(-.03, 1.03), aspect="equal",
           xlabel="Predicted side-1 win probability",
           ylabel="Observed side-1 win rate among decided games", title="Astra duel endgames")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.15), ncol=3, fontsize=8, frameon=False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    table = position_table(read(args.panel / "manifest.json"), read(args.panel / "predictions.json"),
                           read(args.panel / "schedule.json"), read(args.results))
    summary = metrics(table)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "metrics.json").write_text(json.dumps(dict(summary, positions=table),
                                                         indent=2) + "\n", encoding="utf-8")
    scatter(table, args.output / "scatter.png")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
