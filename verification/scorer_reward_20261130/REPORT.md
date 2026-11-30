# Periodic duel scorer reward

On Ubuntu, source `a62d006c92dbea89976b3ce58c33f9e3db990585` passed all 28 checks in `python -m unittest tests.v5.test_finite_score tests.v5.test_duel_paired_ppo tests.v5.test_endgame_score`. The real Lite boundary fixture used synthetic Fighter rules and a controlled sequence of side-1 forecasts (0.5, 0.7, 0.4, 0.4, 0.6). The frozen scorer fixture separately reproduced 0.53565367 on its saved example.

The stored side-1 PPO steps gained 0.010, lost 0.015 and gained 0.010. The terminal paid back 0.005. Side 2 received the opposite signs. A first-round victory contributed zero. A cut after round 18 retained −0.005 at bootstrap. The callback received the existing public decision, and the per-game receipt contained only nonzero intermediate deltas.

The test-only parent `e37953d` rejected the scorer formula in all four cases. The first integrated run passed the two full trajectories and caught a reused sequence ID in the two remaining fixtures. Distinct fixture IDs resolved the collision. The Ubuntu checkout was provisioned by git archive and reused the #381 compiled extension with identical engine source. [Passing log](ubuntu.log) · [Test-only parent](before.log)
