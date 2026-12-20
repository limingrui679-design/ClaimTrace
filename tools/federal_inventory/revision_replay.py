"""Reproduce the review choices using only anonymous, pinned cell counts."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from fractions import Fraction
from functools import reduce
from math import ceil, comb

from replay_sources import LINKED, PANEL, PINS, REV, ROOT, check

DATA = ROOT / "showcase/revision-data.js"
OUTPUT = ROOT / "showcase/revision-review.csv"
POLICIES = ("random", "prior", "edits", "combined")
BUDGETS = (1, 5, 10, 20, 50, 100)


def rank(rule, previous_high, edited):
    """Only two input bits. The updated declaration cannot affect this priority."""
    return {
        "random": 0,
        "prior": int(previous_high),
        "edits": int(edited),
        "combined": int(previous_high) + int(edited),
    }[rule]


def choose(strata, budget):
    """Exact distribution of hits under simple random sampling in the cutoff tie."""
    check(0 <= budget <= sum(n for n, h in strata.values()), "budget outside queue")
    fixed = 0
    for score, (n, hits) in sorted(strata.items(), reverse=True):
        check(n > 0 and 0 <= hits <= n, "invalid cell")
        if budget >= n:
            fixed += hits
            budget -= n
        else:
            denom = comb(n, budget)
            return {
                fixed + i: Fraction(comb(hits, i) * comb(n - hits, budget - i), denom)
                for i in range(max(0, budget - (n - hits)), min(budget, hits) + 1)
            }
    return {fixed: Fraction(1)}


def product(a, b):
    result = defaultdict(Fraction)
    for i, p in a.items():
        for j, q in b.items():
            result[i + j] += p * q
    return dict(result)


def edited(c):
    return c["stage"] or c["problem"] or c["benefits"]


def changes(c):
    return (c["old_status"] == "H") != (c["new_status"] == "H")


def evaluate(cells, rule, budget, event=changes):
    groups = defaultdict(lambda: [0, 0])
    for c in cells:
        s = rank(rule, c["old_status"] == "H", edited(c))
        groups[s][0] += c["n"]
        groups[s][1] += c["n"] * event(c)
    return choose(groups, budget)


def count(r):
    c = Counter(
        {
            k: r[k]
            for k in (
                "old",
                "new",
                "common_ids",
                "id_only_changes",
                "position_only_alerts",
            )
        }
    )
    for x in r["cells"]:
        u, v, z = x["old_status"], x["new_status"], x["previous_at_position"]
        check(
            u in ("H", "P", "N") and v in ("H", "P", "N") and z in ("H", "P", "N", "-"),
            "bad declaration",
        )
        check(
            x["position"] in ("same", "other", "out")
            and (x["position"] == "out") == (z == "-")
            and (x["position"] != "same" or u == z),
            "invalid order control",
        )
        n = x["n"]
        check(type(n) is int and n > 0, "invalid cell size")
        changed = changes(x)
        c["linked"] += n
        c["gain"] += n * (changed and v == "H")
        c["loss"] += n * (changed and u == "H")
        c["edited"] += n * edited(x)
        c["silent"] += n * (changed and not edited(x))
        c["changed"] += n * changed
        c["moved"] += n * (x["position"] == "other")
        if z == "-":
            c["unpaired_position"] += n
            c["out_of_range_changes"] += n * changed
            continue
        flag = (z == "H") != (v == "H")
        c["position_comparable"] += n
        c["position_alerts"] += n * flag
        c["false_alerts"] += n * (flag and not changed)
        c["missed_alerts"] += n * (changed and not flag)
        c["correct_alerts"] += n * (changed and flag)
    for k in (
        "position_comparable",
        "position_alerts",
        "false_alerts",
        "missed_alerts",
        "correct_alerts",
        "out_of_range_changes",
        "unpaired_position",
    ):
        c[k] += 0
    check(
        0 < c["linked"] <= c["common_ids"] <= min(r["old"], r["new"]),
        "identity counts disagree",
    )
    check(
        c["changed"]
        == c["gain"] + c["loss"]
        == c["missed_alerts"] + c["correct_alerts"] + c["out_of_range_changes"],
        "alert arithmetic",
    )
    check(
        c["position_comparable"] + c["unpaired_position"] == c["linked"]
        and c["position_alerts"] == c["correct_alerts"] + c["false_alerts"],
        "position arithmetic",
    )
    return c


def stats(rows, pct, rule):
    sizes = [ceil(Fraction(pct * sum(c["n"] for c in r["cells"]), 100)) for r in rows]
    dist = reduce(
        product,
        (evaluate(r["cells"], rule, n) for r, n in zip(rows, sizes)),
        {0: Fraction(1)},
    )
    check(sum(dist.values()) == 1, "tie probabilities do not sum to one")
    m = sum(c["n"] for r in rows for c in r["cells"] if changes(c))

    def new_high(c):
        return changes(c) and c["new_status"] == "H"

    gains = sum(
        i * p
        for r, n in zip(rows, sizes)
        for i, p in evaluate(r["cells"], rule, n, new_high).items()
    )
    avg = sum(i * p for i, p in dist.items())
    check(0 <= gains <= avg <= m, "invalid directional count")
    return dict(
        reviews=sum(sizes),
        new_high=round(float(gains), 8),
        retired_high=round(float(avg - gains), 8),
        expected=round(float(avg), 8),
        low=min(dist),
        high=max(dist),
        p_all=float(dist.get(m, 0)) if m else None,
    )


def study():
    panel = json.loads(PANEL.read_text())
    check(
        panel["source_pin"] == hashlib.sha256(PINS.read_bytes()).hexdigest()
        and panel["revision"] == REV,
        "source lock mismatch",
    )
    pairs = panel["pairs"]
    check(
        len({(p["agency"], p["start"], p["end"]) for p in pairs}) == len(pairs),
        "duplicate comparison",
    )
    pins = json.loads(PINS.read_text())
    out = []
    for horizon in ("endpoint", "adjacent"):
        frame = [r for r in pairs if r[horizon]]
        for agency in ["All"] + sorted(LINKED):
            rows = [r for r in frame if agency in ("All", r["agency"])]
            if agency != "All":
                check(
                    len(rows)
                    == (1 if horizon == "endpoint" else len(pins[agency]) - 1),
                    "missing period",
                )
            totals = Counter()
            for row in rows:
                totals.update(count(row))
            counts = dict(sorted(totals.items()))
            out.append(
                dict(
                    horizon=horizon,
                    agency=agency,
                    pairs=len(rows),
                    **counts,
                    choices=[
                        dict(percent=p, rule=rule, **stats(rows, p, rule))
                        for p in BUDGETS
                        for rule in POLICIES
                    ]
                )
            )
    return out


def tables():
    result = study()
    flat = [
        {**{k: v for k, v in r.items() if k != "choices"}, **s}
        for r in result
        for s in r["choices"]
    ]
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=list(flat[0]), lineterminator="\n")
    wr.writeheader()
    wr.writerows(flat)
    return {
        OUTPUT: buf.getvalue(),
        DATA: "// Generated by tools/federal_inventory/revision_replay.py\nwindow.revisionReplay = "
        + json.dumps(result, separators=(",", ":"))
        + ";\n",
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    for p, data in tables().items():
        if args.write:
            p.write_text(data)
        else:
            check(p.read_text() == data, str(p.name) + " differs from offline replay")
        print(p.name, "verified")


if __name__ == "__main__":
    main()
