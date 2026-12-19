"""Audit ties in historical review queues without changing the frozen decisions."""

import argparse
import json
from collections import Counter, defaultdict
from fractions import Fraction
from math import comb, gcd
from typing import NamedTuple

from experiment import BUDGET, COSTS, HERE, RULES, design, digest, select

ROOT = HERE.parents[2]
QUEUE = "48baecab50ad61e6231d1c1ef4974d467cc73b1cfe3095e5734d5dadc2184ab3"


class Support(NamedTuple):
    # Each member of the support is a distinct subset, not a traversal order.
    objective: int = 0
    checks: int = 0
    count: int = 1
    total_hits: int = 0
    low: int = 0
    high: int = 0

    def union(self, other):
        """Keep the best disjoint families. Outcomes never break objective ties."""
        if self[:2] != other[:2]:
            return self if self[:2] > other[:2] else other
        return Support(
            *self[:2],
            self.count + other.count,
            self.total_hits + other.total_hits,
            min(self.low, other.low),
            max(self.high, other.high),
        )

    def cross(self, other):
        """Combine independent choices on disjoint records."""
        return Support(
            self.objective + other.objective,
            self.checks + other.checks,
            self.count * other.count,
            self.total_hits * other.count + other.total_hits * self.count,
            self.low + other.low,
            self.high + other.high,
        )


def knapsack(items, budget):
    """0/1 DP on at-most capacities. Empty set counted once per subproblem."""
    unit = gcd(*(price for price, _, _ in items)) or 1
    dp = [Support()] * (budget // unit + 1)
    for price, gain, hit in items:
        if price <= 0 or hit not in (0, 1):
            raise ValueError("Expected positive minutes and observed binary outcomes")
        step = price // unit
        for t in range(len(dp) - 1, step - 1, -1):
            v, n, c, h, lo, hi = dp[t - step]
            dp[t] = dp[t].union(
                Support(v + gain, n + 1, c, h + hit * c, lo + hit, hi + hit)
            )
    return dp[-1]


def tier_check(items, budget):
    """Independent combinatorial calculation for fixed counts by price."""
    tiers = defaultdict(list)
    for price, gain, hit in items:
        tiers[price].append((gain, hit))
    choices = []
    for price, rows in sorted(tiers.items(), reverse=True):
        scores = sorted((g for g, _ in rows), reverse=True)
        table = [Support()]
        for n in range(1, min(len(rows), budget // price) + 1):
            cutoff = scores[n - 1]
            fixed = [h for g, h in rows if g > cutoff]
            tied = [h for g, h in rows if g == cutoff]
            size, hits, need = len(tied), sum(tied), n - len(fixed)
            ways = comb(size, need)
            # Each tied hit occurs in exactly C(size - 1, need - 1) subsets.
            table.append(
                Support(
                    sum(scores[:n]),
                    n,
                    ways,
                    sum(fixed) * ways + hits * comb(size - 1, need - 1),
                    sum(fixed) + max(0, need - (size - hits)),
                    sum(fixed) + min(hits, need),
                )
            )
        choices.append((price, table))

    def enumerate_counts(k, remaining):
        if k == len(choices):
            return Support()
        price, table = choices[k]
        best = None
        for n, head in enumerate(table[: remaining // price + 1]):
            option = head.cross(enumerate_counts(k + 1, remaining - n * price))
            best = option if best is None else best.union(option)
        return best

    return enumerate_counts(0, budget)


def product(a, b, sign=1):
    """Count independent choices without rounding tiny tail probabilities."""
    out = Counter()
    for u, c in a.items():
        for v, d in b.items():
            out[u + sign * v] += c * d
    return out


def histogram(items, budget):
    """Hit-count polynomial on the optimal face, coefficients are integers."""
    unit = gcd(*(price for price, _, _ in items)) or 1
    best = [(0, 0)] * (budget // unit + 1)
    hist = [Counter({0: 1}) for _ in best]
    for price, gain, hit in items:
        step = price // unit
        for t in range(len(best) - 1, step - 1, -1):
            value, n = best[t - step]
            candidate = value + gain, n + 1
            if candidate < best[t]:
                continue
            if candidate > best[t]:
                hist[t].clear()
                best[t] = candidate
            for z, count in hist[t - step].items():
                hist[t][z + hit] += count
    return hist[-1]


def audit():
    features, delta, labels, blocks, pending, _ = design(ROOT)
    frozen = (HERE / "frozen.csv").read_bytes()
    assert digest(frozen) == QUEUE
    original = json.loads((HERE / "results.json").read_bytes())["details"]
    assert original["queue_sha256"] == QUEUE
    results = {}
    for schedule, minutes in COSTS.items():
        rates = dict(zip(("unmatched", "linked", "ambiguous"), minutes, strict=True))
        costs = {i: rates[r["link"]] for i, r in enumerate(features)}
        by_rule = {}
        queues = {}
        totals = {}
        for rule in RULES:
            totals[rule] = Counter({0: 1})
            queues[rule] = select(pending, features, delta, costs, rule)
            group_out = []
            means = []
            for j, block in enumerate(blocks):
                chosen = select(block, features, delta, costs, rule)
                gains = {
                    i: round(abs(delta[i]) * 10**12)
                    if rule == "Influence"
                    else int(features[i]["score"])
                    for i in block
                }
                inputs = [(costs[i], gains[i], labels[i]) for i in block]
                s = knapsack(inputs, BUDGET)
                assert s == tier_check(inputs, BUDGET)
                h = histogram(inputs, BUDGET)
                assert (h.total(), min(h), max(h)) == (s.count, s.low, s.high)
                assert sum(z * c for z, c in h.items()) == s.total_hits
                totals[rule] = product(totals[rule], h)
                assert s[:2] == (sum(gains[i] for i in chosen), len(chosen))
                reference = sum(labels[i] for i in chosen)
                old = original["disjoint"][schedule][rule]["folds"][j]
                assert old["agencies"] == sorted({features[i]["agency"] for i in block})
                assert s.low <= reference == old["found"] <= s.high
                means.append(Fraction(s.total_hits, s.count))
                group_out.append(
                    {
                        "group": j + 1,
                        "checks": s.checks,
                        "gain": s.objective,
                        "original": reference,
                        "subsets": str(s.count),
                        "subsets_by_hits": {
                            str(i): str(n) for i, n in sorted(h.items())
                        },
                        "hit_sum": str(s.total_hits),
                        "minimum": s.low,
                        "maximum": s.high,
                        "uniform_mean": round(float(means[-1]), 8),
                    }
                )
            by_rule[rule] = {
                "groups": group_out,
                "minimum": sum(g["minimum"] for g in group_out) / len(blocks),
                "maximum": sum(g["maximum"] for g in group_out) / len(blocks),
                "uniform_mean": round(float(sum(means) / len(blocks)), 8),
                "original": original["disjoint"][schedule][rule]["found"],
            }
        score, influence = by_rule["Score"], by_rule["Influence"]
        left, right = queues["Score"], queues["Influence"]
        # Shared records have coefficient zero for every possible labelling.
        ids = sorted({features[i]["agency"] for i in pending})
        groups = {}
        for agency in ids:
            rows = {i for i in pending if features[i]["agency"] == agency}
            groups[agency] = {
                "n": len(rows),
                "overlap": len(rows & left & right),
                "score_only": len(rows & (left - right)),
                "influence_only": len(rows & (right - left)),
            }
        margins = product(totals["Score"], totals["Influence"], -1)
        counts = {
            name: sum(c for z, c in margins.items() if (z > 0) - (z < 0) == sgn)
            for name, sgn in (("score", 1), ("tie", 0), ("influence", -1))
        }
        assert (
            sum(counts.values())
            == totals["Score"].total() * totals["Influence"].total()
        )
        assert (min(margins), max(margins)) == (
            4 * (score["minimum"] - influence["maximum"]),
            4 * (score["maximum"] - influence["minimum"]),
        )
        results[schedule] = {
            "independent_uniform_ties": {
                k: {"pairs": str(n), "share": float(Fraction(n, margins.total()))}
                for k, n in counts.items()
            },
            "observed_groups": by_rule,
            "score_minus_influence": [
                score["minimum"] - influence["maximum"],
                score["maximum"] - influence["minimum"],
            ],
            "pending": {
                "agencies": groups,
                "overlap": len(left & right),
                "distinct": len(left ^ right),
                "margin": [-len(right - left), len(left - right)],
            },
        }
    return {
        "queue_sha256": QUEUE,
        "budget_minutes": BUDGET,
        "labeled_records": sum(map(len, blocks)),
        "unknown": len(pending),
        "profiles": results,
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = audit()
    path = HERE / "robustness.json"
    raw = (json.dumps(report, indent=2, allow_nan=False) + "\n").encode()
    if args.check:
        assert path.read_bytes() == raw, "Tie audit has changed"
    else:
        path.write_bytes(raw)
    for name, x in report["profiles"].items():
        print(
            name,
            "historical margin",
            x["score_minus_influence"],
            "pending bounds",
            x["pending"]["margin"],
        )
