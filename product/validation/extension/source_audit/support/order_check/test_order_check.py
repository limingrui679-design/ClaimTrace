"""Regression and exhaustive small-table checks for the conditional Education extension."""

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import order_check as o


class WorksheetOrder(unittest.TestCase):
    def test_match_counts_against_every_increasing_subset(self):
        keys = [x for k in range(5) for x in itertools.product("AB", repeat=k)]
        for left in keys:
            for right in keys:
                expected = [
                    ix
                    for ix in itertools.combinations(range(len(right)), len(left))
                    if tuple(right[i] for i in ix) == left
                ]
                n, links = o.ordered(dict(enumerate(left)), dict(enumerate(right)))
                self.assertEqual(n, len(expected))
                self.assertEqual(links, dict(enumerate(expected[0])) if n == 1 else {})

    def test_duplicate_keys_and_permutations(self):
        left = {1: "a", 2: "a", 3: "b"}
        right = {1: "a", 2: "a", 3: "b", 4: "c"}
        self.assertEqual(o.ordered(left, right), (1, {1: 1, 2: 2, 3: 3}))
        for l in itertools.permutations(left.items()):
            for r in itertools.permutations(right.items()):
                self.assertEqual(o.unordered(dict(l), dict(r)), {3: 3})
        reversed_ids = {2: "a", 1: "a", 3: "b"}
        with self.assertRaisesRegex(ValueError, "Existing link differs"):
            o.diagnostics(reversed_ids, right, {1: 1, 2: 2}, 3)
        # An extra "b" makes both tests inconclusive.
        self.assertEqual(o.ordered(left, {**right, 5: "b"}), (2, {}))
        self.assertFalse(o.unordered(left, {**right, 5: "b"}))

    def test_original_order_is_not_federal_order(self):
        order = o.original_order()
        self.assertNotEqual(list(order.values()), sorted(order.values()))
        self.assertEqual(order[3], 1502)

    def test_report_and_selection_effect(self):
        data = (o.HERE / "classes.csv").read_bytes()
        with self.assertRaisesRegex(ValueError, "Changed source or ledger"):
            o.compute(data + b"\n")
        r = o.compute(data)
        self.assertEqual(r, json.loads((o.HERE / "report.json").read_bytes()))
        self.assertEqual(
            [r["federal_pending"], r["record"], r["archived_sheet_row"]], [426, 1502, 4]
        )
        for key, expected_free, wrong in (("title", 9, 7), ("title_office", 47, 4)):
            t = r["order_tests"][key]
            self.assertEqual(t["unordered_anchors"], expected_free)
            self.assertEqual(t["ordered_injections"], 1)
            self.assertEqual(t["federal_order_injections"], 0)
            self.assertEqual(t["agrees_with_anchors"], 55)
            self.assertEqual(t["candidate_archive_row"], t["reciprocal_candidate_row"])
            self.assertEqual(sum(t["delete_each_anchor"].values()), 0)
            for side, n in (("original", 55), ("archive", 76)):
                swaps = t["single_adjacent_swaps"][side]
                self.assertEqual(sum(swaps.values()), n)
                self.assertEqual(swaps["unique_but_breaks_anchor"], wrong)
        for clock, v in r["clocks"].items():
            lo, hi = v["exact_55"]
            effect = int(clock == "Compare")
            self.assertEqual(v["conditional_56"], [lo + effect, hi])
            self.assertEqual(v["candidate_positive_55_fixed"], [lo, hi - effect])
            self.assertLessEqual(v["any_one_error"][0], lo)
            self.assertGreaterEqual(v["any_one_error"][1], hi)


if __name__ == "__main__":
    unittest.main()
