# Periodic scorer feedback in Lite duel PPO

The scorer-trained endpoint earned **53/144 official points** against Astra on three reserve maps. Standard PPO earned **49/144**. The paired gain was **2.78 percentage points** (95% interval **−9.72 to +16.67**). The positive estimate is encouraging at this pilot size. With one training seed and 48 matched evaluation slots, the interval also allows a lower score.

| Final greedy policy | Wins | Draws | Losses | Official 3/1/0 points | Score |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stock PPO | 15 | 4 | 29 | 49/144 | 34.03% |
| Stock PPO with periodic feedback | 16 | 5 | 27 | 53/144 | 36.81% |

Across matched slots the scorer endpoint gained **19** points and lost **15**. Net points by map were −2 on reserve_fords, +3 on reserve_hills and +3 on reserve_woods. The interval resamples eight whole two-seat roster blocks with replacement within each fixed map, 10,000 times. It describes panel variation conditional on the two trained endpoints. [Recounted results](result.json)

## Training and feedback

Each arm branched from the same qualified v38 weights (`d9d694f04d4179a5c65bbc29307a8e425a245d650d47f55a36ec04abeb206801`) with fresh Adam, training seed 202611301, eight workers and one trainer thread. Each completed ten batches of eight and six due validation games. The 80 training slots matched on seed, map, roster, learner seat and opponent selection. Each arm used its own evolving policies for current and historical opponents. Stock committed 55 optimizer steps and scorer 53. Evaluation used each final v48 `last_ppo.pt`.

**26/80 treatment games (32.5%)** received at least one nonzero intermediate delta. The 52 nonzero deltas had a mean absolute size of **0.008277 reward units**. The count and mean use the intermediate learner deltas in the completed PPO job receipts, excluding baseline and terminal settlement. [Reward semantics and Ubuntu fixtures](../scorer_reward_20261130/REPORT.md)

## Schedule and reproduction

The panel reused the #381 three reserve layouts, roster blocks 0, 4, 8, 12, 16, 20, 24 and 28, both learner seats and the frozen Astra opponent. Each combat seed was the corresponding #381 seed plus 100,000. The driver froze all 96 games before evaluation. All 96 returned fault-free official terminals. Schedule SHA-256 is `b833796392b07cf338bd377cd97268324fdac4c33f7c95b5ae9b7f9f3fd96ce9`. [Pilot driver](pilot.py)

Ubuntu `cpuServer` ran source `31f6ff8df1e889ac0e5228f77723c6d533f1bcd9` in `/home/tongshu/acceptance/scorer-pilot-20261130` with the #381 Lite extension and the frozen combat-filtered rule hash `e6b4f6200b0a8ad58a536b844fff37cfa9e0091bf0a0b702a8982155310f2f17`. From the shipped source with that extension on `PYTHONPATH`, run the driver with `train stock`, `train scorer`, then `evaluate`. The original v38 run and the frozen maps are required.

The raw archive contains both run manifests and branch receipts, training schedules, trainer states and job receipts, plus panel endpoints, schedule and replies. Run `python recount.py` alongside the archive to reproduce the table, interval and feedback counts. Archive SHA-256 is `24fc38df2782655e9d7080d9e57845487cd9a135a469df20be2c165a41e82ab6`. [Raw evidence](raw.tar.gz) · [Recount](recount.py)
