"""Offline checks for the paired queue study."""

import json
import random
import unittest
from pathlib import Path
from types import SimpleNamespace

from check60 import priorities
from extract import COMMIT, DIGESTS, Claim, Judgment
from replay import DRAWS, SEED, draw, inclusion, metrics, paired, panels, plan, prefix


class ClockTest(unittest.TestCase):
    def test_prefix_blocks_long_check(self):
        items = [SimpleNamespace(ms=x) for x in (19, 98, 1)]
        self.assertEqual(prefix([0, 1, 2], items, 20), [0])
        self.assertEqual(prefix([0, 1, 2], items, 117), [0, 1])
        self.assertEqual(prefix([0, 1, 2], items, 18), [])

    def test_fractional_cut(self):
        self.assertEqual(
            inclusion(dict(enumerate([4, 2, 2, 1])), 2), {0: 1, 1: 0.5, 2: 0.5, 3: 0}
        )
        with self.assertRaises(ValueError):
            inclusion({0: 1}, 1)

    def test_exact_mass(self):
        rng = random.Random(1000)
        for _ in range(80):
            ballots = [tuple(rng.randrange(2) for _ in range(4)) for _ in range(60)]
            ties = rng.sample(range(60), 60)
            exact, weights = priorities(ballots, ties)
            queues, w = plan(dict(enumerate(map(sum, ballots))), ties)
            self.assertEqual(queues, exact)
            for i in ties:
                self.assertAlmostEqual(
                    w[i] / sum(w.values()), weights[i] / sum(weights)
                )

    def test_identical_votes_have_no_leverage(self):
        qs, w = plan(dict.fromkeys(range(60), 2), list(range(60)))
        self.assertEqual(qs["score"], qs["influence"])
        self.assertLess(max(w.values()), 1e-12)

    def test_person_split_and_strict_fallback(self):
        cs = tuple(
            Claim(
                i % 6,
                7,
                tuple(
                    Judgment(k, 3, 100 if k % 10 else None, True, k % 10 > 2, 1, 1)
                    for k in range(10 * (i // 6), 10 * (i // 6 + 1))
                ),
            )
            for i in range(60)
        )
        groups = panels(cs)
        for seed in range(30):
            a, b, t = draw(cs, groups, random.Random(seed))
            c, d, u = draw(cs, groups, random.Random(seed), True)
            self.assertEqual((a, t), (c, u))
            screen = {j.worker for v in a.values() for j in v}
            self.assertEqual(len(screen), 40)
            self.assertTrue(
                all(j.ms and j.worker not in screen for j in [*b.values(), *d.values()])
            )
            self.assertTrue(all(j.single and j.reliable for j in d.values()))

    def test_flag_needs_two_ratings(self):
        held = [SimpleNamespace(value=x) for x in (1, 2, 3)]
        m = metrics([0, 1, 2], held, [False, True, True], dict.fromkeys(range(3), 1))
        self.assertEqual((m["hits"], m["false_flags"], m["reached"]), (1, 1, 2))
        self.assertEqual(paired([-1, 0, 0, 2])["negative"], 1)

    def test_published_aggregates(self):
        d = json.loads(Path(__file__).with_name("results.json").read_bytes())
        self.assertEqual(
            (d["seed"], d["draws"], d["commit"], d["sha256"]),
            (SEED, DRAWS, COMMIT, DIGESTS),
        )
        self.assertEqual(
            (d["source"]["with_elapsed"], d["source"]["single_and_consistent"]),
            (598, 502),
        )
        for blocks in d["results"].values():
            for v in blocks.values():
                avg = v["means"]
                for name, r in avg.items():
                    self.assertLessEqual(r["hits"], r["reached"])
                    self.assertLessEqual(
                        r["hits"] + r["false_flags"], r["completed"] + 0.00001
                    )
                for m, delta in v["influence_minus_score"].items():
                    self.assertEqual(delta["n"], DRAWS)
                    self.assertEqual(
                        sum(delta[k] for k in ("positive", "zero", "negative")), DRAWS
                    )
                    self.assertAlmostEqual(
                        avg["influence"][m] - avg["score"][m],
                        delta["mean"],
                        delta=0.00002,
                    )
            for name in blocks["60"]["means"]:
                self.assertEqual(blocks["15_items"]["means"][name]["completed"], 15)
                for field in [
                    "completed",
                    "hits",
                    "false_flags",
                    "reached",
                    "mass_pct",
                ]:
                    x = [blocks[b]["means"][name][field] for b in ("30", "60", "120")]
                    self.assertEqual(x, sorted(x))


if __name__ == "__main__":
    unittest.main()
