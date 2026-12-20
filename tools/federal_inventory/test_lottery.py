"""Exact random-order checks against a separate, record-level permutation oracle."""

import itertools
import json
import math
import random
import unittest
from collections import Counter
from fractions import Fraction as F

from lottery import DEST, boundary, convolve, draw, law, metrics
from shift import Item


def oracle(values, seats, truth):
    counts = Counter()
    for order in itertools.permutations(truth):

        def hits(row, k, order=order):
            selected = sorted(order, key=lambda i: -row[i])[:k]
            return sum(truth[i] for i in selected)

        counts[hits(values[0], seats[0]) - hits(values[1], seats[1])] += 1
    return {d: F(n, math.factorial(len(truth))) for d, n in counts.items()}


def cuts(rows, seats):
    return tuple(
        boundary(
            sorted(
                [Item(i, 0, v) for i, v in enumerate(row)],
                key=lambda a: (-a.value, a.key),
            ),
            k,
        )
        for row, k in zip(rows, seats, strict=True)
    )


class TestDraw(unittest.TestCase):
    def test_every_order_of_partial_full_and_disjoint_ties(self):
        rng = random.Random(60819)
        for n in range(8):
            for _ in range(12):
                truth = {i: rng.randrange(2) for i in range(n)}
                values = [[rng.randrange(3) for _ in truth] for _ in range(2)]
                seats = [rng.randrange(n + 1), rng.randrange(n + 1)]
                a, b = cuts(values, seats)
                actual = law(a, b, truth, shared=True)
                self.assertEqual(actual, oracle(values, seats, truth))
                self.assertEqual(
                    {-k: p for k, p in actual.items()}, law(b, a, truth, shared=True)
                )
                expected = sum(k * p for k, p in actual.items())
                self.assertEqual(
                    expected,
                    sum(k * p for k, p in law(a, b, truth, shared=False).items()),
                )

    def test_one_order_can_eliminate_impossible_reversals(self):
        a, b = cuts([[2, 2], [1, 1]], [1, 1])
        self.assertEqual(law(a, b, {0: 0, 1: 1}, shared=True), {0: F(1)})
        self.assertEqual(
            law(a, b, {0: 0, 1: 1}, shared=False), {-1: F(1, 4), 0: F(1, 2), 1: F(1, 4)}
        )
        a, b = cuts([[1] * 6] * 2, [4, 2])
        self.assertEqual(
            law(a, b, dict(enumerate([1, 0, 1, 0, 1, 0])), shared=True), draw(6, 3, 2)
        )

    def test_fixed_records_can_be_on_the_other_cutoff(self):
        truth = dict(enumerate([0, 1, 1, 0, 1, 0, 0]))
        values = [[2, 2, 2, 2, 1, 1, 3], [1, 2, 2, 1, 2, 2, 2]]
        for seat in ((2, 4), (3, 5), (4, 1)):
            self.assertEqual(
                law(*cuts(values, seat), truth, shared=True),
                oracle(values, seat, truth),
            )

    def test_missing_outcomes_and_invalid_draws_do_not_silently_count_as_zero(self):
        a, b = cuts([[1, 1], [1, 0]], [1, 1])
        for labels in ({0: 1}, {0: 1, 1: None}, {0: 2, 1: 1}):
            with self.assertRaises(ValueError):
                law(a, b, labels, shared=True)
        for bad in ((1, 2, 1), (2, 1, 3), (2, 1, -1)):
            with self.assertRaises(ValueError):
                draw(*bad)
        with self.assertRaises(ValueError):
            boundary([], 1)
        with self.assertRaises(ValueError):
            metrics({0: F(1, 2)})

    def test_combining_independent_tiers(self):
        a = {-1: F(1, 2), 2: F(1, 2)}
        self.assertEqual(convolve(a, a), {-2: F(1, 4), 1: F(1, 2), 4: F(1, 4)})

    def test_overlap_draws_have_the_correct_marginals(self):
        from lottery import overlaps

        for x, y, c in ((0, 0, 10), (7, 8, 5), (10, 0, 3), (0, 6, 4)):
            for a in range(x + c + 1):
                for b in range(y + c + 1):
                    pairs = overlaps(x, y, c, a, b)
                    for j, size, seats in ((0, x + c, a), (1, y + c, b)):
                        marginal = Counter()
                        for pair, p in pairs.items():
                            marginal[pair[j]] += p
                        self.assertEqual(dict(marginal), draw(size, c, seats))

    def test_visible_reversal_and_later_coverage(self):
        shared = json.loads(DEST.read_bytes())["plans"]["Shared"]
        self.assertEqual(shared["later"]["fixed_gap"], [6, 7])
        self.assertEqual(shared["blocks"][0]["fixed"], [1, 1])
        self.assertAlmostEqual(shared["blocks"][0]["common"]["win"], 0.2093824882)
        self.assertAlmostEqual(shared["blocks"][0]["common"]["loss"], 0.4397797183)
        self.assertGreater(shared["total"]["common"]["loss"], 0)
        self.assertLess(shared["total"]["common"]["loss"], 0.00001)
        for b in [*shared["blocks"], shared["total"], shared["earlier"]]:
            for mode in ("common", "separate"):
                row = b[mode]
                ds = list(enumerate(row["mass"], start=row["low"]))
                self.assertAlmostEqual(sum(p for k, p in ds if k > 0), row["win"])
                self.assertAlmostEqual(sum(p for k, p in ds if k < 0), row["loss"])
                self.assertAlmostEqual(sum(k * p for k, p in ds), row["mean"])

    def test_replay_denominators(self):
        doc = json.loads(DEST.read_bytes())
        self.assertEqual(doc["unresolved"], 426)
        self.assertEqual(
            doc["panel"],
            {"rows": 674, "matched": 665, "changed": 3, "assignments": 512},
        )
        for name, study in doc["plans"].items():
            self.assertIn(name, {"Shared", "Reserve"})
            self.assertEqual(study["total"]["rows"], 3158)
            self.assertEqual(
                study["total"]["fixed"], [30, 13] if name == "Shared" else [29, 14]
            )
            for row in [*study["blocks"], study["total"], study["earlier"]]:
                self.assertAlmostEqual(row["common"]["mean"], row["separate"]["mean"])
                for mode in ("common", "separate"):
                    d = row[mode]
                    self.assertAlmostEqual(sum(d["mass"]), 1)
                    self.assertAlmostEqual(sum(d[x] for x in ("win", "loss", "tie")), 1)
            self.assertTrue(all(0 <= v <= 1 for v in study["later"]["common"]["win"]))


if __name__ == "__main__":
    unittest.main()
