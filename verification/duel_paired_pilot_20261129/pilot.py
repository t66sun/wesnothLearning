"""Small online comparison using the production coordinator and held-out Lite duel slots."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import sys
import tarfile
import time

import torch
from learning.bc_anchor import weights_sha256
from learning.common import ROOT, read_json, sha256, write_json
from learning.coordinator import Experiment
from learning.export import export, load_model
from learning.maps import run_family, bind_scenario
from learning.phases import request_phase
from learning.sample import collect

BASE = Path('/home/tongshu/acceptance')
PARENT = BASE / 'duel_comparison_20261106_43325b3/source/runs/duel_ppo_comparison_20261106/runs/bc'
RUN = ROOT / 'runs/paired-pilot'
SOURCE = ROOT / 'verification/ppo_map_final_20261129/primary-raw.tar.gz'
V38 = 'd9d694f04d4179a5c65bbc29307a8e425a245d650d47f55a36ec04abeb206801'
SEED = 202611291
BLOCKS = (0, 4, 8, 12, 16, 20, 24, 28)


def train(arm):
    name = RUN / arm
    batches = {'stock': 10, 'paired': 8}[arm]
    cfg = read_json(PARENT / 'manifest.json')['config'] | dict(seed=SEED, workers=8, phase='bc',
              rollout_games=8, branch_reset_optimizer=True, branch_weights_only=False, branch_checkpoint='latest',
              branch_restart_bc=False, duel_ppo_recipe=arm, hours=1,
              gae_lambda=.95, reward_mode='fixed', trainer_threads=1)
    initial = Experiment(name, config=cfg, branch_from=PARENT)
    assert initial.run()['status'] == 'stage_complete'
    state = torch.load(name/'duel/latest.pt', map_location='cpu', weights_only=False)
    assert weights_sha256(state['model']) == V38 and not state['optimizer']['state']
    assert state['runner']['effective'] and state['runner']['version'] == 38
    start = time.time()
    request_phase(name, 'ppo', hours=1, ppo_batches=batches)
    assert Experiment(name, resume=True).run()['status'] == 'stage_complete'
    runner = read_json(name / 'duel/state.json')
    histories = runner['history'][len(state['runner']['history']):]
    assert len(histories) == batches and all(h['method']=='ppo' and h['committed_steps']>0 for h in histories)
    games = [r for r in map(json.loads,(name/'duel/jobs.jsonl').read_text().splitlines()) if r['meta']['phase']=='ppo']
    assert len(games) == 8*batches
    assert all(r['status']=='complete' and not r['result']['faults'] and r['result']['task_terminal'] for r in games)
    pairs = [r['paired_rank'] for r in games if 'paired_rank' in r]
    schedules = [j for h in histories for j in read_json(name/'duel/schedules'/f"ppo-batch-{h['batch']:06}.json")]
    starts = len(games)+len(pairs)
    assert starts<=80 and sum(j.get('rank_probe', False) for j in schedules)==(16 if arm=='paired' else 0)
    bc_games=sum(j['meta']['composition'][0]['role']=='frozen_bc' for j in schedules)
    assert bc_games==(16 if arm=='paired' else 0)
    last = torch.load(name/'duel/last_ppo.pt', map_location='cpu', weights_only=False)
    rate = last['optimizer']['param_groups'][0]['lr']
    assert rate==(.00005 if arm=='paired' else .0001)
    result = dict(start=start,end=time.time(),source_commit=(ROOT/'SOURCE_COMMIT').read_text().strip(),seed=SEED,
                  initial_weights=V38, final_weights=weights_sha256(last['model']), batches=batches,
                  training_games=len(games), rank_replays=len(pairs), charged_games=starts, bc_opponents=bc_games,
                  changed_pairs=sum(p['original_points']!=p['alternate_points'] for p in pairs),
                  paired_points=[[p['original_points'],p['alternate_points']] for p in pairs], lr=rate,
                  entropy=histories[-1]['entropy'], bc_aux=histories[-1]['bc_aux'],
                  **{k:sum(h[k] for h in histories) for k in ('committed_steps','eligible_decisions','rank_visits')})
    write_json(RUN/(arm+'.json'),result)
    print(json.dumps(result), flush=True)


def evaluate():
    assert sha256(SOURCE)=='da83993776aa9b6fbcceae062b8f2b5c85d0ac42274544facc5807af044d67de'
    with tarfile.open(SOURCE) as arc:
        original=json.load(arc.extractfile('panel/schedule.json'))
    output=RUN/'panel'
    output.mkdir()
    paths={'v38':PARENT/'duel/last_bc.pt',**{k:RUN/k/'duel/last_ppo.pt' for k in ('stock','paired')}}
    jobs=[]
    endpoints={}
    for role, path in paths.items():
        model,state=load_model(path,'duel')
        folder=output/role
        export({'duel':model},folder,name='PilotPolicy',mode='greedy',package=False)
        torch.save(dict(model=model.state_dict(),features=state['features'],architecture=state['architecture'],
                        format='duel'),folder/'model.pt')
        endpoints[role]=dict(weights_sha256=weights_sha256(model.state_dict()),checkpoint_sha256=sha256(path))
        assert endpoints[role]['weights_sha256']==(V38 if role=='v38' else read_json(RUN/(role+'.json'))['final_weights'])
        for prior in original:
            if prior['meta']['role']!='v38' or prior['meta']['block'] not in BLOCKS:
                continue
            j=deepcopy(prior)
            m=j['meta']
            seat,=m['policy_sides']
            j['id']=f"{m['map']}-{m['block']}-{seat}-{role}"
            j['bots'][seat-1]=str(folder/'PilotPolicy')
            j['seed']+=100000
            j['game_family']=run_family(j)
            bind_scenario(j)
            j['output']=str(output/'games'/(j['id']+'.json'))
            m.update(role=role,combat_seed=j['seed'],policy=j['bots'][seat-1],
                     label='final-'+endpoints[role]['weights_sha256'],**endpoints[role])
            jobs.append(j)
    assert len(jobs)==144 and len({j['id'] for j in jobs})==144
    jobs.sort(key=lambda j:(j['meta']['block'],j['meta']['map'],j['meta']['rotation'],j['meta']['role']))
    deadline=time.time()+2400
    for j in jobs: j['deadline']=deadline
    write_json(output/'schedule.json',jobs)
    write_json(output/'endpoints.json',endpoints)
    replies=collect(jobs,8,output/'results.jsonl')
    book={j['id']: j for j in jobs}
    tally={k:Counter() for k in paths}
    table={}
    for r in replies:
        j=book[r['id']]
        m=r['meta']
        seat,=m['policy_sides']
        t=r['result']
        assert r['status']=='complete' and m==j['meta'] and t['task_terminal'] and not t['faults']
        assert t['bots']==j['bots'] and t['factions']==j['factions'] and t['winner'] in (0,1,2)
        points=3 if t['winner']==seat else 1 if t['winner']==0 else 0
        tally[m['role']][str(points)]+=1
        table[m['map'],m['block'],seat,m['role']]=points
    assert len(table)==144
    stats={}
    boards=sorted({key[0] for key in table})
    for left,right in [('paired','stock'),('paired','v38'),('stock','v38')]:
        blocks=[[sum(table[b,i,s,left]-table[b,i,s,right] for s in (1,2)) for i in BLOCKS] for b in boards]
        rng=random.Random(2026112931)
        draws=sorted(sum(sum(rng.choices(row,k=8)) for row in blocks)/144 for _ in range(10000))
        stats[left+'-'+right]=dict(point=sum(map(sum,blocks))/144,interval95=[draws[250],draws[9750]],
                                   by_map={b:sum(row)/48 for b,row in zip(boards,blocks)})
    result=dict(counts=tally,contrasts=stats,score={k:(3*v['3']+v['1'])/144 for k,v in tally.items()},
                schedule_sha256=sha256(output/'schedule.json'),replies_sha256=sha256(output/'results.jsonl'))
    write_json(output/'score.json',result)
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    torch.set_num_threads(1)
    if sys.argv[1]=='train':
        train(sys.argv[2])
    elif sys.argv[1]=='evaluate':
        evaluate()
