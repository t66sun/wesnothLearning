"""The paired-outcome Lite duel PPO recipe and its on-policy ranking labels."""
import hashlib
import json
import math

import torch

from .coverage import FIELDS, matches
from .tasks import TASK_ID, value_target


def active(config, fmt):
    return (fmt == 'duel' and config.get('engine') == 'lite'
            and config.get('duel_ppo_recipe', 'stock') == 'paired')


def update_settings(paired, frozen, auxiliary_target):
    lr = 5e-5 if paired else 1e-4
    entropy = frozen['entropy'] * (.2 if paired else 1.)
    bc_aux = frozen['bc_aux'] * (.5 if paired and auxiliary_target == 'historical_action' else 1.)
    return lr, entropy, bc_aux


def critic_targets(records, gae_returns):
    if any(row.get('task_id') != TASK_ID for row in records):
        raise ValueError('paired duel PPO requires official trajectories')
    return [.5 * (target + value_target(row)) if row.get('value_valid') and not row.get('truncated')
            else target for row, target in zip(records, gae_returns, strict=True)]


def configure_rollouts(jobs, frozen_bc, batch_index):
    # Rotate the BC seat within the fixed-opponent slots. Probe a separate game.
    for i, job in enumerate(jobs):
        if frozen_bc and i % 4 == (i // 4 + batch_index) % 2:
            seat = job['meta']['seat']
            job['bots'][2 - seat] = frozen_bc
            job['meta']['composition'] = [dict(role='frozen_bc', path=frozen_bc)]
        if i % 4 == 2:
            job['rank_probe'] = True


def alternative(scores, candidates, chosen):
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    first = order[0]
    second = next((i for i in order[1:] if not matches(candidates[i], candidates[first])), None)
    if second is None or chosen not in (first, second) or scores[first] - scores[second] > math.log(2):
        return None
    return second if chosen == first else first


def witness(row, selected):
    # The referee joins two deterministic replays at an identical public decision.
    support = [(c['kind'], *[c.get(k) for k in FIELDS[c['kind']]]) for c in row['candidates']]
    public = [row[k] for k in ('side', 'turn', 'decision', 'global', 'opponents', 'spatial')] + [support]
    return dict(decision=row['decision'], side=row['side'], chosen=selected['choice'],
                other=selected['alternative'], public_sha256=hashlib.sha256(
                    json.dumps(public, sort_keys=True, separators=(',', ':')).encode()).hexdigest())


def preference(pair, original, alternate):
    def points(result):
        if (result.get('faults') or not result.get('task_terminal')
                or result.get('task_id') != TASK_ID or result['winner'] not in (0, 1, 2)):
            raise ValueError('paired duel needs a fault-free official terminal')
        return 3 if result['winner'] == pair['side'] else 1 if result['winner'] == 0 else 0
    return dict(pair, original_points=points(original), alternate_points=points(alternate))


def rank_loss(logits, rows):
    loss = logits.new_zeros(())
    for i, row in enumerate(rows):
        label = row.get('paired_rank')
        if label:
            delta = (label['alternate_points'] - label['original_points']) / 3
            if delta:
                margin = logits[i, label['other']] - logits[i, label['chosen']]
                loss = loss + abs(delta) * torch.nn.functional.softplus(-math.copysign(1, delta) * margin)
    return loss
