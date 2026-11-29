"""Run the published endgame schedule on the two frozen Astra seats."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path

from .common import read_json, write_json
from .endgame_freeze import advance, digest, restore_host, save
from .endgame_score import load_position
from .teachers import identity


@lru_cache(maxsize=1)
def checked_position(path, state_hash):
    position = load_position(path)
    if digest(position["snapshot"]) != state_hash:
        raise ValueError(f"referee snapshot mismatch: {path}")
    return position


def play(job):
    panel, row, pair = job
    position = checked_position(panel / row["file"], row["referee_sha256"])
    host = restore_host(position, row, pair["combat_seed"])
    current = row["side_to_move"]
    actions = 0
    while True:
        view = advance(host, current)
        actions += 1
        if view["finished"]:
            break
        current = view["current_side"]
    if view["truncated"]:
        winner, reason = None, "turn_limit"
    else:
        winner, = [s["id"] for s in view["sides"] if s["team"] == view["winner"]]
        reason = "victory"
    return dict(pair, winner=winner, status="unresolved" if winner is None else "decided",
                termination_reason=reason, turn=view["turn"], actions=actions)


def run(panel, work, output, workers):
    manifest = read_json(panel / "manifest.json")
    if manifest["players"] != [identity(), identity()]:
        raise ValueError("frozen Astra source mismatch")
    rows = {r["position_id"]: r for r in manifest["positions"]}
    schedule = read_json(panel / "schedule.json")
    predictions = read_json(panel / "predictions.json")
    # Bind restart files to the exact frozen input set.
    work = work / digest([manifest, schedule, predictions])
    work.mkdir(parents=True, exist_ok=True)
    jobs = []
    paths = []
    for i, pair in enumerate(schedule):
        path = work / f"{i:03}.json"
        paths.append(path)
        if not path.exists():
            jobs.append((path, (panel, rows[pair["position_id"]], pair)))
    with ProcessPoolExecutor(workers) as pool:
        from concurrent.futures import as_completed
        futures = {pool.submit(play, job): path for path, job in jobs}
        for future in as_completed(futures):
            write_json(futures[future], future.result())
    results = [read_json(path) for path in paths]
    if any(any(r[k] != v for k, v in pair.items()) for pair, r in zip(schedule, results)):
        raise ValueError("result does not match its scheduled pair")
    save(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    run(args.panel, args.work, args.output, args.workers)
