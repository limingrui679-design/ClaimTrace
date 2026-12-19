"""Offline checks. Run with python -B test_revisions.py."""

import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import revisions as r


def exhaustive(items, budget):
    """Independently enumerate every feasible subset and every shared label assignment."""
    selected = []
    for flags in itertools.product((0, 1), repeat=len(items)):
        ix = [i for i, b in enumerate(flags) if b]
        if sum(items[i][0] for i in ix) <= budget:
            selected.append(((sum(items[i][1] for i in ix), len(ix)), ix))
    best = max(obj for obj, _ in selected)
    missing = [i for i, (_, _, y) in enumerate(items) if y is None]
    ranges = []
    for mask in range(1 << len(missing)):
        y = [v for _, _, v in items]
        for j, i in enumerate(missing):
            y[i] = (mask >> j) & 1
        hits = [sum(y[i] for i in ix) for obj, ix in selected if obj == best]
        ranges.append((min(hits), max(hits)))
    return best, ranges


class TestRevisions(unittest.TestCase):
    def test_envelopes(self):
        rng = random.Random(2401)
        for _ in range(160):
            budget = rng.randrange(0, 17)
            items = [
                (rng.choice([2, 4, 6]), rng.randrange(4), rng.choice([0, 1, None]))
                for _ in range(rng.randrange(9))
            ]
            self.assertEqual(r.envelopes(items, budget), exhaustive(items, budget))

    def test_one_shared_unknown_cannot_reverse_the_result(self):
        rows = {
            1: {"old": "H", "new": ""},
            2: {"old": "N", "new": "H"},
            3: {"old": "H", "new": "P"},
        }
        self.assertEqual(r.bounds(rows, {1, 2}, {1, 3})["later"], [1, 1])
        best, states = r.envelopes([(1, 9, None), (1, 0, 1)], 1)
        self.assertEqual(best, (9, 1))
        self.assertEqual(states, [(0, 0), (1, 1)])

    def test_repeated_keys_and_reused_ids(self):
        a = ("101", "Use case", "Unit", "Problem", "Benefits", "N")
        b = ("102", "Use case", "Unit", "Problem", "Benefits", "H")
        for rule in ("title", "education"):
            self.assertEqual(r.link({1: a}, {2: a, 3: b}, rule), {})
            self.assertEqual(r.link({2: a, 3: b}, {1: a}, rule), {})
        self.assertEqual(r.link({1: a}, {2: a, 3: a}, "stable"), {})
        self.assertEqual(r.link({1: a}, {2: ("101", "Renamed", *a[2:])}, "stable"), {})
        self.assertEqual(
            r.link({1: a}, {2: ("101", a[1], "Other", *a[3:])}, "stable"), {}
        )

    def test_blind_match_then_check_id(self):
        a = ("101", "Case", "Office", "Purpose", "Expected outcome", "H")
        b = ("102", "Case", "Office", "New", "Expected\n outcome", "P")
        self.assertEqual(r.link({1: a}, {2: b}, "education"), {1: 2})
        self.assertEqual(r.link({1: a}, {2: b}, "stable"), {})
        edits = (*a[:3], "New", "Expected outcome", "P")
        self.assertEqual(r.link({1: a}, {2: edits}, "stable"), {1: 2})
        self.assertEqual(r.link({1: a}, {2: edits}, "literal"), {})
        status = (*a[:5], "N")
        for rule in r.POLICIES:
            self.assertEqual(r.link({1: a}, {2: status}, rule), {1: 2})
        no_text = (*a[:4], "", "N")
        self.assertEqual(r.link({1: no_text}, {2: no_text}, "education"), {})

    def test_changed_ledger(self):
        with self.assertRaisesRegex(ValueError, "Ledger changed"):
            r.panel(r.LEDGER.read_bytes() + b" ", {})


if __name__ == "__main__":
    unittest.main()
