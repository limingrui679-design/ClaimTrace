"""Masked-label audit of verification priorities in a frozen federal inventory."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
DIGEST = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
REPEATS = 200
MASK_SIZE = 426
SEED = 48101
CHECKS = (25, 50, 100)


def weights(root, features):
    sys.path.insert(0, str(root / "tools/federal_inventory"))
    module = importlib.util.spec_from_file_location(
        "federal_study", root / "tools/federal_inventory/study.py"
    )
    assert module and module.loader
    research = importlib.util.module_from_spec(module)
    module.loader.exec_module(research)
    design = research.design

    def probabilities(share):
        fixed, pools, quota = design(features, 100, "hybrid" if share else "rank", share)
        p = {i: 1.0 for i in fixed}
        for group, rows in pools.items():
            p.update({i: quota[group] / len(rows) for i in rows})
        assert len(p) == len(features) and math.isclose(math.fsum(p.values()), 100)
        return p

    rank, mixed = probabilities(0), probabilities(0.5)
    return [mixed[i] - rank[i] for i in range(len(features))]


def make_mask(groups, ids, scenario, seed):
    rng = random.Random(seed)
    if scenario == "uniform":
        return rng.sample(ids, MASK_SIZE)
    candidates = []
    agencies = sorted(groups)
    rng.shuffle(agencies)
    for a in agencies:
        candidates.extend(rng.sample(groups[a], len(groups[a])))
        if len(candidates) >= MASK_SIZE:
            return candidates[:MASK_SIZE]
    raise ValueError("Insufficient candidates")


def schedules(mask, features, delta, seed):
    # No outcomes, current classifications, or text fields enter the queue.
    pool = list(mask)
    random.Random(seed).shuffle(pool)
    return {
        "influence": sorted(
            pool, key=lambda i: (-abs(delta[i]), features[i]["agency"], features[i]["key"])
        ),
        "score": sorted(pool, key=lambda i: (-int(features[i]["score"]), features[i]["key"])),
        "uniform": pool,
    }


def score(mask, queue, outcomes, d, k, prior, agencies):
    checked = set(queue[:k])
    rest = set(mask) - checked
    assert len(checked) == k and len(rest) == len(mask) - k
    actual = math.fsum(d[i] * outcomes[i] for i in rest)
    low = math.fsum(min(d[i], 0) for i in rest)
    high = math.fsum(max(d[i], 0) for i in rest)
    assert low - 1e-10 <= actual <= high + 1e-10
    width = high - low
    mid_error = abs((high + low) / 2 - actual)
    assert mid_error <= width / 2 + 1e-10
    prior_error = abs(prior * math.fsum(d[i] for i in rest) - actual)
    return (
        width,
        mid_error,
        prior_error,
        sum(outcomes[i] for i in checked),
        len({agencies[i] for i in checked}),
    )


def run(root):
    source = root / "public/research/federal-oversight/frame.csv.gz"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == DIGEST
    with gzip.open(source, "rt", encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    y = {
        i: int(r["declared_high"] == "yes")
        for i, r in enumerate(records)
        if r["declared_high"] in ("yes", "no")
    }
    features = [{k: r[k] for k in ("agency", "score", "key")} for r in records]
    agencies = [x["agency"] for x in features]
    assert len(y) == 3160 and sum(y.values()) == 444 and len(records) - len(y) == 426
    d = weights(root, features)
    original = math.fsum(abs(v) for i, v in enumerate(d) if i not in y)
    assert round(original, 5) == 6.78305
    groups = defaultdict(list)
    for i in y:
        groups[agencies[i]].append(i)
    unknown = Counter(agencies[i] for i in range(len(records)) if i not in y)
    unsupported = sum(v for a, v in unknown.items() if a not in groups)
    rows = []
    for design in ("uniform", "agency_cluster"):
        trials = defaultdict(list)
        full = []
        mask_agencies = []
        for j in range(REPEATS):
            m = make_mask(groups, list(y), design, SEED + j)
            assert len(set(m)) == MASK_SIZE and set(m) <= y.keys()
            # Base rate uses visible declarations only. No label from the mask enters it.
            visible = y.keys() - set(m)
            prior = sum(y[i] for i in visible) / len(visible)
            queues = schedules(m, features, d, SEED + 10000 + j)
            assert all(set(q) == set(m) for q in queues.values())
            full.append(math.fsum(abs(d[i]) for i in m))
            mask_agencies.append(len({agencies[i] for i in m}))
            for k in CHECKS:
                for rule, queue in queues.items():
                    trials[k, rule].append(score(m, queue, y, d, k, prior, agencies))
                assert all(
                    trials[k, "influence"][-1][0] <= trials[k, rule][-1][0] + 1e-9
                    for rule in queues
                )
        for (k, rule), v in trials.items():

            def series(j, v=v):
                return [x[j] for x in v]

            paired = [trials[k, "uniform"][j][2] - own[2] for j, own in enumerate(v)]
            rows.append(
                {
                    "mask": design,
                    "checks": k,
                    "rule": rule,
                    "mean_mask_agencies": round(mean(mask_agencies), 3),
                    "initial_width": round(mean(full), 6),
                    "remaining_width": round(mean(series(0)), 6),
                    "midpoint_mae": round(mean(series(1)), 6),
                    "prior_mae": round(mean(series(2)), 6),
                    "median_prior_ae": round(median(series(2)), 6),
                    "p90_prior_ae": round(sorted(series(2))[math.ceil(0.9 * REPEATS) - 1], 6),
                    "prior_beats_uniform": sum(x > 1e-10 for x in paired),
                    "prior_ties_uniform": sum(abs(x) <= 1e-10 for x in paired),
                    "found_yes": round(mean(series(3)), 3),
                    "review_agencies": round(mean(series(4)), 3),
                }
            )
    return {
        "source_sha256": DIGEST,
        "seed": SEED,
        "repetitions": REPEATS,
        "mask_size": MASK_SIZE,
        "known": len(y),
        "declared_yes": sum(y.values()),
        "never_scored": sum(unknown.values()),
        "unsupported_records": unsupported,
        "unknown_agencies": len(unknown),
        "unsupported_agencies": len(unknown.keys() - groups.keys()),
        "unknown_width": round(original, 6),
        "rows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    results = run(args.root.resolve())
    file = HERE / "results.json"
    if args.check:
        if results != json.loads(file.read_text()):
            raise SystemExit("Results changed")
        print("All paired verification budgets, masks and bounds passed.")
    else:
        file.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
