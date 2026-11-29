# Side-1 endgame predictions against Astra continuations

On Ubuntu 24.04.5 LTS, side 1 won 237 games and side 2 won 530 across 24 frozen positions with 32 combat seeds each. Of 768 scheduled starts, 767 reached natural victory and one reached the round-200 cap. Of the natural victories, 109 ended after round 30 and the latest was in round 64.

| Position-level statistic | Result |
| --- | ---: |
| Spearman rank correlation | 0.8610 |
| Map-stratified bootstrap 95% interval | [0.7108, 0.9286] |
| Mean absolute probability error | 1.88 percentage points |

The observed association is positive. The interval lies above zero. The largest absolute error occurred on hamlets-08, where the scorer predicted 64.2% and side 1 won 15/32 (46.9%).

![Predicted and observed win rates on three maps](scatter.png)

## All scheduled starts

Each row and plotted point has equal weight. Both observed rates use decided games. For 23 positions the denominator is 32. On Caves of the Basilisk 08, seed 2002836025 exhausted round 200 (Lite reports turn 201 before play). Side 1 won the other 31 starts. The estimates include all 24 positions and use precisely those 767 decided games. Twenty positions had the same winner on all 32 starts, so the overall MAE mostly describes positions with empirical rates at the extremes. See the [raw results](results.json) for each combat seed, winner, reason, final turn and decision count. The [machine-readable table and metrics](metrics.json) retain full precision.

| Position | Predicted S1 | S1 wins | S2 wins | Unresolved | Decided S1 rate | Decided S2 rate | S1 range over all starts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| hamlets-01 | 0.9999 | 32 | 0 | 0 | 1.00000 | 0.00000 | 1.00000–1.00000 |
| hamlets-02 | 0.9978 | 32 | 0 | 0 | 1.00000 | 0.00000 | 1.00000–1.00000 |
| hamlets-03 | 0.0006 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| hamlets-04 | 0.2708 | 5 | 27 | 0 | 0.15625 | 0.84375 | 0.15625–0.15625 |
| hamlets-05 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| hamlets-06 | 0.9999 | 32 | 0 | 0 | 1.00000 | 0.00000 | 1.00000–1.00000 |
| hamlets-07 | 0.0018 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| hamlets-08 | 0.6416 | 15 | 17 | 0 | 0.46875 | 0.53125 | 0.46875–0.46875 |
| caves_of_the_basilisk-01 | 0.0004 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| caves_of_the_basilisk-02 | 0.9992 | 32 | 0 | 0 | 1.00000 | 0.00000 | 1.00000–1.00000 |
| caves_of_the_basilisk-03 | 0.8643 | 26 | 6 | 0 | 0.81250 | 0.18750 | 0.81250–0.81250 |
| caves_of_the_basilisk-04 | 0.0531 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| caves_of_the_basilisk-05 | 0.0232 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| caves_of_the_basilisk-06 | 0.9945 | 32 | 0 | 0 | 1.00000 | 0.00000 | 1.00000–1.00000 |
| caves_of_the_basilisk-07 | 0.0095 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| caves_of_the_basilisk-08 | 0.9870 | 31 | 0 | 1 | 1.00000 | 0.00000 | 0.96875–1.00000 |
| ruined_passage-01 | 0.0008 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-02 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-03 | 0.0011 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-04 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-05 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-06 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-07 | 0.0003 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |
| ruined_passage-08 | 0.0000 | 0 | 32 | 0 | 0.00000 | 1.00000 | 0.00000–0.00000 |

## Frozen design and uncertainty

[Freeze commit 5f9a88c](https://github.com/t66sun/wesnothLearning/tree/5f9a88c01541a5a109d38a94617e3599638fc966/verification/endgame_freeze_20261129) predates every continuation. The side-1 prediction file had SHA-256 `d3c0b9f83da8259160c8973d57a6b5b658f921bf7adfcf7b64f21d53b2778d9e`. Eight endgames came from each map and every source game contributed one position. The manifest records the selection rule. Each seat used Astra `d64e1178c0a8af9b1b10e2626f03e7cb8ed70a5a368d3c38860d40723a903eb5`. The runners restored both ledgers and set only the future combat RNG. At capture, side 1 had more surviving units in seven positions and side 2 in seventeen. The side-1 minus side-2 unit count ranged from −23 to +16. Captures span turns 10 to 24.

Spearman uses average ranks for ties. MAE is the arithmetic mean over the 24 absolute differences between the frozen probability and the empirical side-1 rate. The percentile interval uses 10,000 bootstrap samples with seed 386. Each sample takes eight whole position rows with replacement within each of the three maps and recomputes the pooled rank correlation. There were 0 undefined replicates. The interval reflects between-position variation within these maps, conditional on the measured 32-game rates. These estimates describe frozen Astra play under the specified endgame selection and continuation rules.

## Ubuntu reproduction

The source arrived as Git archives. The release extension was built from `5059833`, with shared-object SHA-256 `73bf89d5c1ef5f1b0e1e75cd3ccca2cd5251536fc0a2f8c877f0c456a53451a8`. Rules SHA-256 was `e6b4f6200b0a8ad58a536b844fff37cfa9e0091bf0a0b702a8982155310f2f17`. The accepted scorer and frozen panel were shipped with the continuation runner at `4484887`. Analysis used `99f957b`.

```sh
panel=verification/endgame_freeze_20261129
raw=verification/endgame_validation_20261129/results.json
# Recompute the table, interval, MAE and plot from the published outcomes.
python -m learning.endgame_metrics "$panel" "$raw" /tmp/endgame-analysis-new
# Original game command, with the release extension and frozen rule package.
python -m learning.endgame_play "$panel" work results.json --workers 8
```
