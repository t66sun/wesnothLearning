# Default Lite duel PPO recipe

Ubuntu `cpuServer` verified that a new run defaults to `scorer` and its scheduled Lite duel PPO jobs use the scorer reward formula. The schedule check covered both engines, all three formats, and teacher, PPO and DAgger refresh jobs. The CLI also accepted explicit `stock`, and resuming a pre-recipe manifest preserved the saved configuration.

The test-only commit `ddf33a574ba273a4758ea173b7df276a6342a3a6` failed the default CLI and scheduled reward assertions. Commit `fe98da29e1c6487380d040d76a9c11c9b310bace` passed all 55 tests in 9.699 s. Each commit was shipped with `git archive`. The default combat-filtered rules SHA-256 was `e6b4f6200b0a8ad58a536b844fff37cfa9e0091bf0a0b702a8982155310f2f17`.

```sh
python -m unittest tests.v5.test_lite_default tests.v5.test_training_turn_limit \
  tests.v5.test_finite_score tests.v5.test_duel_paired_ppo tests.v5.test_pipeline_schedule
```

This check covers configuration and reward routing. The [matched pilot](../scorer_pilot_20261130/REPORT.md) records the measured playing-strength contrast.
