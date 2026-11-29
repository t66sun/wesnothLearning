# Arena2 training share and held-out duel score

Keep the 50% Arena2 recipe. At 1,080 training games per cell, reducing Arena2 to 20% scored 1.42 percentage points below contemporaneous stock PPO. At the same budget ceiling, the final treatment checkpoints scored 5.86 points below stock. Both paired intervals include zero. The three final training-seed differences all favor stock, and the supplemental interval's upper bound is +1.48 points. The treatment missed the prespecified targets of +5 points over stock and +10 points over v38 with positive lower bounds.

## Official scores

| Policy | Primary W/D/L | Primary score | Final W/D/L | Final score |
| --- | ---: | ---: | ---: | ---: |
| 20% Arena2 PPO | 192/52/296 | 38.77% | 180/58/302 | 36.91% |
| 50% Arena2 PPO | 201/48/291 | 40.19% | 214/51/275 | 42.78% |
| Frozen 083 | 68/19/93 | 41.30% | 68/19/93 | 41.30% |
| Qualified BC v38 | 64/18/98 | 38.89% | 64/18/98 | 38.89% |

Each PPO arm contributes 540 games per endpoint. Each frozen reference contributes the same 180 games at both endpoints. Every recorded draw reached the turn cap, and all cap outcomes were draws.

| Paired difference in percentage points [95% interval] | Primary | Final |
| --- | ---: | ---: |
| 20% minus 50% | −1.42 [−8.15, +5.37] | −5.86 [−13.15, +1.48] |
| 20% minus 083 | −2.53 [−9.14, +4.26] | −4.38 [−11.60, +2.78] |
| 20% minus v38 | −0.12 [−7.16, +7.04] | −1.98 [−9.07, +4.88] |
| 50% minus v38 | +1.30 [−5.86, +8.21] | +3.89 [−5.12, +12.96] |
| 083 minus v38 | +2.41 [−5.93, +10.74] | +2.41 [−5.93, +10.74] |

| 20% minus 50%, by map [95% interval] | Primary | Final |
| --- | ---: | ---: |
| reserve_fords | +2.96 [−9.26, +15.19] | −11.30 [−21.30, −1.30] |
| reserve_hills | −4.26 [−14.63, +7.59] | −6.67 [−20.00, +7.59] |
| reserve_woods | −2.96 [−16.48, +10.74] | +0.37 [−10.93, +12.22] |

The differences by training history (202611271, 202611272, 202611273) were −4.63, +3.33, −2.96 points at the common milestone and −11.67, −4.44, −1.48 points at completion. The largest final gap was on the fords map. The woods map gave nearly the same score to each recipe. These map-specific intervals are descriptive. [Primary scores and map/seed breakdown](primary-score.json) · [Final scores and map/seed breakdown](final-score.json)

Under these limits the extra native layouts supplied more decisions per training game and reduced game throughput. The joint change in exposure and training workload did not deliver the intended score gain. The experiment cannot apportion the final gap between particular added layouts and additional training batches. Frozen 083 scored 2.41 points above v38 on the shared positions, with a paired interval of [−5.93, +10.74]. Its retrospective selection and this interval limit claims of a reproducible advantage.

## Design and budgets

All six Ubuntu training runs used the same qualified v38 initializer, fresh Adam, stock PPO loss, historical-action rehearsal, λ = 0.95, eight-game batches and fixed Astra. Three paired seeds preserved the faction, seat, combat and policy-sampling streams. In each 40-game group the treatment replaced 12 of the 20 Arena2 slots with four each on Fallenstar Lake, Sulla's Ruins and Ur-Thorodor. Both groups retained the other 20 slots on The Freelands, Weldyn Channel and Sablestone Delta.

Each cell had a 14,100-second admission window, a 14,400-second hard limit and a 1,400-game target. All six exited normally. The preregistered primary endpoint was the last complete 40-game milestone reached by every cell. At 1,080 games per cell, the 20% mix used 216 Arena2 games and 108 games on each added map. The 50% mix used 540 Arena2 games. Each arm played 180 games per original native map per seed. Treatment averaged 223.7 minutes to the common milestone and stock averaged 172.4 minutes, a 29.7% increase. Treatment collected 493,667 fresh eligible decisions across the three prefixes and stock collected 329,770, a 49.7% increase.

| Training seed | 20% final games | 20% Arena2 games | 20% final version | 50% final games | 50% Arena2 games | 50% final version |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 202611271 | 1,160 | 232 | 183 | 1,400 | 700 | 213 |
| 202611272 | 1,144 | 225 | 181 | 1,400 | 700 | 213 |
| 202611273 | 1,112 | 220 | 177 | 1,400 | 700 | 213 |

The treatment finished 3,416 training games across seeds, 18.7% fewer than stock's 4,200. Partial final groups account for the realized 19.82% Arena2 share. The primary checkpoint was version 173 in all six cells. Final weights were chosen by completed work before supplemental play.

Each policy faced the same frozen Astra on three synthetic Lite maps held out from training. Each map used 30 ordered nonmirror faction pairs and both learner seats, giving 180 positions per policy. Greedy policies played the 30-turn official task. The normalized score is (3 × wins + draws) / (3 × games). Paired 95% intervals use 10,000 bootstrap draws across three matched training histories and paired-seat roster blocks within each fixed map, with RNG seed 2026111753. The maps are held fixed, so these intervals quantify uncertainty on these maps. Frozen 083 and v38 each have one observed outcome per position. Their 360 outcomes are shared across both endpoint comparisons.

The primary evaluation played 1,440 games. The supplemental evaluation played 1,080 additional games using the final weights on the same positions. These are two endpoint comparisons on a shared panel. [Primary protocol](https://github.com/t66sun/wesnothLearning/issues/374#issuecomment-7221744280) · [Supplemental freeze](https://github.com/t66sun/wesnothLearning/issues/374#issuecomment-7251045506)

## Reproduction

Training adapter `ab28231bab490b5af226319db6437d9a45b39cd0` ran on the frozen #306 Ubuntu runtime. The primary scorer at `c0e9a9d` verified the opponent package against the rollout teacher lineage. The supplemental evaluator used `09f5a406f2a1904dce64ebbff1d8fe60ec84be76`. Its inputs and checkpoint file and parameter hashes are in `panel/freeze.json` inside the supplemental archive. The rules SHA-256 was `e6b4f6200b0a8ad58a536b844fff37cfa9e0091bf0a0b702a8982155310f2f17`. The Astra package SHA-256 was `2a216c96081990621dc15772e9de1bf40e4f5f451223fe52e5b20625464dc933`.

The [primary archive](primary-raw.tar.gz) includes the training manifests, checkpoint ledger, matched rollout schedules, outcomes, training histories and complete primary score panel. The [supplemental archive](final-raw.tar.gz) includes the freeze, full schedule, active jobs, 1,080 new terminal replies, score and timing. Both recounts run with the Python standard library from the repository root.

```sh
d=verification/ppo_map_final_20261129
python3 verification/ppo_map_coverage_20261127/audit.py "$d/primary-raw.tar.gz"
python3 "$d/recount.py" "$d/primary-raw.tar.gz" "$d/final-raw.tar.gz"
```

The independent recounts matched every map-by-policy outcome tally and all 20 paired intervals for each endpoint. [Primary recount](primary-recount.json) · [Final recount](final-recount.json) · [Final training workload](primary-work.json)
