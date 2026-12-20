"""Precommit one queue before learning which link checks take longest."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass
from itertools import accumulate, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from product.validation.extension import experiment as original

DEST = ROOT / "showcase/shift.json"
TIERS = ("unmatched", "linked", "ambiguous")
CLOCKS = original.COSTS
BUDGET = original.BUDGET
PLANS = {
    "Shared": tuple(CLOCKS.values()),
    "Reserve": tuple(CLOCKS.values()),
    "Blanket": ((24, 24, 24),),
    **{k: (v,) for k, v in CLOCKS.items()},
}


@dataclass(frozen=True)
class Item:
    key: str
    tier: int
    value: int


def minutes(counts, prices):
    return sum(x * p for x, p in zip(counts, prices, strict=True))


def optimize(items, clocks, budget, reserve=False):
    """Use only key, item class and utility. Keep every primary/secondary optimum."""
    if (
        not clocks
        or type(budget) is not int
        or budget < 0
        or any(
            len(c) != 3 or any(type(v) is not int or v <= 0 for v in c) for c in clocks
        )
    ):
        raise ValueError("Missing or invalid cost schedule")
    pos = {item.key: i for i, item in enumerate(sorted(items, key=lambda x: x.key))}
    if len(pos) != len(items) or any(
        x.tier not in range(3) or x.value < 0 for x in items
    ):
        raise ValueError("Invalid utility, link class or duplicate inventory key")
    buckets = []
    for t in range(3):
        buckets.append(
            sorted((x for x in items if x.tier == t), key=lambda x: (-x.value, x.key))
        )
    prefix = [list(accumulate((x.value for x in b), initial=0)) for b in buckets]
    masks = [list(accumulate((1 << pos[x.key] for x in b), initial=0)) for b in buckets]
    caps = [
        min(len(b), budget // max(c[t] for c in clocks)) for t, b in enumerate(buckets)
    ]
    best = (-1, -1)
    winners = []
    for a, b in product(range(caps[0] + 1), range(caps[1] + 1)):
        # The third tier takes its largest feasible count. At fixed a,b,
        # adding an item either increases utility or wins the count tiebreak.
        last = min(caps[2], *((budget - a * x - b * y) // z for x, y, z in clocks))
        if last < 0:
            continue
        counts = (a, b, last)
        # The minimum ambiguous share is monotone in the third count.
        if reserve and last * len(items) < sum(counts) * len(buckets[2]):
            continue
        objective = (sum(prefix[j][v] for j, v in enumerate(counts)), sum(counts))
        if objective > best:
            winners = []
            best = objective
        if objective == best:
            winners.append(counts)
    chosen = min(winners, key=lambda c: sum(masks[j][v] for j, v in enumerate(c)))
    queue = {x.key for j, v in enumerate(chosen) for x in buckets[j][:v]}
    if len(queue) != best[1] or any(minutes(chosen, c) > budget for c in clocks):
        raise ArithmeticError("Infeasible tier plan")
    return queue, chosen, best, winners, buckets


def reveal(winners, buckets, truth):
    """Bound discoveries after selection, across all optimal tier counts and ties."""
    ranges = []
    for counts in winners:
        lower = upper = 0
        for bucket, n in zip(buckets, counts, strict=True):
            if not n:
                continue
            edge = bucket[n - 1].value
            fixed = [x for x in bucket if x.value > edge]
            ties = [x for x in bucket if x.value == edge]
            high = sum(truth[x.key] for x in fixed)
            available = sum(truth[x.key] for x in ties)
            slots = n - len(fixed)
            lower += high + max(0, slots - len(ties) + available)
            upper += high + min(available, slots)
        ranges.append((lower, upper))
    return [min(a for a, _ in ranges), max(b for _, b in ranges)]


def certificate(items, budget):
    """Certify the two robust designs by item-level 0/1 dynamic programming."""
    if CLOCKS != {"Flat": (10, 10, 10), "Compare": (8, 16, 24), "Search": (16, 8, 24)}:
        raise ValueError("Revisit flat dominance before certifying new schedules")
    # The mean of Compare and Search costs at least 12 per item. Flat costs 10.
    # These two costs and the ambiguous count determine the item count.
    # Keep a single best path per state. Process ambiguous items last to
    # avoid carrying that dimension through the long ordinary item list.
    states = {(0, 0, 0): (0, 0, 0)}
    ordered = sorted(items, key=lambda x: x.key)
    unresolved_links = sum(x.tier == 2 for x in items)
    for j, item in sorted(enumerate(ordered), key=lambda p: p[1].tier == 2):
        c, s = ((8, 16), (16, 8), (24, 24))[item.tier]
        for (u, v, a), (gain, count, negative_mask) in list(states.items()):
            if max(u + c, v + s) > budget:
                continue
            new = (gain + item.value, count + 1, negative_mask - (1 << j))
            key = (u + c, v + s, a + int(item.tier == 2))
            if new > states.get(key, (-1, -1, 0)):
                states[key] = new

    def unpack(value):
        val, n, negative_mask = value
        return (val, n), {
            x.key for j, x in enumerate(ordered) if (-negative_mask >> j) & 1
        }

    feasible = [
        v
        for (_, _, a), v in states.items()
        if a * len(items) >= v[1] * unresolved_links
    ]
    return {"Shared": unpack(max(states.values())), "Reserve": unpack(max(feasible))}


def compute():
    features, delta, labels, blocks, unknown, _ = original.design(ROOT)
    reference = json.loads((original.HERE / "results.json").read_bytes())["details"]
    if set(unknown) & set(labels) or len(set().union(*blocks)) != sum(map(len, blocks)):
        raise ValueError("Unresolved label or overlapping validation groups")
    groups = []
    for j, block in enumerate([*blocks, unknown]):
        lookup = {features[i]["key"]: i for i in block}
        if len(lookup) != len(block):
            raise ValueError("Keys must be unique")
        record = {
            "rows": len(block),
            "ambiguous": sum(features[i]["link"] == "ambiguous" for i in block),
            "agencies": len({features[i]["agency"] for i in block}),
            "rules": {},
        }
        common = {}
        for rule in original.RULES:
            units = {
                k: round(abs(delta[i]) * 10**12)
                if rule == "Influence"
                else int(features[i]["score"])
                for k, i in lookup.items()
            }
            items = [
                Item(k, TIERS.index(features[i]["link"]), units[k])
                for k, i in lookup.items()
            ]
            verified = certificate(items, BUDGET)
            designs = {}
            for name, clocks in PLANS.items():
                queue, counts, obj, winners, buckets = optimize(
                    items, clocks, BUDGET, name == "Reserve"
                )
                if name in verified:
                    if (obj, queue) != verified[name]:
                        raise ArithmeticError("Independent optimality check failed")
                    common[name, rule] = queue
                times = {
                    clock: minutes(counts, prices) for clock, prices in CLOCKS.items()
                }
                remaining = math.fsum(
                    abs(delta[i]) for k, i in lookup.items() if k not in queue
                )
                row = {
                    "counts": list(counts),
                    "checked": len(queue),
                    "minutes": times,
                    "width": round(remaining, 8),
                    "utility": obj[0],
                    "optimal_mixes": len(winners),
                    "selection_sha256": hashlib.sha256(
                        ("\n".join(sorted(queue)) + "\n").encode()
                    ).hexdigest(),
                }
                if j < len(blocks):
                    truth = {k: labels[i] for k, i in lookup.items()}
                    row["found"] = sum(truth[k] for k in queue)
                    row["range"] = reveal(winners, buckets, truth)
                    if name in CLOCKS:
                        ref = reference["disjoint"][name][rule]["folds"][j]
                        if (
                            any(
                                row[key] != ref[key]
                                for key in ("checked", "width", "found")
                            )
                            or times[name] != ref["minutes"]
                        ):
                            raise ArithmeticError(
                                "Archived single-clock decision drifted"
                            )
                elif name in CLOCKS:
                    ref = reference["pending"][name + " " + rule]
                    if (
                        any(row[key] != ref[key] for key in ("checked", "width"))
                        or times[name] != ref["minutes"]
                    ):
                        raise ArithmeticError("Pending plan mismatch")
                if j == len(blocks):
                    row["selection"] = [
                        {
                            "key": k,
                            "agency": features[lookup[k]]["agency"],
                            "link": features[lookup[k]]["link"],
                        }
                        for k in sorted(queue)
                    ]
                designs[name] = row
            record["rules"][rule] = designs
        for plan in ("Shared", "Reserve"):
            left, right = common[plan, "Score"], common[plan, "Influence"]
            record[plan] = {"overlap": len(left & right)}
            if j == len(blocks):
                record[plan]["possible_score_minus_influence"] = [
                    -len(right - left),
                    len(left - right),
                ]
        groups.append(record)
    return {
        "frame_sha256": original.FRAME,
        "limit": BUDGET,
        "tiers": TIERS,
        "prices": CLOCKS,
        "groups": groups,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args().check
    result = compute()
    expected = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if check:
        if DEST.read_text() != expected:
            raise SystemExit("Refresh or investigate queue results")
    else:
        DEST.write_text(expected)
    print("Certified 20 shared decisions, 30 archived controls and 10 blanket plans.")
