"""Matched stock and scorer pilot using the #381 starting config and physical slots."""
from copy import deepcopy
import json
import sys
import tarfile
import time

import torch

from learning.bc_anchor import weights_sha256
from learning.common import ROOT, sha256, write_json
from learning.coordinator import Experiment
from learning.export import export, load_model
from learning.maps import bind_scenario, run_family
from learning.phases import request_phase
from learning.sample import collect
from verification.duel_paired_pilot_20261129.pilot import PARENT, V38

RUN = ROOT / 'runs/scorer-pilot'
PRIOR = ROOT / 'verification/duel_paired_pilot_20261129/raw.tar.gz'
ARMS = ('stock', 'scorer')


def train(arm):
    with tarfile.open(PRIOR) as archive:
        cfg = json.load(archive.extractfile('stock/manifest.json'))['config']
    cfg.update(seed=202611301, duel_ppo_recipe=arm)
    directory = RUN / arm
    assert Experiment(directory, config=cfg, branch_from=PARENT).run()['status'] == 'stage_complete'
    initial = torch.load(directory/'duel/latest.pt', map_location='cpu', weights_only=False)
    assert weights_sha256(initial['model']) == V38 and not initial['optimizer']['state']
    assert initial['runner']['effective'] and initial['runner']['version'] == 38
    request_phase(directory, 'ppo', hours=1, ppo_batches=10)
    assert Experiment(directory, resume=True).run()['status'] == 'stage_complete'


def evaluate():
    with tarfile.open(PRIOR) as archive:
        original = json.load(archive.extractfile('panel/schedule.json'))
    panel = RUN / 'panel'
    panel.mkdir()
    jobs = []
    endpoints = {}
    deadline = time.time() + 2400
    for arm in ARMS:
        path = RUN/arm/'duel/last_ppo.pt'
        model, state = load_model(path, 'duel')
        weights = weights_sha256(model.state_dict())
        assert weights == state['runner']['history'][-1]['policy_sha256_after']
        folder = panel / arm
        export({'duel': model}, folder, name='PilotPolicy', mode='greedy', package=False)
        torch.save(dict(model=model.state_dict(), features=state['features'],
                        architecture=state['architecture'], format='duel'), folder/'model.pt')
        endpoints[arm] = dict(weights_sha256=weights, checkpoint_sha256=sha256(path))
        for prior in original:
            if prior['meta']['role'] != 'stock':
                continue
            job = deepcopy(prior)
            meta = job['meta']
            seat, = meta['policy_sides']
            policy = str(folder/'PilotPolicy')
            job['bots'][seat-1] = policy
            job['seed'] += 100000
            job['id'] = f"{meta['map']}-{meta['block']}-{seat}-{arm}"
            job.update(deadline=deadline, output=str(panel/'games'/(job['id']+'.json')))
            job['game_family'] = run_family(job)
            bind_scenario(job)
            meta.update(policy=policy, role=arm, combat_seed=job['seed'], label='final-'+weights, **endpoints[arm])
            jobs.append(job)
    assert len({j['id'] for j in jobs}) == len(jobs) == 96
    assert {j['seed'] for j in jobs}.isdisjoint(j['seed'] for j in original)
    jobs.sort(key=lambda j: (j['meta']['block'], j['meta']['map'], j['meta']['rotation'], j['meta']['role']))
    write_json(panel/'endpoints.json', endpoints)
    write_json(panel/'schedule.json', jobs)
    replies = collect(jobs, 8, panel/'results.jsonl')
    assert len(replies) == 96 and all(r['status'] == 'complete' for r in replies)


if __name__ == '__main__':
    assert sha256(PRIOR) == '0db164b447d00e077a33d303a073e16b7bae871fcc76d8b8241120674db658cf'
    torch.set_num_threads(1)
    if sys.argv[1] == 'train' and sys.argv[2] in ARMS:
        train(sys.argv[2])
    elif sys.argv[1:] == ['evaluate']:
        evaluate()
    else:
        raise ValueError('expected train stock, train scorer or evaluate')
