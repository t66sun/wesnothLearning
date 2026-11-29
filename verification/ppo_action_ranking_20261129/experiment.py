"""Freeze and test one public top-two disagreement rule on the #355 archive."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256 as digest
import math
import multiprocessing
from pathlib import Path
import sys
import time

VERIFY = Path(__file__).resolve().parents[1]
for name in ('ppo_diag_capture_20261115', 'ppo_mode_interaction_20261115', 'ppo_action_headroom_20261115'):
    sys.path.insert(0, str(VERIFY / name))

import torch
from actions import logits_for
from learning.common import read_json, sha256
from learning.data import read_shards
from learning.tasks import TASK_ID
from opportunities import model
from proof import archive_history, archive_rows, fingerprint, history_digest, public_intent, run_worker
from review import verify_capture
from verification.duel_ppo_comparison_20261106.audit import write_new

CAPTURE = Path('/home/tongshu/acceptance/ppo-diagnosis-20261115-Z8O0k3/capture')
OLD = VERIFY / 'ppo_action_headroom_20261115/retained-launch.json'


def signal(row, ppo, bc):
    order = sorted(range(len(ppo)), key=lambda i: -float(ppo[i]))
    first = order[0]
    candidates = row['candidates']
    original = public_intent(candidates[first])
    second = next((i for i in order[1:] if public_intent(candidates[i]) != original), None)
    if second is None:
        return None
    margin = float(ppo[first] - ppo[second])
    if not (0 < margin <= math.log(2) and bc[second] > bc[first]):
        return None
    probabilities = ppo.softmax(-1)
    return dict(first=first, second=second, first_intent=original, second_intent=public_intent(candidates[second]),
                first_probability=float(probabilities[first]), second_probability=float(probabilities[second]),
                bc_second_minus_first=float(bc[second] - bc[first]))


def census(job, learner, anchor):
    rows = read_shards([job['shard']], format_name='duel', expected_task=TASK_ID)
    indices = list(range(7, min(192, len(rows)), 8))
    probes = [rows[i] for i in indices]
    hits = []
    for cut, row, policy, bc in zip(indices, probes, logits_for(learner, probes), logits_for(anchor, probes), strict=True):
        assert abs(float(policy.log_softmax(-1)[row['choice']]) - row['log_probability']) <= 1e-5
        pair = signal(row, policy, bc)
        if pair is not None:
            hits.append(dict(boundary=cut, **pair))
    return dict(role=job['meta']['role'], probes=len(indices), signals=len(hits)), next(iter(hits), None)


def freeze(output, commit):
    assert sha256(OLD) == '868aaea15d6a97381d9112a29e3acaaae9a828afc38fb26ffef230175a602403'
    old_ids = {r['game_id'] for r in read_json(OLD)['cases']}
    manifest, jobs, _, _, capture = verify_capture(CAPTURE)
    models = {k: model(v) for k, v in manifest['roles'].items()}
    candidates = defaultdict(list)
    counts = {}
    registry = {j['id']: j for j in jobs}
    for gid, job in registry.items():
        role = job['meta']['role']
        if role == 'bc' or gid in old_ids:
            continue
        counts[gid], case = census(job, models[role], models['bc'])
        if case is not None:
            candidates[role].append((gid, case))
    assert len(counts) == 55 and len(old_ids) == 17
    cases = []
    for role, group in sorted(candidates.items()):
        ranked = sorted(group, key=lambda item: digest(('376:' + item[0]).encode()).digest())
        for gid, pair in ranked[:8]:
            job = registry[gid]
            rows = archive_rows(job)
            cut = pair['boundary']
            row = rows[cut]
            for name in ('first', 'second'):
                assert public_intent(row['candidates'][pair[name]]) == pair[name + '_intent']
            cases.append(dict(game_id=gid, role=role, layout=job['meta']['map'], side=row['side'],
                              decision=row['decision'], turn=row['turn'], original_choice=row['choice'],
                              public_sha256=fingerprint(row), history_sha256=history_digest(*archive_history(rows[:cut])),
                              **pair))
    output.mkdir()
    write_new(output / 'launch.json', dict(capture=capture, runtime=manifest['runtime'], roles=manifest['roles'],
              census=counts, cases=cases, source_commit=commit, archive_sha256=sha256(output.parent / 'source.tar'),
              workers=4, seconds=1800, max_triples=48, optimizer_updates=0))
    print(sha256(output / 'launch.json'), len(cases), Counter(c['role'] for c in cases), flush=True)


def run(output, expected):
    launch = output / 'launch.json'
    assert sha256(launch) == expected
    plan = read_json(launch)
    manifest, jobs, replies, _, capture = verify_capture(CAPTURE)
    assert capture == plan['capture'] and manifest['runtime'] == plan['runtime']
    registry = {j['id']: j for j in jobs}
    start = time.time()
    write_new(output / 'start.json', dict(launch_sha256=expected, start=start))
    results = {}
    with ProcessPoolExecutor(max_workers=plan['workers'], mp_context=multiprocessing.get_context('spawn')) as pool:
        pending = {}
        for idx, case in enumerate(plan['cases']):
            gid = case['game_id']
            for name in ('first', 'second'):
                if case['original_choice'] == case[name]:
                    continue
                probe = dict(case, alternative_intent=case[name + '_intent'],
                             ppo_probability_alternative=case[name + '_probability'])
                key = f'{idx}-{name}'
                # The archived worker first reproduces the complete baseline and the restored identical suffix.
                future = pool.submit(run_worker, registry[gid], replies[gid]['result'], probe,
                                     start + plan['seconds'] - 5, output / (key + '.jsonl'), case[name])
                pending[future] = key
        assert len(pending) <= plan['max_triples']
        for future in as_completed(pending):
            key = pending[future]
            results[key] = future.result()
            print(key, flush=True)
    end = time.time()
    assert end <= start + plan['seconds']
    write_new(output / 'replies.json', dict(launch_sha256=expected, results=results, wall_seconds=end-start,
                                            optimizer_updates=0))


if __name__ == '__main__':
    torch.set_num_threads(1)
    action, path, pin = sys.argv[1:]
    if action == 'freeze':
        freeze(Path(path), pin)
    elif action == 'run':
        run(Path(path), pin)
    else:
        raise ValueError(action)
