# Frozen Astra duel endgames

On Ubuntu, source `51290b8` generated 24 nonterminal games (eight per map), 768 future starts, and 24 side-1 predictions before any continuation. The three boards are Hamlets, Caves of the Basilisk and Ruined Passage. The selection rule and excluded-prefix counts are in [manifest.json](manifest.json). Each accepted source stopped immediately at capture. These source games and positions are reserved for evaluation. Twelve positions reached the designated leader HP threshold and twelve qualified on turn 24.

Each gzip file holds the full Lite snapshot, including its rules, combat state, fog knowledge and both Lua memory ledgers. Position IDs identify the board and independent source slot. The manifest pins both players, per-position rule and map hashes, faction order, source seed, turn, side to move and canonical referee digest. The benchmark permits natural victories through round 200 and records a surviving pair as unresolved. The two-seed restore check compared the entire engine and host snapshot after normalizing only `game.combat_rng`.

```sh
python -m learning.endgame_freeze NEW_DIRECTORY --workers 8
python -m learning.endgame_score verification/endgame_freeze_20261129/hamlets-01.json.gz
```

The release extension was built on Ubuntu from `5059833` with `maturin build --release --offline -m engine_lite/Cargo.toml`. The rule package is `1.18.8-combat-filtered`. The [prediction file](predictions.json) has SHA-256 `d3c0b9f83da8259160c8973d57a6b5b658f921bf7adfcf7b64f21d53b2778d9e`. The [schedule](schedule.json) has SHA-256 `7843cda852c50016c3c1a25ee64f6efb870d7afe3f555492871be2105e3c39d8`.
