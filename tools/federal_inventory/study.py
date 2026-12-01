"""Allocate finite audit slots and quantify capture, population coverage, and design-based uncertainty."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import random
from statistics import mean, stdev

from prepare import OUT, writecsv


def stratify(group_sizes, slots):
    if slots == 0:
        return {k: 0 for k in group_sizes}
    if slots < len(group_sizes) or slots > sum(group_sizes.values()):
        raise ValueError("Infeasible stratified budget")
    allocation = {k: 1 for k in group_sizes}
    total = sum(group_sizes.values())
    for _ in range(slots - len(allocation)):
        k = max(
            (s for s, n in group_sizes.items() if allocation[s] < n),
            key=lambda s: (slots * group_sizes[s] / total - allocation[s], s),
        )
        allocation[k] += 1
    return allocation


def design(rows, budget, method, share):
    ranking = sorted(
        range(len(rows)), key=lambda i: (-int(rows[i]["score"]), rows[i]["key"])
    )
    explore = budget if method == "random" else int(math.ceil(budget * share))
    certain = ranking[: budget - explore]
    fixed = set(certain)
    sizes = Counter(r["agency"] for r in rows)
    major = set(sorted(sizes, key=lambda a: (-sizes[a], a))[:8])
    pools = defaultdict(list)
    for i, r in enumerate(rows):
        if i not in fixed:
            key = (
                "all"
                if method == "random"
                else (r["agency"] if r["agency"] in major else "other")
            )
            pools[key].append(i)
    quota = stratify({s: len(g) for s, g in pools.items()}, explore)
    return certain, dict(pools), quota


def no_agency(n, c, m):
    return 0.0 if m > n - c else math.comb(n - c, m) / math.comb(n, m)


def evaluate(rows, certain, pools, quota, seed):
    rng = random.Random(seed)
    y = [r["declared_high"] == "yes" for r in rows]
    unknown = [r["declared_high"] == "unknown" for r in rows]
    agencies = {r["agency"] for r in rows}
    pc = [0.0] * len(rows)
    sample = list(certain)
    for i in certain:
        pc[i] = 1.0
    expect = sum(y[i] for i in certain)
    ambiguity = sum(unknown[i] for i in certain)
    var = 0.0
    htvar = 0.0
    absence = {
        s: float(not any(rows[i]["agency"] == s for i in certain)) for s in agencies
    }
    for s, g in pools.items():
        m = quota[s]
        n = len(g)
        c = sum(y[i] for i in g)
        p = m / n
        for i in g:
            pc[i] = p
        expect += p * c
        ambiguity += p * sum(unknown[i] for i in g)
        svar = c * (n - c) / (n * (n - 1)) if n > 1 else 0
        v = m * (1 - p) * svar
        var += v
        htvar += v / (p * p) if p else 0
        ag = Counter(rows[i]["agency"] for i in g)
        for a, ct in ag.items():
            absence[a] *= no_agency(n, ct, m)
        sample.extend(rng.sample(g, m))
    supported = all(p > 0 for p in pc)
    est = sum(y[i] / pc[i] for i in sample) if supported else None
    stats = {
        "expected_high": expect,
        "yield_sd": math.sqrt(var),
        "expected_unknown": ambiguity,
        "max_if_unknown_high": expect + ambiguity,
        "expected_agencies": sum(1 - z for z in absence.values()),
        "inclusion_support": sum(p > 0 for p in pc),
        "min_probability": min(pc),
        "known_high_total_hat": est,
        "known_high_total_design_sd": math.sqrt(htvar) if supported else None,
        "selected_high_seeded": sum(y[i] for i in sample),
        "selected_unknown_seeded": sum(unknown[i] for i in sample),
    }
    return stats, sample, pc


def run(out):
    with gzip.open(OUT / "frame.csv.gz", "rt", encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    out.mkdir(parents=True, exist_ok=True)
    cases = [
        ("random", 1.0),
        ("stratified", 1.0),
        ("rank", 0.0),
        ("hybrid", 0.25),
        ("hybrid", 0.5),
        ("hybrid", 0.75),
    ]
    area = []
    frontier = []
    queues = []
    checkpoints = []
    for budget in (50, 100, 200):
        for m, q in cases:
            fixed, pools, quota = design(rows, budget, m, q)
            rec, selected, prob = evaluate(rows, fixed, pools, quota, 41027)
            assert len(set(selected)) == budget and abs(sum(prob) - budget) < 1e-8
            score = {"budget": budget, "allocation": m, "random_share": q, **rec}
            frontier.append(score)
            for agency in sorted({r["agency"] for r in rows}):
                indices = [i for i, r in enumerate(rows) if r["agency"] == agency]
                area.append(
                    {
                        "budget": budget,
                        "allocation": m,
                        "random_share": q,
                        "agency": agency,
                        "eligible": len(indices),
                        "expected_draws": sum(prob[i] for i in indices),
                        "expected_high": sum(
                            prob[i]
                            for i in indices
                            if rows[i]["declared_high"] == "yes"
                        ),
                    }
                )
            if budget == 100:
                for i in selected:
                    r = rows[i]
                    queues.append(
                        {
                            "allocation": m,
                            "random_share": q,
                            "key": r["key"],
                            "source_ref": r["source_ref"],
                            "agency": r["agency"],
                            "score": r["score"],
                            "cues": r["cues"],
                            "inclusion_probability": prob[i],
                        }
                    )
                # Simulate the actual sample design; the analytic expectation does not use Monte Carlo.
                rng = random.Random(32425)
                levels = [
                    {i for i in g if rows[i]["declared_high"] == "yes"}
                    for g in pools.values()
                ]
                fixed_yes = sum(rows[i]["declared_high"] == "yes" for i in fixed)
                sim = [
                    fixed_yes
                    + sum(
                        len(pos.intersection(rng.sample(g, quota[s])))
                        for (s, g), pos in zip(pools.items(), levels)
                    )
                    for _ in range(1000)
                ]
                err = abs(mean(sim) - rec["expected_high"])
                assert err <= max(0.05, 5 * rec["yield_sd"] / math.sqrt(len(sim)))
                checkpoints.append(
                    {
                        "allocation": m,
                        "random_share": q,
                        "design_draws": len(sim),
                        "observed_mean": mean(sim),
                        "analytic_mean": rec["expected_high"],
                        "observed_sd": stdev(sim),
                        "analytic_sd": rec["yield_sd"],
                    }
                )
    for name, records in (
        ("frontier", frontier),
        ("agencies", area),
        ("seeded-queues", queues),
        ("sampling-check", checkpoints),
    ):
        writecsv(out / (name + ".csv"), records)
    labels = Counter(r["declared_high"] for r in rows)
    transitions = Counter(
        (
            r["previous_classification"] or "(blank)",
            r["current_classification"] or "(blank)",
        )
        for r in rows
        if r["link"] == "linked"
    )
    writecsv(
        out / "classification-crosswalk.csv",
        [
            {"2024_disclosure": k[0], "2025_disclosure": k[1], "matched_cases": v}
            for k, v in sorted(transitions.items())
        ],
    )
    (out / "summary.json").write_text(
        json.dumps(
            {
                "frame": len(rows),
                "agency_count": len({r["agency"] for r in rows}),
                "outcomes": dict(labels),
                "policy_cells": len(frontier),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=OUT)
    run(p.parse_args().out)
