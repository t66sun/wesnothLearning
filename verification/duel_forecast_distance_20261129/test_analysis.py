import unittest

from .analyze import BINS, credit, distance_bin


class HorizonTests(unittest.TestCase):
    def test_winner_call_and_round_edges(self):
        self.assertEqual([credit(p, w) for p,w in ((.8,1),(.8,2),(.1,1),(.1,2),(.5,2))],
                         [1, 0, 0, 1, .5])
        self.assertEqual([distance_bin(d) for d in (0,4,5,9,10,19,20,64)],
                         [b for b in BINS for _ in range(2)])
        with self.assertRaises(ValueError):
            distance_bin(-1)
