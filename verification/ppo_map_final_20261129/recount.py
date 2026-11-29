"""Recount both-seat terminal scores from the primary and supplemental raw archives."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ppo_map_coverage_20261127'))
from audit import check


def read(archive, name, lines=False):
    with archive.extractfile(name) as stream:
        return [json.loads(line) for line in stream] if lines else json.load(stream)


def recount(primary, final):
    with tarfile.open(primary) as archive:
        original = read(archive, 'panel/schedule.json')
        references = {r['id']: r for r in read(archive, 'panel/results.jsonl', lines=True)
                      if r['meta']['role'] in ('v38', '083')}
        manifest = read(archive, 'launch.json')
    with tarfile.open(final) as archive:
        schedule = read(archive, 'panel/schedule.json')
        active = read(archive, 'panel/active.json')
        timing = read(archive, 'panel/timing.json')
        freeze = read(archive, 'panel/freeze.json')
        scores = read(archive, 'panel/score.json')
        replies = read(archive, 'panel/results.jsonl', lines=True)
        for filename, digest in [('results.jsonl', timing['results_sha256']),
                                 ('score.json', timing['score_sha256']),
                                 ('freeze.json', timing['freeze_sha256']),
                                 ('schedule.json', freeze['schedule_sha256'])]:
            assert sha256(archive.extractfile('panel/' + filename).read()).hexdigest() == digest
    assert len(original) == len(schedule) == 1440
    assert len(references) == 360 and len(active) == len(replies) == 1080
    deadline = timing['start'] + 12600
    assert active == [dict(j, deadline=deadline) for j in schedule if j['id'] not in references]
    assert timing['end'] <= deadline
    results = {r['id']: r for r in replies}
    assert len(results) == 1080 and results.keys().isdisjoint(references)
    results.update(references)

    matrix = {}
    counts = defaultdict(Counter)
    for old, job in zip(original, schedule):
        name = job['meta']['role']
        seat, = job['meta']['policy_sides']
        if old['id'] not in references:
            assert name not in ('v38', '083') and old['meta']['weights_sha256'] != job['meta']['weights_sha256']
            endpoint = freeze['endpoints'][name]
            policy = job['bots'][seat - 1]
            old['bots'][seat - 1] = policy
            old['output'] = job['output']
            old['meta'].update(policy=policy, label='final-' + endpoint['weights_sha256'],
                               weights_sha256=endpoint['weights_sha256'],
                               checkpoint_sha256=endpoint['checkpoint_sha256'])
        assert old == job
        reply = results[job['id']]
        result = reply['result']
        assert reply['meta'] == job['meta'] and reply['status'] == 'complete'
        assert result['task_id'] == job['task_id'] and result['task_terminal'] and not result['faults']
        assert result['bots'] == job['bots'] and result['factions'] == job['factions']
        winner = result['winner']
        assert winner in (0, 1, 2)
        points = 3 if winner == seat else 1 if winner == 0 else 0
        board, block = job['meta']['map'], job['meta']['block']
        key = board, block, seat, name
        assert key not in matrix
        matrix[key] = points
        tally = counts[board + '/' + name]
        tally[{0: 'loss', 1: 'draw', 3: 'win'}[points]] += 1
        tally['points'] += points
        tally['caps'] += int(result['reason'] == 'turn_limit')
    assert counts.keys() == scores['counts'].keys() and len(counts) == 24
    assert all(tally == Counter(scores['counts'][k]) for k, tally in counts.items())
    for contrast, pooled in scores['pooled'].items():
        left, right = contrast.split('-')
        boards = {}
        for board in sorted(manifest['holdout']):
            def points(arm, seed, block):
                name = f'{arm}-{seed}' if arm in ('cover', 'stock') else arm
                return sum(matrix[board, block, seat, name] for seat in (1, 2))
            rows = [[points(left, s, b) - points(right, s, b) for s in manifest['seeds']] for b in range(30)]
            boards[board] = rows
            check(scores['by_map'][board][contrast], {board: rows})
        check(pooled, boards)
    return dict(new_games=len(replies), reused_games=len(references), map_role_cells=len(counts),
                paired_intervals=len(scores['pooled']) * (1 + len(manifest['holdout'])),
                final_archive_sha256=sha256(final.read_bytes()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(recount(*(Path(p) for p in sys.argv[1:])), indent=2))
