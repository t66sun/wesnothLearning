# Paired-outcome Lite duel PPO pilot

The six-change recipe scored **23.61%** on three held-out maps, **7.64 percentage points below stock PPO** and **15.28 below its v38 initializer**. All three maps favored stock. The recipe is integrated in the core trainer as `--duel-ppo-recipe paired`. New runs default to stock. The decision follows the negative observed score difference even though the upper end of the paired-minus-stock interval allows a gain.

| Final policy | Wins / draws / losses | Official points | Score |
| --- | ---: | ---: | ---: |
| Qualified BC v38 | 18 / 2 / 28 | 56 / 144 | 38.89% |
| Stock PPO | 14 / 3 / 31 | 45 / 144 | 31.25% |
| Paired PPO | 10 / 4 / 34 | 34 / 144 | 23.61% |

| Paired contrast, percentage points | Overall [95% interval] | Fords | Hills | Woods |
| --- | ---: | ---: | ---: | ---: |
| Paired minus stock | −7.64 [−24.31, +8.33] | −6.25 | −4.17 | −12.50 |
| Paired minus v38 | −15.28 [−27.08, −4.17] | −16.67 | −29.17 | 0.00 |
| Stock minus v38 | −7.64 [−20.83, +6.25] | −10.42 | −25.00 | +12.50 |

Both trained policies scored below v38 on this panel. The six changes bought more optimizer steps and improved the measured margins on all three informative training pairs. Under the same game-start allowance, the paired arm collected sixteen fewer distinct games and 725 fewer fresh eligible decisions. This comparison measures the whole budget tradeoff. It does not identify the contribution of any one setting. [Scores and bootstrap intervals](score.json) · [Raw training and evaluation records](raw.tar.gz)

## What changed and why

| Change in the core trainer | Earlier evidence used to choose it |
| --- | --- |
| Halve the PPO Adam learning rate from 1e-4 to 5e-5. | Both earlier seeds committed more visits. The individual score effects were +6.25 and −9.38 percentage points. [Learning-rate pilot](../ppo_lr_pilot_20261115/REPORT.md) |
| Reduce the entropy coefficient from 0.01 to 0.002. | Removing its gradient widened the positive-credit action margin in 18/18 Weldyn Channel proposals and 11/18 Fallenstar Lake proposals. [Loss attribution](../ppo_loss_attribution_20261115/REPORT.md) |
| Halve the historical-action rehearsal coefficient from 0.10 to 0.05. | Omitting rehearsal improved the signed return projection but worsened the average positive-credit margin. The recipe retains half its weight. [Loss attribution](../ppo_loss_attribution_20261115/REPORT.md) |
| Replace two fixed-opponent slots out of eight rollouts with greedy qualified BC. | A one-quarter BC opponent mix gained 0.93 percentage points in the earlier fixed-Astra experiment. [Opponent comparison](../ppo_opponent_acceptance_20261115/REPORT.md) |
| Train the critic on equal parts GAE return and potential-adjusted scored terminal target. | The critic overestimated complete returns in two of three archived PPO histories. [Exact-checkpoint diagnostics](../ppo_diag_capture_20261115/REPORT.md) |
| Train a sparse logistic ranking loss on matched continuations from fresh training games. | One forced alternative changed 4/24 previously measured outcomes. The runner-up gained one official point in aggregate. Here the terminal pair supplies the direction, with no v38 vote at inference. [Action-ranking experiment](../ppo_action_ranking_20261129/REPORT.md) |

## Comparison

Both arms started from qualified v38 weights with empty Adam state and seed 202611291. Both used the production coordinator, eight workers, one trainer thread, 50% Arena2, historical-action rehearsal, fixed reward, GAE λ=0.95 and the existing pre-step KL stop. Stock received ten batches of eight games. Paired received eight batches of eight games and up to sixteen charged replays. The one-hour ceilings included scheduled validation. The evaluation selected each arm's final `last_ppo.pt` before scoring. [Settings and fixed comparison](https://github.com/t66sun/wesnothLearning/issues/381)

The score panel used greedy actions against the same frozen Astra, on reserve_fords, reserve_hills and reserve_woods. The three roles shared eight roster blocks per map with two seat rotations and fresh combat seeds. A win earned three points, a draw one and a loss zero. Each role had 144 possible points in 48 games. The paired 95% intervals resample eight whole two-seat blocks with replacement on each fixed map, 10,000 times. They measure evaluation variation for these trained checkpoints. This pilot used one training seed and changed the six settings together.

## Training results

Both arms completed all planned batches plus six scheduled v40 validation games each. The first 64 on-policy jobs matched in seed, factions, learner seat and map hash. The paired arm used 16 frozen BC opponent slots. Fifteen of its sixteen scheduled probes found an eligible decision. Three of the fifteen alternative actions changed the score, all by three official points. One turned a loss into a win and two turned wins into losses. The other twelve pairs tied on points.

| Training work | Stock | Paired |
| --- | ---: | ---: |
| Original games + replays | 80 + 0 | 64 + 15 |
| Fresh eligible decisions | 7,458 | 6,733 |
| Committed optimizer steps | 51 | 76 |
| Committed decision visits | 8,804 | 14,674 |
| Visits per fresh decision | 1.18 | 2.18 |
| Training including due validation, seconds | 589.9 | 726.4 |

The three non-tied labels were visited five times in committed optimizer steps. For each of those three positions, the logit margin favoring the higher-scoring action increased after the producing batch, by +1.974, +3.375 and +1.105. The better-scoring action overtook its alternative in two positions. These are in-sample measurements of the combined update. The held-out game score measures transfer. [Training readback](training-readback.json)

## Source and commands

Ubuntu `cpuServer` trained and scored source `0386f6e0ebe4ebde4986ed8b78270946d6d35518`. The exact Rust extension was built with `cargo build --offline --locked --release`. Training used `/home/tongshu/acceptance/filters_compiled_20261103/data/rules/1.18.8-combat-filtered`. The source, checkpoints and logs remain under `/home/tongshu/acceptance/duel-paired-20261129-cNKtQF`. The initial preflight used archived weights-only branch settings and an older extension. It stopped during teacher collection with zero pilot PPO updates. The scored run explicitly restored the qualified parent's full BC state and checked the v38 parameter hash and empty optimizer before starting each arm.

Run `pilot.py train stock`, `pilot.py train paired`, then `pilot.py evaluate` from the shipped source with the repo and compiled Lite extension on `PYTHONPATH`. `training_readback.py /path/to/runs/paired-pilot` reads the saved batches and policy exports. `recount.py` recomputes the official points and checks all three policies shared each slot, combat seed, opponent, factions and seat. [Pilot driver](pilot.py) · [Training readback](training_readback.py) · [Score recount](recount.py)

The independent recount verified 144 terminal replies on 48 matched physical-board slots and reproduced 34, 45 and 56 points. Raw bundle SHA-256 is `0db164b447d00e077a33d303a073e16b7bae871fcc76d8b8241120674db658cf`. The original training archive passed 32 targeted Ubuntu checks. The final core code passed 51 of 52 in the expanded suite, including all five paired-recipe tests. The failing legacy-manifest fixture expects a batch-contract error string but omits the task ID checked first. It failed identically on the unmodified parent `f8f7090`. [Expanded suite](tests.log) · [Parent reproduction](baseline.log)
