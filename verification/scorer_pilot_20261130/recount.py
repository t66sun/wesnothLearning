"""Recount official scores and learner feedback from the archived job receipts."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
from statistics import mean
import tarfile


def read(archive, name):
    with archive.extractfile(name) as stream:
        return [json.loads(line) for line in stream] if name.endswith('.jsonl') else json.load(stream)


def training(archive):
    schedules, totals, deltas, configs = {}, {}, [], []
    for arm in ('stock', 'scorer'):
        config = read(archive, arm+'/manifest.json')['config'].copy()
        assert config.pop('duel_ppo_recipe') == arm
        configs.append(config)
        state = read(archive, arm+'/duel/state.json')
        history = [h for h in state['history'] if h['method'] == 'ppo']
        assert state['stage'] == 'ppo_complete' and len(history) == 10
        log = read(archive, arm+'/duel/jobs.jsonl')
        assert all(r['status'] == 'complete' and not r['result']['faults'] for r in log)
        games = {r['id']: r for r in log if r['meta']['phase'] == 'ppo'}
        assert len(games) == 80 and all(r['training_eligible'] and r['result']['task_terminal'] for r in games.values())
        schedule = {}
        for entry in history:
            name = f"{arm}/duel/schedules/ppo-batch-{entry['batch']:06}.json"
            jobs = read(archive, name)
            assert len(jobs) == 8
            for j in jobs:
                m = j['meta']
                enemy, = m['composition']
                schedule[j['id']] = (j['seed'], m['map_sha256'], j['factions'], m['seat'],
                                     enemy['role'], Path(enemy['path']).name)
        assert schedule.keys() == games.keys()
        schedules[arm] = schedule
        validation = [r for r in log if r['meta']['phase'] == 'validation']
        totals[arm] = dict(games=len(games), validations=len(validation),
                           steps=sum(h['committed_steps'] for h in history))
        for g in games.values():
            assert ('scorer_deltas' in g) == (arm == 'scorer')
            if arm == 'scorer':
                deltas.append(g['scorer_deltas'])
    assert configs[0] == configs[1] and schedules['stock'] == schedules['scorer']
    nonzero = [d for game in deltas for d in game]
    assert all(d != 0 for d in nonzero)
    return dict(arms=totals, games_with_feedback=sum(bool(g) for g in deltas),
                nonzero_deltas=len(nonzero), mean_absolute_delta=mean(map(abs, nonzero)) if nonzero else None)


def panel(archive):
    jobs = {j['id']: j for j in read(archive, 'panel/schedule.json')}
    replies = read(archive, 'panel/results.jsonl')
    assert len(jobs) == len(replies) == len({r['id'] for r in replies}) == 96
    slots, counts = defaultdict(dict), defaultdict(Counter)
    for r in replies:
        j = jobs[r['id']]
        m, result = r['meta'], r['result']
        assert m == j['meta'] and r['status'] == 'complete' and result['task_terminal'] and not result['faults']
        assert result['bots'] == j['bots'] and result['factions'] == j['factions']
        seat, = m['policy_sides']
        winner = result['winner']
        assert winner in (0, 1, 2)
        points = 1 if winner == 0 else 3 if winner == seat else 0
        key = (m['map'], m['block'], seat)
        identity = (j['seed'], m['board_sha256'], j['factions'], j['bots'][2-seat])
        slots[key][m['role']] = (points, identity)
        counts[m['role']][points] += 1
    maps = sorted({key[0] for key in slots})
    blocks = list(range(0, 32, 4))
    assert len(slots) == 48 and len(maps) == 3
    differences = {}
    for key, pair in slots.items():
        a, b = pair['scorer'], pair['stock']
        assert a[1] == b[1]
        differences[key] = a[0] - b[0]
    grouped = [[sum(differences[m, b, seat] for seat in (1, 2)) for b in blocks] for m in maps]
    rng = random.Random(202611301)
    draws = sorted(sum(sum(rng.choices(row, k=8)) for row in grouped)*100/144 for _ in range(10000))
    return dict(arms={arm: dict(wins=c[3], draws=c[1], losses=c[0], points=3*c[3]+c[1]) for arm,c in counts.items()},
                delta_pp=sum(differences.values())*100/144, interval95_pp=[draws[250], draws[9750]],
                gained=sum(max(x, 0) for x in differences.values()), lost=-sum(min(x, 0) for x in differences.values()),
                net_points_by_map={m: sum(row) for m, row in zip(maps, grouped)})


if __name__ == '__main__':
    with tarfile.open(Path(__file__).with_name('raw.tar.gz')) as archive:
        print(json.dumps(dict(training=training(archive), panel=panel(archive)), indent=2))
