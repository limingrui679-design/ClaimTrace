"""Which unresolved declarations could narrow the comparison of two review policies?"""

import csv
import gzip
import math
import sys

from prepare import OUT
from study import design, evaluate
from unknown_sensitivity import yield_bounds


def residual_width(weights, n):
    # Resolving a binary label removes |delta probability| independently of its value.
    if not 0 <= n <= len(weights):
        raise ValueError("verification budget exceeds the available declarations")
    ordered = sorted(map(abs, weights), reverse=True)
    full = math.fsum(ordered)
    return (
        full,
        math.fsum(ordered[n:]),
        full * (1 - n / len(ordered)) if ordered else 0.0,
    )


def measure():
    with gzip.open(OUT / "frame.csv.gz", "rt") as fp:
        rows = list(csv.DictReader(fp))
    labels = [r["declared_high"] for r in rows]
    for slots in (50, 100, 200):
        _, _, base = evaluate(rows, *design(rows, slots, "rank", 0), 41027)
        for share in (0.25, 0.5, 0.75):
            _, _, trial = evaluate(rows, *design(rows, slots, "hybrid", share), 41027)
            _, deltas = yield_bounds(labels, trial, base)
            for checks in (0, 1, 5, 10, 25, 50, 100, len(deltas)):
                full, targeted, random = residual_width(deltas, checks)
                yield dict(
                    review_slots=slots,
                    exploration_share=share,
                    declarations_checked=checks,
                    unknown=len(deltas),
                    initial_width=f"{full:.6f}",
                    targeted_width=f"{targeted:.6f}",
                    uniform_mean_width=f"{random:.6f}",
                    removed_pct=f"{100 * (full - targeted) / full:.4f}"
                    if full
                    else "0.0000",
                )


if __name__ == "__main__":
    rows = list(measure())
    w = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
