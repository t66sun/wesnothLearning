"""Score the six last PPO checkpoints on the frozen #374 positions."""
from collections import Counter
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ppo_map_coverage_20261127'))
from measure import (DIGEST, ORDER, PANEL_SECONDS, collect, exports, read_json, records,
                     role, score, sha256, torch, worker, write_new)


SCHEDULE = '964223a4eb5809b9c340f9ad9a28562e14ca567153ef4e85a6f74a57a80f3012'
REPLIES = 'bb74229329566dff657c8c2ecf2bdb71b1f6f4304c5a7b31636f051ba7992c19'
REFERENCES = {'083', 'v38'}


def freeze(root, original, folder):
    assert sha256(root / 'launch.json') == DIGEST
    assert worker() == read_json(root / 'launch.json')['runtime']
    assert sha256(original / 'schedule.json') == SCHEDULE
    assert sha256(original / 'results.jsonl') == REPLIES
    folder.mkdir()
    endpoint = {}
    counts = {}
    for name in ORDER:
        cell = root / 'cells' / name
        state = read_json(cell / 'duel/state.json')
        timing = read_json(root / f'{name}-exit.json')
        assert timing['exit_code'] == 0 and timing['end'] <= timing['deadline']
        assert state['stage'] == 'ppo_complete' and not any(
            state[k] for k in ('error', 'pending_train', 'pending_validation'))
        history = state['history'][read_json(cell / 'budget.json')['history_start']:]
        assert history and all(h['method'] == 'ppo' and h['committed_steps'] > 0 for h in history)
        record = role(cell / 'duel/last_ppo.pt')
        assert record['weights_sha256'] == history[-1]['policy_sha256_after']
        assert record['version'] == state['version']
        counts[name] = len(history) * 8
        endpoint[name] = record
    old = read_json(original / 'endpoints.json')
    weights = {r['weights_sha256'] for r in endpoint.values()}
    assert len(weights) == 6 and weights.isdisjoint(r['weights_sha256'] for r in old.values())
    policies = exports(folder, endpoint)
    jobs = read_json(original / 'schedule.json')
    for j in jobs:
        meta = j['meta']
        name = meta['role']
        assert meta['weights_sha256'] == old[name]['weights_sha256']
        assert j['score_only_astra'] and j['score_only_policy']
        if name in REFERENCES:
            continue
        seat, = meta['policy_sides']
        assert j['bots'][seat - 1] == meta['policy'] and j['bots'][2 - seat] == meta['control']
        j['bots'][seat - 1] = policies[name]
        j['output'] = str(folder / 'games' / (j['id'] + '.json'))
        record = endpoint[name]
        meta.update(policy=policies[name], weights_sha256=record['weights_sha256'],
                    checkpoint_sha256=record['checkpoint_sha256'], label='final-' + record['weights_sha256'])
    assert Counter(j['meta']['role'] for j in jobs) == {k: 180 for k in old}
    assert len({j['id'] for j in jobs}) == 1440
    write_new(folder / 'schedule.json', jobs)
    endpoint.update({k: old[k] for k in sorted(REFERENCES)})
    write_new(folder / 'freeze.json', dict(
        original=str(original), original_schedule_sha256=SCHEDULE, original_replies_sha256=REPLIES,
        schedule_sha256=sha256(folder / 'schedule.json'), endpoints=endpoint, settled_games=counts,
        new_games=1080, reused_games=360, workers=8, training_updates=0))
    print(sha256(folder / 'freeze.json'), flush=True)


def run(folder, digest):
    assert sha256(folder / 'freeze.json') == digest
    frozen = read_json(folder / 'freeze.json')
    assert sha256(folder / 'schedule.json') == frozen['schedule_sha256']
    source = Path(frozen['original']) / 'results.jsonl'
    assert sha256(source) == REPLIES
    jobs = read_json(folder / 'schedule.json')
    reused = [r for r in records(source) if r['meta']['role'] in REFERENCES]
    start = time.time()
    deadline = start + PANEL_SECONDS
    active = [dict(j, deadline=deadline) for j in jobs if j['meta']['role'] not in REFERENCES]
    assert len(active) == 1080 and len(reused) == 360
    write_new(folder / 'active.json', active)
    replies = collect(active, 8, folder / 'results.jsonl')
    end = time.time()
    assert end <= deadline
    write_new(folder / 'score.json', score(jobs, list(replies) + reused))
    write_new(folder / 'timing.json', dict(start=start, end=end, collection_seconds=end-start,
              freeze_sha256=digest, results_sha256=sha256(folder / 'results.jsonl'),
              score_sha256=sha256(folder / 'score.json')))


if __name__ == '__main__':
    torch.set_num_threads(1)
    if sys.argv[1] == 'freeze':
        freeze(*(Path(x).resolve() for x in sys.argv[2:]))
    elif sys.argv[1] == 'run':
        run(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        raise ValueError('expected freeze or run')
