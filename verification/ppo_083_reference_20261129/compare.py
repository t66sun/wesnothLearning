"""Recount frozen 083 against v38 and both stock PPO endpoints on the #374 slots."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import tarfile

from audit_archive import paired, slot, terminal_points
from learning.common import sha256


VERIFY = Path(__file__).resolve().parents[1]
RAW = VERIFY / 'ppo_map_final_20261129'
STOCK = [f'stock-{s}' for s in (202611271, 202611272, 202611273)]
ARCHIVED = 'lambda-0.95-202611083'
MODE_SHA = 'd50730235e9627d15c2eb11240ba6bd40a4b0c4d678cba8fecccbc1067c4aba5'


def panel(filename, expected_digest, roles):
    path = RAW / filename
    assert sha256(path) == expected_digest
    positions = defaultdict(dict)
    addons = defaultdict(set)
    with tarfile.open(path) as archive:
        jobs = json.load(archive.extractfile('panel/schedule.json'))
        replies = {r['id']: r for r in map(json.loads, archive.extractfile('panel/results.jsonl'))}
        endpoints = (json.load(archive.extractfile('panel/endpoints.json')) if '083' in roles
                     else json.load(archive.extractfile('panel/freeze.json'))['endpoints'])
    for job in jobs:
        meta = job['meta']
        role = meta['role']
        if role not in roles:
            continue
        record = endpoints[role]
        assert all(record[field] == meta[field] for field in ('weights_sha256', 'checkpoint_sha256'))
        assert job['score_only_policy'] and job['score_only_astra'] and job['max_turns'] == 30
        key = slot(job)
        assert key[1] == meta['board_sha256'] and key[4] in (1, 2)
        assert key not in positions[role] and replies[job['id']]['meta'] == meta
        assert job['bots'][key[4]-1] == meta['policy']
        positions[role][key] = terminal_points(job, replies[job['id']], key[4])
        addons[role].add(meta['policy'])
    for role in roles:
        assert len(addons[role]) == 1 and len(positions[role]) == 180
    return positions, endpoints, addons


def identity(endpoint, shared_addon):
    manifest = VERIFY / 'ppo_mode_interaction_20261115/mode-launch.json'
    assert sha256(manifest) == MODE_SHA
    freeze = json.loads(manifest.read_text())
    old = freeze['greedy_policies'][ARCHIVED]
    assert endpoint == freeze['roles'][ARCHIVED]
    assert sha256(Path(endpoint['path'])) == endpoint['checkpoint_sha256']
    assert sha256(shared_addon.parent / 'model.pt') == old['files']['model.pt']
    assert sha256(shared_addon / 'lua/weights_duel.lua') == old['files']['DiagnosticPolicy/lua/weights_duel.lua']
    for rel, digest in old['files'].items():
        assert sha256(Path(old['folder']) / rel) == digest
    original = Path(old['addon'])
    for source in (original / 'lua').glob('*.lua'):
        actual = (shared_addon / 'lua' / source.name).read_text()
        expected = source.read_text().replace(original.name, shared_addon.name)
        if source.name == 'config.lua':
            assert '["mode"]="greedy"' in expected
            expected = expected.replace('"v219"', '"219"')
        assert actual == expected
    return dict(checkpoint=endpoint, greedy_model_sha256=old['files']['model.pt'],
                greedy_lua_weights_sha256=old['files']['DiagnosticPolicy/lua/weights_duel.lua'])


def summarize(reference, others):
    slots = reference.keys()
    assert len(slots) == 180 and all(row.keys() == slots for row in others)
    assert len({s[0] for s in slots}) == 3
    def comparison(left, right):
        # Preserve #374's RNG stream for its fixed-reference contrast.
        histories = right * len(STOCK) if len(right) == 1 else right
        result = paired([left] * len(histories), histories)
        assert result['exact_slots'] == len(left) and all(v == 30 for v in result['paired_blocks'].values())
        return result
    overall = comparison(reference, others)
    maps = {}
    for board in sorted({s[0] for s in slots}):
        def on_board(row):
            return {s: value for s, value in row.items() if s[0] == board}
        maps[board] = comparison(on_board(reference), [on_board(row) for row in others])
    return dict(pooled=overall, maps=maps)


def main():
    primary, ends, addons = panel('primary-raw.tar.gz',
        'da83993776aa9b6fbcceae062b8f2b5c85d0ac42274544facc5807af044d67de', ['083', 'v38', *STOCK])
    final, last, _ = panel('final-raw.tar.gz',
        'b0cbfdd1216c0ff737858346c8e86d37085777e7d639c412b9f0f070897cf0fb', STOCK)
    assert last['083'] == ends['083'] and last['v38'] == ends['v38']
    assert all(last[s]['weights_sha256'] != ends[s]['weights_sha256'] for s in STOCK)
    pinned = identity(ends['083'], Path(next(iter(addons['083']))))
    ref = primary['083']
    groups = {'v38': [primary['v38']], 'stock_primary': [primary[s] for s in STOCK],
              'stock_final': [final[s] for s in STOCK]}
    contrasts = {name: summarize(ref, rows) for name, rows in groups.items()}
    previous = json.loads((RAW / 'primary-score.json').read_text())
    for field in ('point', 'interval95'):
        assert contrasts['v38']['pooled'][field] == previous['pooled']['083-v38'][field]
    totals = {}
    for name, rows in dict(groups, frozen_083=[ref]).items():
        counts = Counter(value for row in rows for value in row.values())
        totals[name] = dict(wins=counts[3], draws=counts[1], losses=counts[0],
                            score=(3 * counts[3] + counts[1]) / (3 * sum(counts.values())))
    print(json.dumps(dict(identity=pinned, stock_order=STOCK, totals=totals, contrasts=contrasts), indent=2))


if __name__ == '__main__':
    main()
