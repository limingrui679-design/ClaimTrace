"""Enumerate every subset of small inventories as an oracle for both solvers."""

import csv
import hashlib
import json
import random
import unittest

from shift import DEST, PLANS, ROOT, Item, certificate, optimize, reveal


def oracle(items, prices, limit, reserve, truth):
    records = sorted(items, key=lambda v: v.key)
    valid = []
    for mask in range(1 << len(records)):
        rows = [r for j, r in enumerate(records) if mask >> j & 1]
        if any(sum(c[x.tier] for x in rows) > limit for c in prices):
            continue
        if reserve and (
            sum(x.tier == 2 for x in rows) * len(records)
            < len(rows) * sum(x.tier == 2 for x in records)
        ):
            continue
        chosen = {x.key for x in rows}
        valid.append(
            (
                (sum(x.value for x in rows), len(rows)),
                mask,
                chosen,
                sum(truth[k] for k in chosen),
            )
        )
    best = max(a[0] for a in valid)
    ties = [a for a in valid if a[0] == best]
    return (
        best,
        min(ties, key=lambda a: a[1])[2],
        [min(t[-1] for t in ties), max(t[-1] for t in ties)],
    )


class QueueTest(unittest.TestCase):
    def test_every_subset_including_ties_reversals_and_zero_gains(self):
        rng = random.Random(20261220)
        for i in range(72):
            rows = [
                Item(str(j), rng.randrange(3), rng.randrange(4)) for j in range(i % 10)
            ]
            rng.shuffle(rows)
            truth = {v.key: rng.randrange(2) for v in rows}
            limit = rng.randrange(110)
            checked = certificate(rows, limit)
            for name, clocks in PLANS.items():
                share = name == "Reserve"
                best, keys, span = oracle(rows, clocks, limit, share, truth)
                picks, _, obj, winners, buckets = optimize(rows, clocks, limit, share)
                self.assertEqual(
                    (obj, picks, reveal(winners, buckets, truth)), (best, keys, span)
                )
                if name in checked:
                    self.assertEqual((best, keys), checked[name])

    def test_ambiguous_minimum_can_make_a_shift_empty(self):
        rows = [Item("a", 0, 9), Item("b", 2, 0)]
        self.assertEqual(optimize(rows, PLANS["Shared"], 16, True)[0], set())
        self.assertEqual(optimize(rows, PLANS["Shared"], 16, False)[0], {"a"})
        for records, clocks in (
            (rows + rows, PLANS["Shared"]),
            (rows, ()),
            (rows, [(8, 0, 8)]),
        ):
            with self.assertRaises(ValueError):
                optimize(records, clocks, 48)

    def test_archive_identity_costs_and_measured_outcomes(self):
        data = json.loads(DEST.read_bytes())
        with (ROOT / "product/validation/extension/frozen.csv").open() as f:
            source = {x["key"]: x for x in csv.DictReader(f)}
        self.assertEqual((len(source), len(data["groups"])), (426, 5))
        for j, group in enumerate(data["groups"]):
            for rule, designs in group["rules"].items():
                for plan, row in designs.items():
                    n = row["checked"]
                    self.assertEqual(n, sum(row["counts"]))
                    for clock, cost in data["prices"].items():
                        m = sum(k * c for k, c in zip(row["counts"], cost, strict=True))
                        self.assertEqual(row["minutes"][clock], m)
                        if plan in ("Shared", "Reserve", "Blanket", clock):
                            self.assertLessEqual(m, 480)
                    if plan == "Reserve":
                        self.assertGreaterEqual(
                            row["counts"][2] * group["rows"], group["ambiguous"] * n
                        )
                    if j != 4:
                        self.assertLessEqual(row["range"][0], row["found"])
                        self.assertLessEqual(row["found"], row["range"][1])
                        self.assertNotIn("selection", row)
                        continue
                    self.assertNotIn("found", row)
                    self.assertNotIn("range", row)
                    keys = [v["key"] for v in row["selection"]]
                    self.assertEqual(len(set(keys)), n)
                    self.assertEqual(
                        hashlib.sha256(
                            ("\n".join(sorted(keys)) + "\n").encode()
                        ).hexdigest(),
                        row["selection_sha256"],
                    )
                    for v in row["selection"]:
                        self.assertRegex(v["key"], "^(?:2025-[0-9]+-)?[a-f0-9]{24}$")
                        self.assertEqual(source[v["key"]]["agency"], v["agency"])
                    if plan in data["prices"]:
                        self.assertEqual(
                            set(keys),
                            {
                                k
                                for k, x in source.items()
                                if x[plan + " " + rule] == "1"
                            },
                        )
            if j == 4:
                for plan in ("Shared", "Reserve"):
                    a, b = (
                        {r["key"] for r in group["rules"][rule][plan]["selection"]}
                        for rule in ("Score", "Influence")
                    )
                    self.assertEqual(group[plan]["overlap"], len(a & b))
                    self.assertEqual(
                        group[plan]["possible_score_minus_influence"],
                        [-len(b - a), len(a - b)],
                    )


if __name__ == "__main__":
    unittest.main()
