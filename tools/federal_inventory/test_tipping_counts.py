import itertools
import unittest
from fractions import Fraction

from tipping_counts import bounds_by_count, classify, ranges


class AllCountsTest(unittest.TestCase):
    def test_count_conditioned_bounds_are_sharp_including_ties(self):
        half = Fraction(1, 2)
        labels = ["yes", "no", "unknown", "unknown", "unknown"]
        hybrid = [half, 0, half, 0, half]
        ranked = [1, 0, 0, 1, 0]
        bounds = list(bounds_by_count(labels, hybrid, ranked))
        for k, endpoints in enumerate(bounds):
            yields = [
                half - 1 + sum(hybrid[i] - ranked[i] for i in group)
                for group in itertools.combinations((2, 3, 4), k)
            ]
            self.assertEqual(endpoints, (min(yields), max(yields)))
        expanded = [
            label for lo, hi, label in ranges(bounds) for _ in range(lo, hi + 1)
        ]
        self.assertEqual(expanded, list(map(classify, bounds)))
        self.assertEqual(classify((0, 0)), "tie")
        self.assertEqual(classify((0, 1)), "assignment dependent or tie")
