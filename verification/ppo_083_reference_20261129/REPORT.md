# Frozen 083 as a duel PPO reference

Keep 083 as a named historical comparator. Use qualified BC v38 to measure improvement over initialization and contemporaneous standard PPO to measure the benefit of changing the training recipe. The shared independent-map results support neither a reproducible advantage for 083 nor its promotion to strongest reference.

## Matched results

Frozen 083 scored 41.30% (68 wins, 19 draws, 93 losses). Each policy faced the same Astra opponent on the same 180 positions across three reserved synthetic Lite maps. Higher scores favor the learner. A positive difference in the table favors 083.

| Comparator | Wins / draws / losses | Official score | 083 minus comparator (pp) | Paired 95% interval (pp) |
| --- | ---: | ---: | ---: | ---: |
| Qualified v38 | 64 / 18 / 98 | 38.89% | +2.41 | [−5.93, +10.74] |
| Standard PPO at 1,080 training games | 201 / 48 / 291 | 40.19% | +1.11 | [−5.99, +8.21] |
| Standard PPO at completion (1,400 training games) | 214 / 51 / 275 | 42.78% | −1.48 | [−10.00, +6.85] |

Each standard PPO row pools three fresh training seeds with 180 positions apiece. Each frozen reference contributed 180 distinct outcomes overall. Both stock comparisons reuse the same 083 outcomes and positions. All differences and intervals come directly from matched outcomes. Each fixed map contributes 30 ordered faction pairs, each with both seats. The #374 bootstrap draws 10,000 samples across fresh stock training histories and paired-seat blocks within each map. For the two frozen policies only the block sampling changes the estimate. Score is (3 × wins + draws) / (3 × games). [Scores, per-seed contrasts and map intervals](comparison.json)

## What transferred

083 had the largest of three observed PPO gains over v38 on the previous #369 panel (+8.33 pp across 72 positions). Choosing the top history after observing those results can overstate its typical gain. On the reserved maps the gain was +2.41 pp. Relative to final stock PPO, the per-map differences were −3.15 pp on fords, −2.22 on hills and +0.93 on woods. The interval spanning zero leaves the ranking unresolved. These estimates describe the three fixed layouts and the frozen opponent. [Earlier greedy results](../ppo_greedy_replication_20261127/REPORT.md) · [Shared panel design and raw outcomes](../ppo_map_final_20261129/REPORT.md)

## Identity and scope

The reference was fixed in #374 before play and identified again before the direct #375 recount. It is #306 history 202611083, λ = 0.95, version 219, file `wall.pt`. Ubuntu verified the checkpoint, the original #369 greedy export and the compact-panel export. Both exports have byte-identical `model.pt` and duel weights. The Lua sources match after normalizing the add-on name and the version label. Both use greedy selection. [Frozen #375 comparison](https://github.com/t66sun/wesnothLearning/issues/375#issuecomment-7251509916) · [Original export manifest](../ppo_mode_interaction_20261115/mode-launch.json)

| Identity | SHA-256 |
| --- | --- |
| Checkpoint file | `1001f23625924cb96a2a9c9e27cda37a7832d9f0b7b9b8f799c019dc261c728f` |
| Model parameters | `ba0097088d1732f9acdcbba0b558583ededfd969df21d7773524238c935790c5` |
| Greedy model.pt | `518018ca89985641a21186607d41b77a4627267adb1a93ea2ea369ae3b7f8f0d` |
| Exported Lua duel weights | `7826b8a91c3958f7e48910bdb5d3dbed3942df9f8c3fad77a29f8cdffc51900e` |

The #369 learner used full candidates. All comparisons above use the #374 compact scoring path. Maps, rosters, seeds and the scoring path changed between panels, so the change from +8.33 to +2.41 pp cannot be attributed to maps alone. This assessment reused archived outcomes with zero new games and zero optimizer updates.

## Reproduction

The Ubuntu acceptance host ran commit `dc7562beae337d8f0c4e142ffbd13244ac4aabc8` against the original immutable exports and the two raw archives committed with #374. From the extracted source root, run the command below. The output SHA-256 is `394b0d90264a0f2de1fd0a5f4e7b41fe7a51318fa029c43d0e2013abbcf1011a`.

```sh
bash verification/ppo_map_coverage_20261127/execute.sh ../ppo_083_reference_20261129/compare
```
