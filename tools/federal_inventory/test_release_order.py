"""Compare agency planning with individual records and known optima."""

import csv
import json
import unittest

from release_order import EXT, OUT, evidence, run, solve, widths


class OrderTest(unittest.TestCase):
    def test_individual_declarations(self):
        impacts, _, _ = evidence()
        with (EXT / "frozen.csv").open() as f:
            rows = list(csv.DictReader(f))
        for i in range(128):
            asked = {a for j, a in enumerate(impacts) if (i >> j) & 1}
            for failed in [False, True]:
                possible = [None, *asked] if failed else [None]
                widest = 0
                for missing in possible:
                    for name in ("Flat", "Compare", "Search"):
                        signs = [
                            int(r[name + " Score"]) - int(r[name + " Influence"])
                            for r in rows
                            if r["agency"] not in asked or r["agency"] == missing
                        ]
                        widest = max(widest, signs.count(-1) + signs.count(1))
                self.assertEqual(widest, widths(impacts, asked, failed)[0])

    def test_three_agencies(self):
        # A covers four errors on one schedule. B and C are perfectly balanced.
        v = {"A": (4, 0, 0), "B": (2, 2, 2), "C": (2, 2, 2)}
        out = solve(v, {a: 4 for a in v})
        self.assertEqual(out["fixed_budget_optima"][0], [8, 4, 2, 0])
        self.assertEqual(out["fixed_budget_optima"][1], [8, 8, 6, 4])
        self.assertEqual(out["orders"], 6)
        with self.assertRaises(ValueError):
            solve({"A": (-1, 0, 0)}, {"A": 4})

    def test_full_order(self):
        result = run()
        self.assertEqual(result, json.loads(OUT.read_text()))
        self.assertEqual(result["orders"], 5040)
        self.assertEqual(result["plans"]["both"]["worst_extra"], 3)
        self.assertEqual(result["plans"]["one_missing"]["worst_extra"], 0)
        self.assertEqual(result["plans"]["complete"]["worst_extra"], 2)


if __name__ == "__main__":
    unittest.main()
