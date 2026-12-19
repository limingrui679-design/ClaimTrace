"""Independent clock replay via price tiers, exact inclusion fractions and cutoff ties."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import accumulate, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUDGET = 480
PRICES = {"Flat": (10, 10, 10), "Compare": (8, 16, 24), "Search": (16, 8, 24)}
FRAME = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
PANEL = "550a352dbea9b4404875446ec5b61a3d6b2353a44dc4f8ebf0919679dfdfa4d7"


def read(path, sha, field):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Unexpected input: {path.name}")
    if path.suffix == ".gz":
        raw = gzip.decompress(raw)
    rows = list(csv.DictReader(io.StringIO(raw.decode(), newline="")))
    table = {int(r[field]): r for r in rows}
    if len(table) != len(rows):
        raise ValueError(f"Repeated key: {field}")
    return table


def influence(frame):
    """Reconstruct the 100-slot comparison using the entire frozen frame."""
    rank = sorted(frame, key=lambda i: (-int(frame[i]["score"]), frame[i]["key"]))
    top, fixed = set(rank[:100]), set(rank[:50])
    sizes = Counter(r["agency"] for r in frame.values())
    major = set(sorted(sizes, key=lambda a: (-sizes[a], a))[:8])
    strata = {
        i: row["agency"] if row["agency"] in major else "other"
        for i, row in frame.items()
        if i not in fixed
    }
    pools = Counter(strata.values())
    allocated = dict.fromkeys(pools, 1)
    for _ in range(50 - len(pools)):
        # Multiply the proportional deficit by the common denominator before ranking.
        eligible = (s for s in pools if allocated[s] < pools[s])
        winner = max(
            eligible, key=lambda s: (50 * pools[s] - len(strata) * allocated[s], s)
        )
        allocated[winner] += 1
    result = dict.fromkeys(fixed, 0)
    for i, s in strata.items():
        chance = Fraction(allocated[s], pools[s])
        result[i] = round(abs(chance - int(i in top)) * 10**12)
    return result


def optima(cost, gain, key):
    """Fix counts per price. Taking the highest gains within each price is optimal."""
    tiers = defaultdict(list)
    for i, price in cost.items():
        tiers[price].append(i)
    order = sorted(tiers)
    prefix = {}
    for price, rows in tiers.items():
        rows.sort(key=lambda i: (-gain[i], key[i]))
        prefix[price] = list(accumulate((gain[i] for i in rows), initial=0))
    limits = [range(1 + min(BUDGET // c, len(tiers[c]))) for c in order]
    best = (-1, -1)
    allocations = []
    for counts in product(*limits):
        parts = list(zip(order, counts, strict=True))
        if sum(c * n for c, n in parts) > BUDGET:
            continue
        objective = sum(prefix[c][n] for c, n in parts), sum(counts)
        if objective > best:
            best = objective
            allocations = []
        if objective == best:
            allocations.append(parts)

    # Earlier keys win at a tied cutoff. Across allocations, the highest differing
    # key is excluded, matching the original "keep the incumbent" convention.
    candidates = []
    faces = []
    for allocation in allocations:
        chosen = set()
        mandatory = set()
        flexible = []
        for c, n in allocation:
            if not n:
                continue
            tier = tiers[c]
            chosen.update(tier[:n])
            cutoff = gain[tier[n - 1]]
            above = [i for i in tier if gain[i] > cutoff]
            tied = [i for i in tier if gain[i] == cutoff]
            mandatory.update(above)
            flexible.append((tied, n - len(above)))
        candidates.append(chosen)
        faces.append((mandatory, flexible))
    picked = min(candidates, key=lambda s: sorted((key[i] for i in s), reverse=True))
    return picked, faces


def hits(faces, y):
    """Count every possible hit extreme without enumerating individual tied subsets."""
    extrema = []
    for required, groups in faces:
        low = high = sum(y[i] for i in required)
        for tied, n in groups:
            positives = sum(y[i] for i in tied)
            low += max(0, n - (len(tied) - positives))
            high += min(n, positives)
        extrema.append((low, high))
    return min(a for a, b in extrema), max(b for a, b in extrema)


def replay(panel, frame, gain):
    keys = {i: frame[i]["key"] for i in panel}
    scores = {i: int(frame[i]["score"]) for i in panel}
    old = {i: int(r["old"] == "H") for i, r in panel.items()}
    disclosed = {i: int(r["new"] == "H") for i, r in panel.items() if r["new"]}
    missing = sorted(panel.keys() - disclosed.keys())
    if len(panel) != 674 or len(missing) != 9:
        raise ValueError("Unexpected panel support")
    clocks = {}
    for schedule, prices in PRICES.items():
        rates = dict(zip(("unmatched", "linked", "ambiguous"), prices, strict=True))
        costs = {i: rates[frame[i]["link"]] for i in panel}
        left, a = optima(costs, scores, keys)
        right, b = optima(costs, gain, keys)
        fixed = []
        ranges = []
        for values in product((0, 1), repeat=len(missing)):
            # A given unresolved case must have the same outcome for both rules.
            y = disclosed | dict(zip(missing, values, strict=True))
            fixed.append(sum(y[i] for i in left) - sum(y[i] for i in right))
            amin, amax = hits(a, y)
            bmin, bmax = hits(b, y)
            ranges.append((amin - bmax, amax - bmin))
        clocks[schedule] = {
            "score": len(left),
            "influence": len(right),
            "score_minus_influence": {
                "original": sum(old[i] for i in left) - sum(old[i] for i in right),
                "later": [min(fixed), max(fixed)],
                "changed_in_union": sum(
                    old[i] != disclosed[i] for i in (left | right) & disclosed.keys()
                ),
                "unmatched_in_union": len((left | right) - disclosed.keys()),
            },
            "shared_label_assignments": len(ranges),
            "all_optimal_later": [
                min(lo for lo, hi in ranges),
                max(hi for lo, hi in ranges),
            ],
            "assignments_allowing_either_leader": sum(lo < 0 < hi for lo, hi in ranges),
        }
    return clocks


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=HERE.parents[4])
    root = cli.parse_args().root
    frame = read(
        root / "public/research/federal-oversight/frame.csv.gz", FRAME, "current_record"
    )
    panel = read(HERE / "panel.csv", PANEL, "omb")
    clocks = replay(panel, frame, influence(frame))
    if clocks != json.loads((HERE / "summary.json").read_text())["clocks"]:
        raise ValueError(f"Tier enumeration disagrees with published clocks: {clocks}")
    for name, row in clocks.items():
        print(
            name,
            row["score_minus_influence"]["later"],
            row["all_optimal_later"],
            row["assignments_allowing_either_leader"],
            "/",
            row["shared_label_assignments"],
        )


if __name__ == "__main__":
    main()
