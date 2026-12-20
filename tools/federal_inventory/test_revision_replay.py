"""Independent tie enumeration, source guards and regression anchors."""

import itertools as it
import json
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import replay_sources as src
import revision_replay as audit


def brute(scores, flags, k):
    # List every size-k subset and retain the priority maxima.
    subsets = list(it.combinations(range(len(flags)), k))
    best = max(sum(scores[i] for i in ids) for ids in subsets)
    winners = Counter(
        sum(flags[i] for i in ids)
        for ids in subsets
        if sum(scores[i] for i in ids) == best
    )
    return {i: Fraction(n, sum(winners.values())) for i, n in winners.items()}


class ReviewTest(unittest.TestCase):
    def test_exact_ties_all_outcomes(self):
        scores = (0, 1, 2, 1, 0, 0, 1)
        for flags in it.product((0, 1), repeat=len(scores)):
            strata = {
                j: (scores.count(j), sum(f for f, s in zip(flags, scores) if s == j))
                for j in set(scores)
            }
            for k in range(8):
                self.assertEqual(audit.choose(strata, k), brute(scores, flags, k))

    def test_independent_cutoffs(self):
        a = audit.choose({0: (3, 1)}, 1)
        b = audit.choose({0: (2, 1)}, 1)
        self.assertEqual(
            audit.product(a, b),
            {0: Fraction(1, 3), 1: Fraction(1, 2), 2: Fraction(1, 6)},
        )
        for n in (-1, 4):
            with self.assertRaises(ValueError):
                audit.choose({1: (3, 2)}, n)

    def test_no_label_in_priority_or_linkage(self):
        row = src.Entry("alpha", "office", "H", "trial", "a", "b")
        before = {"i": row}
        after = {"i": replace(row, status="P")}
        self.assertEqual(src.match(before, after), {"i"})
        self.assertFalse(src.match(before, {"i": replace(row, office="different")}))
        self.assertFalse(src.match(before, {"other": row}))
        self.assertFalse(src.match(before, {"i": replace(row, title="renamed")}))

        def priorities(label):
            with patch.object(audit, "rank", wraps=audit.rank) as get:
                for rule in audit.POLICIES:
                    pair = src.describe(before, {"i": replace(row, status=label)})
                    audit.evaluate(pair["cells"], rule, 1)
                return get.call_args_list

        self.assertEqual(priorities("H"), priorities("N"))

    def test_reordered_and_added(self):
        x = src.Entry("old", "office", "H", "trial", "a", "b")
        y = replace(x, title="beta", status="N")
        old = {"1": x, "2": y}
        m = audit.count(src.describe(old, {"2": y, "1": x}))
        self.assertEqual((m["false_alerts"], m["changed"]), (2, 0))
        m = audit.count(
            src.describe(old, {"3": y, "2": y, "1": replace(x, status="P")})
        )
        self.assertEqual((m["linked"], m["out_of_range_changes"], m["loss"]), (2, 1, 1))

    def test_headers_status_and_duplicate_guard(self):
        row = {"A": "X", "B": "Name", "C": "Office", "E": "a) High-impact"}
        header = dict(
            zip(
                "ABCDEFG",
                [
                    "Use Case ID",
                    "Use Case Name",
                    "VA Admin or Staff Office",
                    "Development Stage",
                    "High-Impact Status",
                    "Problem to be Solved",
                    "Expected Benefits",
                ],
            )
        )
        for frame in (
            {2: header, 3: row, 4: row},
            {2: header, 3: {**row, "E": "unknown"}},
            {2: {**header, "E": "risk"}, 3: row},
        ):
            with patch.object(src, "sheet", return_value=frame):
                with self.assertRaises(ValueError):
                    src.parse("VA", "test.xlsx", b"")

    def test_reject_digest_drift(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "changed.zip"
            with ZipFile(path, "w") as z:
                for sources in json.loads(src.PINS.read_text()).values():
                    for source in sources:
                        z.writestr(
                            "2025-federal-AI-use-case-inventory-log-"
                            + src.REV
                            + "/2025 inventories/"
                            + source["name"],
                            b"bad",
                        )
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                src.collect(path)

    def test_coverage_and_controls(self):
        rows = audit.study()
        self.assertEqual(len(rows), 14)
        a, b = [row for row in rows if row["agency"] == "All"]
        self.assertEqual(
            (
                a["linked"],
                a["changed"],
                a["false_alerts"],
                a["missed_alerts"],
                a["silent"],
            ),
            (1446, 6, 306, 2, 4),
        )
        self.assertEqual(
            (b["linked"], b["pairs"], b["position_alerts"], b["position_only_alerts"]),
            (2359, 10, 320, 322),
        )
        va = next(
            row
            for row in rows
            if row["agency"] == "VA" and row["horizon"] == "endpoint"
        )
        self.assertEqual((va["changed"], va["false_alerts"]), (0, 196))
        for r in rows:
            for p in r["choices"]:
                self.assertLessEqual(p["low"], p["expected"])
                self.assertLessEqual(p["expected"], p["high"])
                self.assertLessEqual(p["high"], min(r["changed"], p["reviews"]))
                self.assertAlmostEqual(
                    p["new_high"] + p["retired_high"], p["expected"], places=7
                )
                self.assertEqual(p["p_all"] is None, r["changed"] == 0)
                if p["percent"] == 100:
                    self.assertEqual(p["expected"], r["changed"])
                    self.assertEqual(p["new_high"], r["gain"])
                    self.assertEqual(p["p_all"], 1 if r["changed"] else None)
        menu = {p["rule"]: p for p in a["choices"] if p["percent"] == 10}
        self.assertEqual({p["reviews"] for p in menu.values()}, {147})
        self.assertAlmostEqual(menu["combined"]["p_all"], 1 / 13)
        self.assertEqual(menu["prior"]["new_high"], 0)
        self.assertEqual(menu["edits"]["new_high"], 1)

    def test_public_tables(self):
        for path, data in audit.tables().items():
            self.assertEqual(path.read_text(), data)


if __name__ == "__main__":
    unittest.main()
