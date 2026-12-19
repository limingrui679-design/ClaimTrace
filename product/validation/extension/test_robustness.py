"""Brute force small knapsacks, then check the frozen paired margins independently."""

import csv
import json
import random
import unittest
from collections import Counter
from itertools import combinations

from robustness import HERE, Support, histogram, knapsack, product, tier_check


class Ties(unittest.TestCase):
    def test_all_subsets(self):
        rng = random.Random(991)
        for _ in range(160):
            rows = [
                (rng.choice([8, 16, 24]), rng.randrange(5), rng.randrange(2))
                for _ in range(rng.randrange(10))
            ]
            budget = rng.randrange(0, 80)
            grouped = Counter()
            optimum = (-1, -1)
            for k in range(len(rows) + 1):
                for chosen in combinations(rows, k):
                    if sum(t for t, _, _ in chosen) > budget:
                        continue
                    key = sum(g for _, g, _ in chosen), k
                    if key > optimum:
                        optimum = key
                        grouped.clear()
                    if key == optimum:
                        grouped[sum(y for _, _, y in chosen)] += 1
            expected = Support(
                *optimum,
                grouped.total(),
                sum(z * c for z, c in grouped.items()),
                min(grouped),
                max(grouped),
            )
            self.assertEqual(knapsack(rows, budget), expected)
            self.assertEqual(tier_check(rows[::-1], budget), expected)
            self.assertEqual(histogram(rows, budget), grouped)
            flipped = [(c, v, 1 - y) for c, v, y in rows]
            self.assertEqual(
                histogram(flipped, budget),
                Counter({optimum[1] - z: n for z, n in grouped.items()}),
            )
            self.assertEqual(knapsack(flipped, budget)[:3], expected[:3])

    def test_pair_products(self):
        self.assertEqual(product({3: 2, 4: 1}, {2: 4, 3: 1}, -1), {0: 2, 1: 9, 2: 4})

    def test_shared_cases_cancel(self):
        with (HERE / "frozen.csv").open() as f:
            rows = list(csv.DictReader(f))
        profiles = json.loads((HERE / "robustness.json").read_bytes())["profiles"]
        for key, val in profiles.items():
            delta = [int(x[key + " Score"]) - int(x[key + " Influence"]) for x in rows]
            q = val["pending"]
            self.assertEqual(q["margin"], [-delta.count(-1), delta.count(1)])
            self.assertEqual(q["distinct"], len(delta) - delta.count(0))
            for name, a in q["agencies"].items():
                subset = [r for r in rows if r["agency"] == name]
                self.assertEqual(a["n"], len(subset))
                counts = Counter(
                    (r[key + " Score"], r[key + " Influence"]) for r in subset
                )
                self.assertEqual(
                    [a["score_only"], a["influence_only"], a["overlap"]],
                    [counts["1", "0"], counts["0", "1"], counts["1", "1"]],
                )


if __name__ == "__main__":
    unittest.main()
