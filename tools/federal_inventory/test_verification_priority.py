import itertools
import unittest
from statistics import mean

from verification_priority import residual_width


class VerificationPriorityTests(unittest.TestCase):
    def test_minimum_and_uniform_mean_by_assignment_and_subset_enumeration(self):
        weights = [-0.7, -0.04, 0, 0.21, 0.43]
        for n in range(len(weights) + 1):
            widths = []
            for selected in itertools.combinations(range(len(weights)), n):
                unknown = [v for i, v in enumerate(weights) if i not in selected]
                scores = [
                    sum(d * v for d, v in zip(labels, unknown))
                    for labels in itertools.product([0, 1], repeat=len(unknown))
                ]
                widths.append(max(scores) - min(scores))
            full, targeted, uniform = residual_width(weights, n)
            self.assertAlmostEqual(full, sum(map(abs, weights)))
            self.assertAlmostEqual(targeted, min(widths))
            self.assertAlmostEqual(uniform, mean(widths))
        self.assertEqual(residual_width([], 0), (0, 0, 0))
        with self.assertRaises(ValueError):
            residual_width(weights, len(weights) + 1)
