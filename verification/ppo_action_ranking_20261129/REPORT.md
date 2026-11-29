# A paired test of PPO's second-ranked action

Keep the current duel PPO action ranking. When PPO's first two distinct legal actions were close and v38 preferred the runner-up, choosing the runner-up gained one official point across 24 matched games. The mean difference was +1.39 percentage points (paired 95% interval −6.94 to +12.50). Two games improved, two deteriorated and 20 retained their original win/draw/loss result. The rule missed the prespecified criterion for a ranking-training trial. [Frozen rule and decision criterion](https://github.com/t66sun/wesnothLearning/issues/376#issuecomment-7251605850)

## How often the rule applied

The source was the #355 archive of sampled PPO duels against frozen Astra. Removing all 17 original games with a previously tested #360 alternative left 55 games. We checked every eighth learner decision up to the 192nd in each game. PPO had to rank the first distinct public intent strictly above the second, give the second at least half the probability of the first, and disagree with v38 about their order. Both models saw only the legal public row and their public recurrent prefix. The slate used the first qualifying position in each game and sampled up to eight games per history by a frozen hash of the game ID. The recorded action and winner did not determine selection.

| Frozen PPO history | Probes with signal / probes | Games with signal / games | Games tested | Improved / worsened / same | Mean change (pp) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 081 | 49 / 348 | 17 / 17 | 8 | 1 / 0 / 7 | +4.17 |
| 082 | 44 / 376 | 16 / 19 | 8 | 0 / 2 / 6 | −12.50 |
| 083 | 41 / 396 | 19 / 19 | 8 | 1 / 0 / 7 | +12.50 |
| All | 134 / 1,120 | 52 / 55 | 24 | 2 / 2 / 20 | +1.39 |

The signal appeared in 11.96% of inspected decisions and in 94.55% of these games. PPO's first choice produced 4 wins, 5 draws and 15 losses (17/72 possible points). The runner-up produced 4 wins, 6 draws and 14 losses (18/72). Weighting each history's measured effect by its number of games with a signal gives an estimated +1.97 pp across the 55 archived games, with a 95% interval of [−6.06, +12.50]. This estimate compares the two interventions at the first qualifying probe, assigning zero difference to games without a signal. It uses sampled estimates for untested games.

## The four changed outcomes

| History and map | Learner turn | First choice → runner-up | Official points |
| --- | ---: | --- | ---: |
| 081, Fallenstar Lake | 4 | Same move from (8,4) to (11,7), switching from partial to full movement | 0 → 1 |
| 082, Weldyn Channel | 8 | Recruit the same Goblin Spearman at (15,4) instead of (16,3) | 1 → 0 |
| 082, Fallenstar Lake | 9 | Move the unit at (2,6) to (8,6) instead of moving (7,8) to (13,8) | 3 → 1 |
| 083, Weldyn Channel | 2 | Move the unit at (16,3) to (22,5) instead of (19,7) | 0 → 3 |

Each action pair started at the same referee snapshot with identical combat RNG and learner sampling state. After forcing one move, both branches resumed the same frozen sampled policy and opponent through an official 30-turn terminal. The archived learner chose the first action in 10 cases, the second in 10, and a third action in four. Each of the 28 forced variations had its own complete baseline replay and identical-action restore control. All 28 controls matched the archived terminal and public trace with zero maximum action log-probability error. Ubuntu used four workers for 397.75 seconds of execution and zero optimizer updates.

The primary interval resampled whole games within each of the three fixed histories 10,000 times with seed 20261129376, then averaged the three history effects equally. Two histories had positive estimates, but the lower bound crossed zero. Each comparison used one paired future per game. The observed result measures one public override rule under sampled continuations. It leaves the repeatability of individual wins and the value of other retained actions open. [Machine-readable effects](score.json) · [Frozen cases, raw terminals and control receipts](traces.tar.gz)

## Reproduction

The frozen experiment ran from commit `a7da5f5d66d86f69fd215b35ae3ea81b12a4fb69` using the pinned #306 runtime and #355 archive. The launch SHA-256 is `b7a3e6bd8831f1186b736177990dcd021fa485856c9ad9dea88c8bdbe31905f6`. It records the source archive, three checkpoint identities, original data and exact cases. The prior intervention and restore proof are documented in the [#360 report](../ppo_action_headroom_20261115/REPORT.md).

Recount the official terminals and bootstrap intervals from the repository root using the Python standard library. The raw bundle SHA-256 is `2eed88c6d178b17ad04a0b153852461c09ab9d916ac6d6f50726b4caf1f38f96`. The score JSON SHA-256 is `50cdcedd739eed6c9cfce6b6358e0903c12700d2f3de070bffba0430e11b63a5`.

```sh
exp=verification/ppo_action_ranking_20261129
out=$(mktemp -d)
tar -xzf "$exp/traces.tar.gz" -C "$out"
tar -xOzf verification/ppo_diag_capture_20261115/capture-metadata.tar.gz results.jsonl > "$out/results.jsonl"
python3 "$exp/score.py" "$out/panel" "$out/results.jsonl" > "$out/score.json"
cmp "$out/score.json" "$exp/score.json"
```
