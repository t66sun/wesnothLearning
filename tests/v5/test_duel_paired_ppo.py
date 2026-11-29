import math
import unittest

import torch

from learning.duel_ppo import active, alternative, configure_rollouts, critic_targets, preference, rank_loss, update_settings
from learning.tasks import TASK_ID


class DuelPairedPPO(unittest.TestCase):
    def test_paired_scales_only_historical_imitation(self):
        frozen = dict(entropy=.01, bc_aux=.1)
        self.assertEqual(update_settings(False, frozen, 'historical_action'), (1e-4, .01, .1))
        self.assertEqual(update_settings(True, frozen, 'historical_action'), (5e-5, .002, .05))
        self.assertEqual(update_settings(True, frozen, 'frozen_bc_kl'), (5e-5, .002, .1))

    def test_critic_blends_only_complete_scored_returns(self):
        won = dict(task_id=TASK_ID, schema=6, terminal_reward=1., value_valid=True,
                   reward_raw=dict(economy=1., control=0.), reward_config=dict(economy=.1, control=.1))
        rows = [won, dict(won, truncated=True), dict(won, value_valid=False)]
        self.assertEqual(critic_targets(rows, [.1, .2, .3]), [.5, .2, .3])

    def test_rollout_budget_and_format(self):
        config = dict(engine='lite', duel_ppo_recipe='paired')
        self.assertTrue(active(config, 'duel'))
        self.assertFalse(active(config, 'ffa4'))
        self.assertFalse(active(dict(engine='lite'), 'duel'))
        for batch in (0, 1):
            jobs = [dict(bots=['learner', 'astra'] if i % 2 == 0 else ['astra', 'learner'],
                         meta=dict(seat=i % 2 + 1)) for i in range(8)]
            configure_rollouts(jobs, 'frozen', batch)
            self.assertEqual(sum('frozen' in j['bots'] for j in jobs), 2)
            self.assertEqual([i for i, j in enumerate(jobs) if j.get('rank_probe')], [2, 6])
            for j in jobs:
                self.assertEqual(j['bots'][j['meta']['seat'] - 1], 'learner')

    def test_pair_is_distinct_close_and_contains_sampled_choice(self):
        candidates = [dict(kind='end_turn'), dict(kind='end_turn'), dict(kind='move', x=1)]
        self.assertEqual(alternative([1., .99, .7], candidates, 0), 2)
        self.assertEqual(alternative([1., .99, .7], candidates, 2), 0)
        self.assertIsNone(alternative([1., .99, .7], candidates, 1))
        self.assertIsNone(alternative([1., .99, 0.], candidates, 0))

    def test_one_step_favors_the_action_with_the_better_realized_outcome(self):
        pair = dict(chosen=0, other=1, side=1)
        terminal = dict(task_id='official-score-30-v1', task_terminal=True, faults=[])
        for winner, direction in ((1, 1), (0, 0), (2, -1)):
            label = preference(pair, dict(terminal, winner=0), dict(terminal, winner=winner))
            logits = torch.tensor([[.4, .3]], requires_grad=True)
            penalty = rank_loss(logits, [dict(paired_rank=label)])
            if direction:
                penalty.backward()
                updated = logits.detach() - .1 * logits.grad
                change = (updated[0,1] - updated[0,0]) - (logits[0,1] - logits[0,0])
                self.assertEqual(math.copysign(1, float(change.detach())), direction)
            else:
                self.assertEqual(float(penalty), 0.)
