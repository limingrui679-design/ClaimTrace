"""Run with python3 -B -m unittest discover -s . -p test_archive.py in this folder."""

import unittest
from itertools import product

from archive import PROFILES, aggregate, bounds, validate


class ArchiveTests(unittest.TestCase):
    def test_sharp_against_enumerated_outcomes(self):
        # All possible memberships of four cases, including both queues and neither.
        candidates = {0, 1}
        for membership in product(range(4), repeat=4):
            s = {k for k, v in enumerate(membership) if v & 1}
            i = {k for k, v in enumerate(membership) if v & 2}
            for b in (0, 1, 2):
                margins = [
                    sum(y[j] for j in s) - sum(y[j] for j in i)
                    for y in product(range(2), repeat=4)
                    if y[0] + y[1] <= b
                ]
                self.assertEqual(
                    bounds(s, i, candidates, b), [min(margins), max(margins)]
                )

    def test_joint_and_boundary_checks(self):
        queue = {
            k: {
                "agency": "ED",
                **{p + " " + r: "0" for p in PROFILES for r in ("Score", "Influence")},
            }
            for k in range(56)
        }
        queue[0]["Flat Score"] = queue[1]["Search Influence"] = "1"
        result = aggregate(queue, set(queue) - {0}, 46, 8, 50)
        validate(result, queue)
        profiles = result["fixed_queue_sensitivity"]
        for p in profiles.values():
            self.assertEqual(
                p["max_error_bounds"]["55"], p["original_score_minus_influence"]
            )
            self.assertEqual(
                p["max_error_bounds"]["0"], p["conditional_score_minus_influence"]
            )
        # Individually feasible, but requires two different omissions.
        profiles["Search"] = aggregate(queue, set(queue) - {1}, 46, 8, 50)[
            "fixed_queue_sensitivity"
        ]["Search"]
        with self.assertRaisesRegex(ValueError, "no joint solution"):
            validate(result, queue)


if __name__ == "__main__":
    unittest.main()
