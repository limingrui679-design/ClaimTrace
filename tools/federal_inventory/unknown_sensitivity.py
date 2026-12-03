"""Paired identification bounds on review yield with unknown agency declarations."""

import csv
import gzip
import math
import sys

from prepare import OUT
from study import design, evaluate


def yield_bounds(labels, proposed, baseline):
    known = []
    unknown = []
    for label, first, second in zip(labels, proposed, baseline, strict=True):
        delta = first - second
        if label == "yes":
            known.append(delta)
        elif label == "unknown":
            unknown.append(delta)
        elif label != "no":
            raise ValueError(f"unrecognised declaration: {label}")
    return math.fsum(known), sorted(unknown)


def bounds_at_count(known, ordered, count):
    if not 0 <= count <= len(ordered):
        raise ValueError("invalid number of high declarations")
    # To attain either endpoint assign the same unknown labels in both policies.
    return known + math.fsum(ordered[:count]), known + math.fsum(
        ordered[len(ordered) - count :]
    )


def main():
    with gzip.open(OUT / "frame.csv.gz", "rt") as src:
        rows = list(csv.DictReader(src))
    labels = [row["declared_high"] for row in rows]
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "budget",
            "hybrid_exploration_share",
            "eligible_records",
            "unknown_records",
            "unknown_positive_count",
            "low_delta_expected_high",
            "high_delta_expected_high",
        )
    )
    for budget in (50, 100, 200):
        base, _, rank = evaluate(rows, *design(rows, budget, "rank", 0), 41027)
        for share in (0.25, 0.5, 0.75):
            stats, _, hybrid = evaluate(
                rows, *design(rows, budget, "hybrid", share), 41027
            )
            known, ordered = yield_bounds(labels, hybrid, rank)
            if not math.isclose(
                known, stats["expected_high"] - base["expected_high"], abs_tol=1e-10
            ):
                raise ValueError("published frontier disagrees with paired expectation")
            for count in (0, len(ordered) // 4, len(ordered) // 2, len(ordered)):
                low, high = bounds_at_count(known, ordered, count)
                out.writerow(
                    (
                        budget,
                        share,
                        len(rows),
                        len(ordered),
                        count,
                        f"{low:.5f}",
                        f"{high:.5f}",
                    )
                )
            lower = known + math.fsum(x for x in ordered if x < 0)
            upper = known + math.fsum(x for x in ordered if x > 0)
            out.writerow(
                (
                    budget,
                    share,
                    len(rows),
                    len(ordered),
                    "unrestricted",
                    f"{lower:.5f}",
                    f"{upper:.5f}",
                )
            )


if __name__ == "__main__":
    main()
