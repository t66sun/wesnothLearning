"""Recount the one-switch effect from frozen cases, raw terminals and control receipts."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import mean
import sys


def points(result, seat):
    assert result['task_id'] == 'official-score-30-v1' and result['task_terminal'] and not result['faults']
    assert result['winner'] in (0, 1, 2)
    if result['reason'] == 'turn_limit':
        assert result['winner'] == 0 and result['turns'] == 31
    return 3 if result['winner'] == seat else 1 if result['winner'] == 0 else 0


def score(panel, capture_replies):
    launch = panel / 'launch.json'
    plan = json.loads(launch.read_text())
    reply = json.loads((panel / 'replies.json').read_text())
    assert sha256(launch.read_bytes()).hexdigest() == reply['launch_sha256']
    assert reply['optimizer_updates'] == 0 and reply['wall_seconds'] <= plan['seconds']
    assert sha256(capture_replies.read_bytes()).hexdigest() == plan['capture']['replies_sha256']
    archive = {r['id']: r['result'] for r in map(json.loads, capture_replies.read_text().splitlines())}
    groups = defaultdict(Counter)
    for row in plan['census'].values():
        groups[row['role']].update(games=1, probes=row['probes'], signals=row['signals'],
                                   games_with_signal=int(row['signals'] > 0))
    assert len(groups) == 3 and sum(g['games'] for g in groups.values()) == 55
    records = {}
    expected = set()
    trace = [(stage, state) for stage in ('baseline', 'identical', 'alternate') for state in ('started', 'complete')]
    for i, case in enumerate(plan['cases']):
        gid, side = case['game_id'], case['side']
        assert gid not in records
        original = archive[gid]
        ends = {}
        for name in ('first', 'second'):
            if case[name] == case['original_choice']:
                ends[name] = points(original, side)
                continue
            key = f'{i}-{name}'
            expected.add(key)
            states = list(map(json.loads, (panel / (key + '.jsonl')).read_text().splitlines()))
            assert [(t['stage'], t['state']) for t in states] == trace
            raw = reply['results'][key]
            assert all(raw[k] == v for k, v in case.items()) and raw['outcome'] == original
            assert raw['alternative_intent'] == case[name + '_intent'] and raw['logp_error'] <= 1e-5
            assert raw['baseline_checked'] - raw['identical_checked'] == case['boundary']
            assert raw['identical_checked'] > 0
            alt = raw['alternate_outcome']
            assert all(alt[k] == original[k] for k in ('engine_id','rng_version','combat_version','factions','bots'))
            ends[name] = points(alt, side)
        records[gid] = dict(role=case['role'], first=ends['first'], second=ends['second'],
                            delta=ends['second'] - ends['first'])
    assert expected == reply['results'].keys()
    roles = sorted(groups)
    deltas = {}
    for role in roles:
        values = [r['delta'] for r in records.values() if r['role'] == role]
        assert len(values) == min(groups[role]['games_with_signal'], 8)
        deltas[role] = values
        groups[role].update(selected=len(values), improved=sum(v > 0 for v in values),
                            declined=sum(v < 0 for v in values), tied=values.count(0))
    active = [role for role in roles if deltas[role]]
    result = dict(census=dict(groups), control_triples=len(expected), games=records,
                  wall_seconds=reply['wall_seconds'], launch_sha256=reply['launch_sha256'])
    if not active:
        return dict(result, nominate=False)
    per_history = {name: mean(deltas[name]) / 3 for name in active}
    fraction = {name: groups[name]['games_with_signal'] / 55 for name in active}
    rng = random.Random(20261129376)
    conditional, cohort = [], []
    for _ in range(10000):
        draw = {name: mean(rng.choices(deltas[name], k=len(deltas[name]))) / 3 for name in active}
        conditional.append(mean(draw.values()))
        cohort.append(sum(fraction[n] * draw[n] for n in active))
    def estimate(value, draws):
        draws.sort()
        return dict(point=value, interval95=[draws[250], draws[9750]])
    primary = estimate(mean(per_history.values()), conditional)
    eligible = len(active) == 3 and sum(v > 0 for v in per_history.values()) >= 2 and primary['interval95'][0] > 0
    return dict(result, per_history=per_history, conditional=primary, nominate=eligible,
                cohort=estimate(sum(fraction[n] * per_history[n] for n in active), cohort))


if __name__ == '__main__':
    print(json.dumps(score(*(Path(v) for v in sys.argv[1:])), indent=2))
