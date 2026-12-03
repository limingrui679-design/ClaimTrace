"""All unknown-positive counts for which a review design has a guaranteed yield advantage."""

import csv
import gzip
import sys
from fractions import Fraction
from itertools import accumulate, groupby

from prepare import OUT
from study import design


def inclusion(size, certain, pools, quota):
    probabilities = [Fraction(0)] * size
    for i in certain:
        probabilities[i] = Fraction(1)
    for name, members in pools.items():
        p = Fraction(quota[name], len(members))
        for i in members:
            probabilities[i] = p
    return probabilities


def bounds_by_count(labels, hybrid, ranked):
    known = Fraction(0)
    unknown = []
    for label, a, b in zip(labels, hybrid, ranked, strict=True):
        if label == "yes":
            known += a - b
        elif label == "unknown":
            unknown.append(a - b)
        elif label != "no":
            raise ValueError(f"invalid disclosure: {label}")
    # Sorted deltas attain both endpoints for every feasible number of unknown positives.
    unknown.sort()
    return zip(
        accumulate(unknown, initial=known),
        accumulate(reversed(unknown), initial=known),
        strict=True,
    )


def classify(bounds):
    low, high = bounds
    if low > 0:
        return "hybrid strictly higher"
    if high < 0:
        return "rank strictly higher"
    if low == high == 0:
        return "tie"
    return "assignment dependent or tie"


def ranges(bounds):
    for label, span in groupby(enumerate(bounds), key=lambda item: classify(item[1])):
        entries = list(span)
        yield entries[0][0], entries[-1][0], label


def main():
    with gzip.open(OUT / "frame.csv.gz", "rt") as source:
        rows = list(csv.DictReader(source))
    labels = [r["declared_high"] for r in rows]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "budget",
            "exploration_share",
            "unknown_records",
            "min_unknown_positives",
            "max_unknown_positives",
            "expected_yield_order",
        )
    )
    for budget in (50, 100, 200):
        ranked = inclusion(len(rows), *design(rows, budget, "rank", 0))
        for share in (0.25, 0.5, 0.75):
            hybrid = inclusion(len(rows), *design(rows, budget, "hybrid", share))
            for interval in ranges(bounds_by_count(labels, hybrid, ranked)):
                writer.writerow((budget, share, labels.count("unknown"), *interval))


if __name__ == "__main__":
    main()
