# How far ahead does the frozen Astra duel scorer predict?

Astra's final winner could be called with 96.4% accuracy from the original endgames (median two rounds before victory). At the start of turn 8, a median of 16 rounds out, accuracy was 69.4% and rank correlation was 0.638. Probability estimates at that stage missed the measured win rates by 25.57 percentage points on average. At turn 4, a median of 19 rounds out, the scorer achieved 57.7% accuracy against 60.0% for a fixed side-2 call. Its rank interval included zero.

Ubuntu finished 1,536 new continuations. Six turn-4 starts and five turn-8 starts reached the round-200 cap, alongside one archived endgame start. All 72 positions had decided games.

## Paired landmarks

| Forecast taken | Rounds until victory, median [Q1, Q3] | Decided / 768 | Winner accuracy | Always pick side 2 | Win-rate MAE | Spearman ρ [95% interval] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Start of turn 4 | 19 [15, 24] | 762 | 57.7% | 60.0% | 32.28 pp | 0.151 [-0.237, 0.506] |
| Start of turn 8 | 16 [12, 20] | 763 | 69.4% | 59.4% | 25.57 pp | 0.638 [0.338, 0.806] |
| Original endgame | 2 [1, 5] | 767 | 96.4% | 69.0% | 1.88 pp | 0.861 [0.711, 0.929] |

Winner accuracy first credits each decided game when the scorer favors the winning side (half credit at exactly 0.5), then averages within position and equally over the 24 positions. The fixed side-2 call uses the same weights. MAE measures absolute error against each position's decisive-only side-1 win rate. Spearman uses average ranks for ties. The percentile intervals use 10,000 resamples of whole sources within map, conditional on the measured seed outcomes.

| Later landmark minus earlier landmark | Accuracy difference [95% interval], pp | MAE difference [95% interval], pp |
| --- | ---: | ---: |
| Endgame minus turn 8 | 26.9 [15.9, 39.1] | -23.7 [-30.2, -17.4] |
| Turn 8 minus turn 4 | 11.7 [-5.3, 29.2] | -6.7 [-13.7, 0.5] |

Stage differences use the same eight resampled source IDs per map in both landmarks. One percentage point (pp) is 0.01 on the probability scale.

## Realized distance to victory

Each cell gives decided-game accuracy, followed by the number of games and contributing sources. The round difference is final round minus forecast round, so a victory later in the forecast round counts as zero. These groups are assigned after the game ends. Their composition can change with the outcome and board.

| Rounds remaining | Turn 4 | Turn 8 | Original endgame |
| --- | ---: | ---: | ---: |
| 0-4 | No decided games | 80.0% (5 / 2) | 100.0% (570 / 21) |
| 5-9 | 58.6% (29 / 10) | 87.5% (80 / 16) | 100.0% (102 / 13) |
| 10-19 | 65.3% (403 / 24) | 71.7% (463 / 24) | 76.4% (55 / 6) |
| 20+ | 47.9% (330 / 24) | 58.1% (215 / 21) | 62.5% (40 / 5) |

Among turn-8 forecasts whose games actually lasted at least 20 more rounds, accuracy was 58.1% compared with 57.2% for the fixed side-2 call. From turn 4 the corresponding rates were 47.9% and 64.2%. On these maps the turn-8 position often established a useful ordering while the eventual win probability still had substantial error. The observed remaining-round distributions overlap. They support a stage comparison rather than a universal cutoff at a particular round.

## Scope and reproduction

The 24 source games were enrolled for the original late-position benchmark on Hamlets, Caves of the Basilisk and Ruined Passage (eight each). The earlier starts use the same selected sources, maps and faction assignments. The panel therefore describes games that qualified for the original endgame sample. At turns 4 and 8 the snapshot precedes side 1's first action of that round. Late snapshots follow the original leader-injury or turn-24 rule and can occur on either seat's turn. All 24 source replays reached the archived endgame with its original full snapshot hash.

Ubuntu captured the 48 earlier snapshots at `ae19a72`. Commit `293cdea` sealed them, the predictions and schedule before any new continuations. Prediction SHA-256 was `6ce0abaa049bddd9095fdd0727e6c30dfe3f80fa3c355c739afd837fff410ef1`. Each landmark reuses the 32 scheduled combat seeds of its source and restores both player memories. The scorer was `material-leader-v1`. Both seats ran Astra source `d64e1178c0a8af9b1b10e2626f03e7cb8ed70a5a368d3c38860d40723a903eb5` with the original release extension and rules. Continuations run through natural victory or the end of round 200.

The [blind panel](early/manifest.json), [predictions](early/predictions.json), [new raw results](early-results.json) and [recount](summary.json) give the position IDs, per-seed outcomes, unresolved pairs and per-position rates. The comparison uses the [archived endgame outcomes](../endgame_validation_20261129/results.json). Distinct Git archives of the implementation, sealed inputs and analysis were extracted on Ubuntu. Run from the repository root with its release Lite extension and frozen combat-filtered rule package.

```sh
study=verification/duel_forecast_distance_20261129
python -m verification.duel_forecast_distance_20261129.analyze "$study/early-results.json"
python -m unittest verification.duel_forecast_distance_20261129.test_analysis tests.v5.test_endgame_metrics
# Commands for freezing new snapshots and replaying the published early starts.
python -m verification.duel_forecast_distance_20261129.freeze new-panel
python -m learning.endgame_play "$study/early" new-work new-results.json --workers 8
```
