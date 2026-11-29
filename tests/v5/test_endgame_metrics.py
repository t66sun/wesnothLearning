import unittest

from learning.endgame_metrics import metrics, position_table, spearman


class EndgameMetricsTests(unittest.TestCase):
    def test_ties_and_map_resampling(self):
        self.assertAlmostEqual(spearman([1, 1, 2, 3], [2, 2, 1, 3]), 1 / 3)
        table = [dict(map=m, predicted=p, decisive_rate1=q) for m,p,q in
                 [("a", 0.1, 0.25), ("a", 0.1, 0.25), ("b", 0.7, 1.0), ("b", 0.7, 1.0)]]
        summary = metrics(table, repetitions=100)
        self.assertAlmostEqual(summary["mae"], 0.225)
        self.assertAlmostEqual(summary["spearman"], 1)
        self.assertEqual(summary["undefined_replicates"], 0)
        for bound in summary["stratified_95"]:
            self.assertAlmostEqual(bound, 1)

    def test_unresolved_and_duplicate_pairs(self):
        pos = [dict(position_id="a", map="m"), dict(position_id="b", map="m")]
        preds = [dict(position_id=r["position_id"], p_win_side1=.75) for r in pos]
        schedule = [dict(position_id=r["position_id"], combat_seed=s) for r in pos for s in range(32)]
        raw = [dict(pair, winner=None, status="unresolved", termination_reason="turn_limit")
               for pair in schedule]
        for row in raw[:8]:
            row.update(winner=1, status="decided", termination_reason="victory")
        table = position_table(dict(positions=pos), preds, schedule, raw)
        self.assertEqual(table[0]["all_starts_range1"], [.25, 1])
        self.assertEqual(table[0]["decisive_rate1"], 1)
        self.assertIsNone(table[1]["decisive_rate2"])
        summary = metrics(table, repetitions=10)
        self.assertIsNone(summary["spearman"])
        self.assertEqual(summary["positions_estimated"], 1)
        self.assertEqual(summary["mae"], .25)
        with self.assertRaises(ValueError):
            position_table(dict(positions=pos), preds, schedule, raw[:-1]+[raw[0]])
