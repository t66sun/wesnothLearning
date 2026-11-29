"""Paired horizon experiment: freeze at entry to turns 4 and 8 on the 24 enrolled sources.

Use the archived endgame as a third landmark and the original 32 combat seeds per
source at each stage. Report decided-game hit rate (half credit for a tied call),
equal-position MAE and Spearman, and actual final turn minus snapshot turn.
Prespecified elapsed-round bins are 0–4, 5–9, 10–19 and 20+. All stages use the
existing round-200 rule. Resample whole matched sources within their three maps.
"""
from concurrent.futures import ProcessPoolExecutor
import gzip
from pathlib import Path
import sys

from learning.common import read_json
from learning.endgame_freeze import advance, canonical, digest, save
from learning.endgame_score import load_position, score
from learning.lite_host import LiteHost
from learning.teachers import identity

ORIGINAL = Path("verification/endgame_freeze_20261129")
TURNS = (4, 8)


def capture(job):
    row, output = job
    original = load_position(ORIGINAL / row["file"])["snapshot"]
    spec = dict(original["game"]["spec"], experience_modifier=row["experience_modifier"])
    assert spec["seed"] == row["source_seed"]
    host = LiteHost(spec)
    assert host.adapter.rules_sha256 == row["rules_sha256"]
    side = 1
    landmarks = {}
    while True:
        view = advance(host, side)
        previous, side = side, view["current_side"]
        turn = view["turn"]
        if previous == 2 and side == 1 and turn in TURNS and not view["finished"]:
            snap = host.snapshot()
            pid = f"{row['position_id']}-t{turn:02}"
            position = dict(position_id=pid, snapshot=snap)
            filename = pid + ".json.gz"
            (output / filename).write_bytes(gzip.compress(canonical(position), compresslevel=5, mtime=0))
            new_row = dict(row, position_id=pid, file=filename, reason="start_of_round",
                           turn=turn, side_to_move=side, referee_sha256=digest(snap))
            landmarks[turn] = (new_row, score(position))
        if view["finished"] or turn > row["turn"]:
            matched = False
            break
        if turn == row["turn"]:
            snap = host.snapshot()
            if snap["game"]["revision"] >= original["game"]["revision"]:
                matched = digest(snap) == row["referee_sha256"]
                break
    if set(landmarks) != set(TURNS):
        raise ValueError(f"source {row['source_id']} lacks an earlier landmark")
    return landmarks, dict(source_id=row["source_id"], reproduced_endgame=matched)


def freeze(output):
    output.mkdir(parents=True, exist_ok=False)
    manifest = read_json(ORIGINAL / "manifest.json")
    assert manifest["players"] == [identity(), identity()]
    schedule = read_json(ORIGINAL / "schedule.json")
    with ProcessPoolExecutor(8) as pool:
        captures = list(pool.map(capture, [(row, output) for row in manifest["positions"]]))
    rows, predictions, pairs = [], [], []
    for turn in TURNS:
        for landmarks, _ in captures:
            row, pred = landmarks[turn]
            rows.append(row)
            predictions.append(pred)
        pairs.extend(dict(p, position_id=f"{p['position_id']}-t{turn:02}") for p in schedule)
    assert len({r["referee_sha256"] for r in rows}) == len(predictions) == 48
    save(output / "manifest.json", dict(players=manifest["players"], positions=rows,
         continuation=manifest["continuation"], prefix_checks=[check for _, check in captures],
         selection="First decision of side 1 at turns 4 and 8 of all 24 enrolled source games."))
    save(output / "predictions.json", predictions)
    save(output / "schedule.json", pairs)


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
