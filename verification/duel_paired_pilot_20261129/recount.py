"""Recount the matched score panel from its archived scheduler and referee records."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def recount(archive):
    with tarfile.open(archive) as bundle:
        jobs = {j['id']: j for j in json.load(bundle.extractfile('panel/schedule.json'))}
        replies = [json.loads(line) for line in bundle.extractfile('panel/results.jsonl')]
        score = json.load(bundle.extractfile('panel/score.json'))
    assert len(replies) == len(jobs) == len({r['id'] for r in replies}) == 144
    outcomes = defaultdict(Counter)
    matched = defaultdict(dict)
    for reply in replies:
        job = jobs[reply['id']]
        meta, result = job['meta'], reply['result']
        assert reply['status'] == 'complete' and reply['meta'] == meta
        assert result['task_terminal'] and result['task_id'] == 'official-score-30-v1' and not result['faults']
        assert result['bots'] == job['bots'] and result['factions'] == job['factions']
        seat, = meta['policy_sides']
        board = {k: job['map_override'][k] for k in ('width', 'height', 'terrain', 'starts')}
        digest = sha256(json.dumps(board, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        assert digest == meta['board_sha256']
        key = (digest, meta['block'], seat)
        assert meta['role'] not in matched[key]
        matched[key][meta['role']] = (job['seed'], tuple(job['factions']), job['bots'][2 - seat])
        winner = result['winner']
        assert winner in (0, 1, 2)
        outcomes[meta['role']][3 if winner == seat else 1 if winner == 0 else 0] += 1
    assert len(matched) == 48
    assert all(set(v) == {'stock', 'paired', 'v38'} and len(set(v.values())) == 1 for v in matched.values())
    for role, counts in outcomes.items():
        observed = sum(points * n for points, n in counts.items()) / (3 * sum(counts.values()))
        assert sum(counts.values()) == 48 and observed == score['score'][role]
    totals = {key: sum(p * n for p, n in counts.items()) for key, counts in outcomes.items()}
    for key, stats in score['contrasts'].items():
        left, right = key.split('-')
        assert (totals[left] - totals[right]) / 144 == stats['point']
    print(json.dumps(dict(games=len(replies), matched_slots=len(matched), points=totals), sort_keys=True))


if __name__ == '__main__':
    recount(Path(__file__).with_name('raw.tar.gz'))
