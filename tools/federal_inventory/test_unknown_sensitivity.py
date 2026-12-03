"""Exhaustive check on a small inventory with remaining declarations fixed in count."""

import itertools
import unittest

from unknown_sensitivity import bounds_at_count, yield_bounds


class PairedBoundsTest(unittest.TestCase):
    def test_all_assignments_share_labels_between_policies(self):
        labels = ["yes", "no", "unknown", "unknown", "unknown"]
        proposed = [0.75, 0.25, 0.1, 0.2, 0.7]
        ranked = [1.0, 0.0, 0.0, 1.0, 0.0]
        known, ordered = yield_bounds(labels, proposed, ranked)
        for k in range(4):
            actual = [
                known + sum(proposed[i] - ranked[i] for i in selection)
                for selection in itertools.combinations(range(2, 5), k)
            ]
            lo, hi = bounds_at_count(known, ordered, k)
            self.assertAlmostEqual(lo, min(actual))
            self.assertAlmostEqual(hi, max(actual))
