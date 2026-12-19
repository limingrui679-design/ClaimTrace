"""Cross-check the joint calculation with label enumeration and a separate lattice count."""

import itertools
import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import joint as j


def enumerate_labels(rows, offset=j.ZERO):
    return {
        tuple(
            offset[i] + sum(r[i] * z for r, z in zip(rows, y, strict=True))
            for i in range(3)
        )
        for y in itertools.product((0, 1), repeat=len(rows))
    }


def lattice_count(rows):
    """Enumerate counts of shared signatures, then add single-clock integers by slice."""
    shared = Counter(r for r in rows if sum(map(abs, r)) >= 2)
    singles = [r for r in rows if sum(map(abs, r)) == 1]
    lines = [
        range(-sum(r[i] < 0 for r in singles), 1 + sum(r[i] > 0 for r in singles))
        for i in range(3)
    ]
    shifts = {
        tuple(sum(v[i] * m for v, m in zip(shared, c, strict=True)) for i in range(3))
        for c in itertools.product(*(range(n + 1) for n in shared.values()))
    }
    answer = 0
    for x in {a + u for a, _, _ in shifts for u in lines[0]}:
        section = {(b, c) for a, b, c in shifts if x - a in lines[0]}
        for y in {b + v for b, _ in section for v in lines[1]}:
            z0 = {c for b, c in section if y - b in lines[1]}
            answer += len({c + w for c in z0 for w in lines[2]})
    return answer


class JointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups, cls.rows, _ = j.inputs()
        cls.data = j.compute(cls.groups)

    def test_bitset_against_every_binary_completion(self):
        basis = [(1, 0, 1), (0, -1, 0), (1, -1, 0), (-1, 0, 1), (-1, -1, -1), (0, 0, 0)]
        for n in range(5):
            for rows in itertools.combinations_with_replacement(basis, n):
                offset = (2, -3, 1)
                actual = enumerate_labels(rows, offset)
                count, volume, inside = j.support(rows, offset)
                self.assertEqual(count, len(actual))
                self.assertTrue(all(inside(v) for v in actual))
                self.assertFalse(inside((20, -3, 1)))
                self.assertGreaterEqual(volume, count)
                for i, sign in itertools.product(range(3), (-1, 1)):
                    edge = max(x[i] * sign for x in actual)
                    allowed = [x for x in actual if x[i] * sign == edge]
                    self.assertEqual(
                        j.conditional(rows, offset, i, sign),
                        [
                            [op(x[k] for x in allowed) for k in range(3)]
                            for op in (min, max)
                        ],
                    )

    def test_frozen_ledger_and_independent_joint_count(self):
        self.assertEqual(self.data, json.loads((j.HERE / "report.json").read_text()))
        self.assertEqual(j.encode(self.rows), (j.HERE / "priority.csv").read_text())
        self.assertEqual(len({r[1] for r in self.rows}), 173)
        self.assertEqual(self.data["rows_by_clocks_affected"], [253, 146, 15, 12])
        self.assertEqual(lattice_count([r[3:] for r in self.rows]), 309689)
        actual = self.data["joint"]
        self.assertEqual((actual["attainable"], actual["box"]), (309689, 367425))
        self.assertEqual(actual["feasible_corners"], [[-37, -38, -44], [37, 32, 24]])
        self.assertEqual(actual["at_upper"]["Flat"], [[37, -18, -25], [37, 32, 24]])
        legacy = json.loads((j.EXT / "robustness.json").read_text())["profiles"]
        for i, c in enumerate(j.CLOCKS):
            old = legacy[c]["pending"]
            self.assertEqual([actual["lower"][i], actual["upper"][i]], old["margin"])
            for k, b in old["agencies"].items():
                new = self.data["release_plan"]["agencies"][k]
                self.assertEqual(
                    [new[t][i] for t in ("score_only", "influence_only")],
                    [b["score_only"], b["influence_only"]],
                )

    def test_agency_plans_and_breakpoints(self):
        out = self.data["release_plan"]
        self.assertEqual(
            [r["worst"] for r in out["minimax"]], [74, 61, 47, 30, 12, 5, 2, 0]
        )
        self.assertEqual(out["minimax"][1]["agencies"], ["GSA"])
        self.assertEqual(out["minimax"][2]["agencies"], ["DOC", "ED"])
        p = out["minimax"][4]
        self.assertEqual(p["score_margin_required"], [3, 10, 5])
        self.assertEqual(p["influence_margin_required"], [10, 4, 4])
        choices = out["minimax_by_pending_rows"]
        self.assertEqual([x["worst"] for x in choices if x["pending"] <= 223][-1], 21)
        self.assertEqual(choices[-1]["pending"], 424)
        self.assertEqual(
            out["favorable_answers_needed"],
            {"score": [38, 39, 45], "influence": [38, 33, 25]},
        )
        sets = out["smallest_possible_certificates"]
        for rule, n, num in [("score", 4, 4), ("influence", 3, 3)]:
            self.assertEqual(len(sets[rule]), num)
            self.assertEqual({len(a) for a in sets[rule]}, {n})

    def test_possible_strict_lead_vs_exhaustive_reveals(self):
        groups = {
            "A": [(1, 1, 1), (-1, 0, 0)],
            "B": [(-1, -1, -1)],
            "C": [(1, 0, 0), (0, 0, -1)],
        }
        for offset in [j.ZERO, (1, -1, 0), (5, 3, 6), (-3, -2, -4)]:
            result = j.plan(groups, offset)
            for rule, d in [("score", 1), ("influence", -1)]:
                expected = []
                for n in range(len(groups) + 1):
                    for names in itertools.combinations(groups, n):
                        known = [v for k in groups if k in names for v in groups[k]]
                        hidden = [
                            v for k in groups if k not in names for v in groups[k]
                        ]
                        can_win = any(
                            all(
                                min(d * x for x in end) > 0
                                for end in enumerate_labels(hidden, base)
                            )
                            for base in enumerate_labels(known, offset)
                        )
                        if can_win:
                            expected.append(list(names))
                    if expected:
                        break
                self.assertEqual(
                    expected, result["smallest_possible_certificates"][rule]
                )
        with self.assertRaisesRegex(ValueError, "Opposing"):
            j.plan({"A": [(1, -1, 0)]})

    def test_conditional_replay_defers_partial_agencies(self):
        receipt = json.loads((j.EXT / "followup_baseline.json").read_text())
        self.assertEqual(j.compute(self.groups, receipt)["joint"], self.data["joint"])
        # Synthetic check. Only one of three CFTC declarations is high, on a Search influence-only row.
        receipt["unscored_groups"]["CFTC"]["matched_labels"] = 2
        self.assertEqual(j.compute(self.groups, receipt)["remaining_rows"], 426)
        del receipt["unscored_groups"]["CFTC"]
        found = {c + " " + r: 0 for c in j.CLOCKS for r in j.frozen.RULES}
        found["Search Influence"] = 1
        receipt["scored_groups"]["CFTC"] = {"n": 3, "high": 1, "found": found}
        out = j.compute(self.groups, receipt, (37, 32, 24))
        self.assertEqual(out["remaining_rows"], 423)
        self.assertEqual(out["joint"]["lower"], [-37, -38, -43])
        self.assertEqual(out["joint"]["upper"], [37, 32, 23])
        self.assertFalse(out["joint"]["query"]["attainable"])
        self.assertEqual(out["scored_margin"], [0, 0, -1])

    def test_followup_gate_and_digest(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            j.inputs(b"untrusted", b"other", "0" * 64)
        with (
            patch.object(j, "LEDGER", "a" * 64),
            self.assertRaisesRegex(ValueError, "Changed input"),
        ):
            j.inputs()
        complete = j.compute({}, {"scored_groups": {}})
        self.assertEqual(complete["joint"]["attainable"], 1)
        self.assertEqual(
            complete["release_plan"]["smallest_possible_certificates"],
            {"score": [], "influence": []},
        )


if __name__ == "__main__":
    unittest.main()
