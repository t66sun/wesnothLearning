"""Freeze an evaluation-only panel from independent Astra duel prefixes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random

from .endgame_score import load_position, score
from .lite_host import LiteHost, teacher_candidate
from .lite_policy import game_spec
from .maps import frozen_map
from .rules_catalog import load, provenance, resolve_dir
from .schedule import scenario_factions
from .teachers import identity

MAPS = ("hamlets", "caves_of_the_basilisk", "ruined_passage")
CAP = 200
SELECTION = ("For slot k=0..7 on each map, observe Astra actions from turn 6. "
             "Freeze at the first nonterminal post-action view showing side 1 (even k) "
             "or 2 (odd k) leader at or below [40,40,55,55,70,70,85,85][k]% HP, "
             "or the first nonterminal view on turn 24. If victory comes first, "
             "advance to the slot's next disjoint source seed. Stop the source at selection.")
CONTINUATION = ("Play both frozen Astra seats through natural victory, including rounds beyond 30. "
                "Record a surviving game after round 200 as unresolved, without adjudication. "
                "Resume interrupted work from the identical position and seed. "
                "Keep a persistently interrupted pair as unresolved with its reason.")


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def advance(host, side):
    decision = host.decision(side, score_only_astra=True)
    result = host.execute(teacher_candidate(decision["teacher_action"]), score_only_astra=True)
    if not result["committed"]:
        raise RuntimeError("uncommitted Astra action")
    return result["view"]


def collect(args):
    root, map_index, slot = args
    name = MAPS[map_index]
    board, map_hash = frozen_map(name)
    directory = resolve_dir()
    rules, rule_hash = provenance(load(directory), directory)
    index = map_index * 8 + slot
    factions = scenario_factions(index, 2)
    if slot % 2:
        factions.reverse()
    pct = (40, 55, 70, 85)[slot // 2]
    focus = 1 + slot % 2
    attempt = 0
    while True:
        seed = 383000000 + 24 * attempt + index
        spec = game_spec(dict(factions=factions, seed=seed, map_override=board,
                              allow_approximate=True, max_turns=CAP), rules)
        host = LiteHost(spec)
        side = 1
        while True:
            view = advance(host, side)
            if view["finished"]:
                break
            side = view["current_side"]
            if view["turn"] < 6:
                continue
            wounded = False
            for unit in view["units"]:
                if unit["side"] == focus and unit["leader"]:
                    maximum = unit["resolved_max_hp"] or rules["units"][unit["unit_type"]]["hp"]
                    wounded = 100 * unit["hp"] <= pct * (maximum + unit["feeding_bonus"])
            if wounded or view["turn"] >= 24:
                snap = host.snapshot()
                pid = f"{name}-{slot+1:02}"
                path = f"{pid}.json.gz"
                position = dict(position_id=pid, snapshot=snap)
                raw = canonical(position)
                (root / path).write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
                return dict(position_id=pid, file=path, referee_sha256=digest(snap),
                            source_id=f"astra-prefix-{seed}", source_seed=seed,
                            prior_ineligible_starts=attempt, factions=factions, map=name,
                            map_sha256=map_hash, rules_sha256=rule_hash,
                            experience_modifier=spec["experience_modifier"], turn=view["turn"],
                            side_to_move=side, reason="leader_hp" if wounded else "turn_24")
        attempt += 1


def restore_host(position, row, seed):
    snap = position["snapshot"]
    spec = dict(snap["game"]["spec"], experience_modifier=row["experience_modifier"])
    host = LiteHost(spec)
    if host.adapter.rules_sha256 != row["rules_sha256"]:
        raise ValueError("frozen rule identity mismatch")
    host.restore(dict(snap, game=dict(snap["game"], combat_rng=seed)))
    return host


def freeze(root, workers):
    root.mkdir(parents=True, exist_ok=False)
    jobs = [(root, m, k) for m in range(len(MAPS)) for k in range(8)]
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(collect, jobs))
    seeds = iter(random.Random(383386).sample(range(1, 2**32), 768))
    schedule = [dict(position_id=row["position_id"], combat_seed=next(seeds))
                for row in rows for _ in range(32)]
    predictions = []
    for row in rows:
        position = load_position(root / row["file"])
        predictions.append(score(position))
    position = load_position(root / rows[0]["file"])
    check = []
    for entry in schedule[:2]:
        seed = entry["combat_seed"]
        restored = restore_host(position, rows[0], seed).snapshot()
        if restored["game"]["combat_rng"] != seed:
            raise ValueError("combat seed did not restore")
        restored["game"]["combat_rng"] = position["snapshot"]["game"]["combat_rng"]
        if restored != position["snapshot"]:
            raise ValueError("restore changed the referee state or Astra memory")
        check.append(dict(combat_seed=seed, normalized_sha256=digest(restored)))
    if len({r["referee_sha256"] for r in rows}) != 24 or len({r["source_id"] for r in rows}) != 24:
        raise ValueError("duplicate position or source")
    save(root / "manifest.json", dict(usage="Evaluation only, including all source games",
         selection=SELECTION, continuation=CONTINUATION, players=[identity(), identity()],
         engine=restored["engine_id"], combat=restored["combat_version"], rng=restored["rng_version"],
         restore_check=check, positions=rows))
    save(root / "schedule.json", schedule)
    save(root / "predictions.json", predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    freeze(args.output, args.workers)
