"""Robust sequencing when an audit stops early or one disclosure is unavailable."""

import argparse
import csv
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "product/validation/extension"
OUT = ROOT / "comparisons/release-order.json"


def evidence():
    data = json.loads((EXT / "source_audit/joint/report.json").read_text())
    raw = (EXT / "frozen.csv").read_bytes()
    if hashlib.sha256(raw).hexdigest() != data["queue_sha256"]:
        raise ValueError("Source hash")
    rows = list(csv.DictReader(raw.decode().splitlines()))
    clocks = data["clocks"]
    if len({r["key"] for r in rows}) != len(rows) or len(rows) != 426:
        raise ValueError("Expected 426 distinct records")
    sizes = Counter(r["agency"] for r in rows)
    impacts = {}
    for agency in sorted(sizes):
        removed = tuple(
            sum(
                int(r[clock + " Score"] != r[clock + " Influence"])
                for r in rows
                if r["agency"] == agency
            )
            for clock in clocks
        )
        if any(removed):
            impacts[agency] = removed
    reference = data["release_plan"]
    for a, v in impacts.items():
        if (
            list(v) != reference["agencies"][a]["removes"]
            or sizes[a] != reference["agencies"][a]["pending"]
        ):
            raise ValueError("Queue advantage counts")
    return impacts, sizes, reference


def widths(impacts, requested, missing):
    # One whole requested agency can fail to answer. Choose its identity jointly
    # with the schedule, before taking a maximum. Count a pending row only once.
    rest = impacts.keys() - requested
    cases = [None, *sorted(requested)] if missing else [None]
    outcomes = {}
    for drop in cases:
        unknown = rest if drop is None else rest | {drop}
        outcomes[drop] = [sum(impacts[a][k] for a in unknown) for k in range(3)]
    drop = max(cases, key=lambda agency: max(outcomes[agency]))
    return max(outcomes[drop]), drop, outcomes[drop]


def attainable(impacts, table, opt, losses):
    """Minimax bottleneck over prefix subsets, independent of order enumeration."""
    # Construct the state values directly from each schedule's remaining width
    # and add back that schedule's largest requested agency when one may fail.
    path = {frozenset(): 0}
    for s in sorted(table, key=len)[1:]:
        scores = []
        for failure in losses:
            direct = max(
                sum(v[k] for a, v in impacts.items() if a not in s)
                + (max(impacts[a][k] for a in s) if failure else 0)
                for k in range(3)
            )
            if direct != table[s][failure][0]:
                raise ValueError("Agency loss differs")
            scores.append(direct - opt[failure][len(s)])
        path[s] = max(max(scores), min(path[s - {a}] for a in s))
    return path[frozenset(impacts)]


def solve(impacts, sizes):
    agencies = sorted(impacts)
    if not agencies or any(
        len(v) != 3 or any(type(t) is not int or t < 0 for t in v)
        for v in impacts.values()
    ):
        raise ValueError("Invalid workload")
    budgets = range(len(agencies) + 1)
    table = {
        frozenset(b): [widths(impacts, set(b), m) for m in (0, 1)]
        for k in budgets
        for b in itertools.combinations(agencies, k)
    }
    opt = [
        [min(x[m][0] for s, x in table.items() if len(s) == k) for k in budgets]
        for m in (0, 1)
    ]
    plans = {}
    for label, modes in (("complete", [0]), ("one_missing", [1]), ("both", [0, 1])):
        ranked = []
        for order in itertools.permutations(agencies):
            costs = [
                table[frozenset(order[:k])][m][0] - opt[m][k]
                for m in modes
                for k in budgets
            ]
            workload = sum((len(order) - j) * sizes[a] for j, a in enumerate(order))
            ranked.append((max(costs), sum(costs), workload, order))
        worst, total, _, best = min(ranked)
        if worst != attainable(impacts, table, opt, modes):
            raise ValueError("Different optimum from bottleneck recursion")
        steps = []
        for k in budgets:
            s = frozenset(best[:k])
            complete, failed = table[s]
            steps.append(
                {
                    "requests": k,
                    "pending": sum(sizes[a] for a in s),
                    "complete": complete[0],
                    "one_missing": failed[0],
                    "missing_witness": failed[1],
                    "widths_for_witness": failed[2],
                    "extra": [complete[0] - opt[0][k], failed[0] - opt[1][k]],
                }
            )
        plans[label] = {
            "order": list(best),
            "worst_extra": worst,
            "sum_extra": total,
            "minimax_orders": sum(x[0] == worst for x in ranked),
            "prefixes": steps,
        }
    return {"fixed_budget_optima": opt, "plans": plans, "orders": len(ranked)}


def run():
    impacts, sizes, reference = evidence()
    result = solve(impacts, sizes)
    if result["fixed_budget_optima"][0] != [r["worst"] for r in reference["minimax"]]:
        raise ValueError("Different perfect-disclosure baseline")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = run()
    if parser.parse_args().check:
        if result != json.loads(OUT.read_text()):
            raise ValueError("Sequence changed")
    else:
        OUT.write_text(json.dumps(result, indent=2) + "\n")
    for label, plan in result["plans"].items():
        print(label, plan["order"], plan["worst_extra"], plan["minimax_orders"])
