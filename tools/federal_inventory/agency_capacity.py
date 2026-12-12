"""Maximize identification-width reduction subject to per-agency verification capacity."""

import csv
import gzip
import math
import sys
from collections import Counter

from prepare import OUT
from study import design, evaluate


def measure():
    with gzip.open(OUT / "frame.csv.gz", "rt") as f:
        rows = list(csv.DictReader(f))
    _, _, base = evaluate(rows, *design(rows, 100, "rank", 0), 41027)
    for share in (0.25, 0.5, 0.75):
        _, _, hybrid = evaluate(rows, *design(rows, 100, "hybrid", share), 41027)
        weights = sorted(
            (
                (abs(t - b), r["agency"], r["source_ref"], r["key"])
                for t, b, r in zip(hybrid, base, rows, strict=True)
                if r["declared_high"] == "unknown"
            ),
            key=lambda item: (-item[0], item[1], item[3]),
        )
        total = math.fsum(r[0] for r in weights)
        for slots in (25, 50, 100):
            free = total - math.fsum(r[0] for r in weights[:slots])
            for cap in (2, 5, 10, slots):
                count = Counter()
                checked = []
                for row in weights:
                    if count[row[1]] < cap:
                        checked.append(row)
                        count[row[1]] += 1
                    if len(checked) == slots:
                        break
                # Sorting by value and accepting feasible records is exact for disjoint agency caps.
                budget = sum(
                    min(cap, n) for n in Counter(r[1] for r in weights).values()
                )
                assert len(checked) == min(slots, budget) and max(count.values()) <= cap
                left = total - math.fsum(r[0] for r in checked)
                assert left >= free - 1e-10
                yield {
                    "scenario": f"{int(share * 100)}% exploration / {slots} checks / cap {cap}",
                    "completed_slots": len(checked),
                    "agencies": len(count),
                    "unfilled": slots - len(checked),
                    "original_width": f"{total:.5f}",
                    "unrestricted_width": f"{free:.5f}",
                    "capped_width": f"{left:.5f}",
                    "first_record": checked[0][2],
                    "first_agency": checked[0][1],
                    "first_record_key": checked[0][3],
                }


if __name__ == "__main__":
    rows = list(measure())
    out = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
