"""Offline tests for the linkage strata and fixed-queue sensitivity."""

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support as s

ROOT = s.HERE.parents[4]


class TestSupport(unittest.TestCase):
    def test_reproduction(self):
        data = (s.HERE / "links.csv").read_bytes()
        parts = s.inputs(ROOT)
        out = s.summary(parts, data)
        self.assertEqual(out, json.loads((s.HERE / "support.json").read_text()))
        self.assertEqual([x["controls"] for x in out["strata"].values()], [495, 2, 0])
        self.assertEqual([x["education"] for x in out["strata"].values()], [9, 38, 8])
        self.assertEqual(
            [x["flat_influence_only"] for x in out["strata"].values()], [1, 23, 6]
        )
        self.assertEqual(len(out["repeat_office_checks"]), 4)
        self.assertEqual(out["bounds"]["without_repeat_office"]["Flat"], [-13, 37])
        for profile in ("Flat", "Compare", "Search"):
            lo, hi = out["bounds"]["none"][profile]
            for name in s.SCENARIOS[1:]:
                a, b = out["bounds"][name][profile]
                self.assertTrue(lo <= a <= b <= hi)
                lo, hi = a, b
        with self.assertRaises(ValueError):
            s.summary(parts, data + data.splitlines(keepends=True)[1])

    def test_strata_are_within_agency(self):
        rows = {
            i: {"agency": a, "title": name, "source_ref": str(i)}
            for i, (a, name) in enumerate(
                [
                    ("A", "Test"),
                    ("A", " Test "),
                    ("A", "Test"),
                    ("B", "Test"),
                    ("A", "test"),
                ],
                1,
            )
        }
        ledger = {1: (1, 1, 0), 2: (1, 2, 0), 3: (3, 3, 0)}
        tier, triples = s.stages(rows, ledger)
        self.assertEqual(tier, {1: 2, 2: 2, 3: 1, 4: 0, 5: 0})
        self.assertEqual(s.control_candidates(rows, ledger, tier, triples), {1, 2})
        rows[1]["source_ref"] = "2025-row-1"
        self.assertEqual(s.control_candidates(rows, ledger, tier, triples), {2})
        rows[1]["source_ref"] = "2"
        self.assertEqual(s.control_candidates(rows, ledger, tier, triples), set())
        with self.assertRaises(ValueError):
            s.stages(rows, {**ledger, 3: (1, 1, 3)})
        with self.assertRaises(ValueError):
            s.stages(rows, {**ledger, 1: (1, 1, 4), 2: (1, 2, 4)})

    def test_hide_id_and_reject_collisions(self):
        _, rev, _ = s.tools(ROOT)
        left = {
            1: ("a", "same", "office", "extra", "one", "H"),
            2: ("b", "same", "office", "extra", "two", "N"),
        }
        right = {
            7: ("b", "same", "office", "other", "two", None),
            8: ("a", "same", "office", "other", "one", None),
        }
        self.assertEqual(s.verified_links(rev, left, right), {1: 8, 2: 7})
        # Correct IDs remain hidden during linkage even if benefits point to the wrong record.
        with self.assertRaisesRegex(ValueError, "Reserved ID"):
            s.verified_links(
                rev, left, {7: ("a", *right[7][1:]), 8: ("b", *right[8][1:])}
            )
        duplicated = {**right, 9: ("c", *right[7][1:])}
        self.assertEqual(s.verified_links(rev, left, duplicated), {1: 8})
        self.assertEqual(
            s.verified_links(rev, {**left, 3: ("d", *left[1][1:])}, right), {2: 7}
        )

    def test_bound_against_all_labels(self):
        queue = {
            i: {
                p + " " + k: str(int(flag))
                for p in ("Flat", "Compare", "Search")
                for k, flag in zip(("Score", "Influence"), pair)
            }
            for i, pair in enumerate(itertools.product((0, 1), repeat=2))
        }
        for statuses in itertools.product((0, 1), repeat=4):
            negative = {i for i, x in enumerate(statuses) if x}
            values = [
                sum(
                    y[i] * (int(q["Flat Score"]) - int(q["Flat Influence"]))
                    for i, q in queue.items()
                )
                for y in itertools.product((0, 1), repeat=4)
                if all(y[i] == 0 for i in negative)
            ]
            self.assertEqual(
                s.bounds(queue, negative)["Flat"], [min(values), max(values)]
            )


if __name__ == "__main__":
    if "--root" in sys.argv:
        j = sys.argv.index("--root")
        ROOT = Path(sys.argv.pop(j + 1)).resolve()
        sys.argv.pop(j)
    unittest.main()
