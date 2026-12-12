"""Exhaustively mask whole agencies while matching the size of the OMB missing block."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import math
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
FRAME = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
LINK = "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory"
METHODS = (
    "Influence",
    "Review score",
    "Outside rate",
    "Protected rate",
    "Random ties",
    "Uniform draw",
)
BUDGETS = (25, 50, 100)


def weight_changes(root, features):
    """Reuse the two published 100-slot designs. The input has no declaration field."""
    spec = importlib.util.spec_from_file_location(
        "paired_design", root / "product/validation/study.py"
    )
    assert spec and spec.loader
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    d = base.weights(root, features)
    assert abs(math.fsum(d)) < 1e-10 and sum(x < 0 for x in d) == 50
    return d


def combinations(groups, target):
    """All subsets of the same size and row count as the eight missing agencies."""
    names = sorted(groups)
    m = len(names)
    n, size = len(target), sum(target)
    count = Counter({(0, 0): 1})
    for key in names:
        count.update(
            {
                (a + 1, b + len(groups[key])): v
                for (a, b), v in count.items()
                if a < n and b + len(groups[key]) <= size
            }
        )

    def collect(start, left, rows, chosen):
        if not left:
            if not rows:
                yield chosen
            return
        for j in range(start, m - left + 1):
            key = names[j]
            remaining = rows - len(groups[key])
            if remaining >= left - 1:
                yield from collect(j + 1, left - 1, remaining, (*chosen, key))

    matches = list(collect(0, n, size, ()))
    assert len(matches) == count[n, size]
    return matches


def summaries(values):
    return {k: round(mean(row[k] for row in values), 6) for k in values[0]}


def evaluate(root):
    src = root / "public/research/federal-oversight/frame.csv.gz"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == FRAME
    with gzip.open(src, "rt", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    features = [{k: v[k] for k in ("score", "agency", "key")} for v in rows]
    label = {
        i: int(r["declared_high"] == "yes")
        for i, r in enumerate(rows)
        if r["declared_high"] in ("yes", "no")
    }
    assert len(label) == 3160 and sum(label.values()) == 444
    d = weight_changes(root, features)
    key = [f["key"] for f in features]
    agency = [f["agency"] for f in features]
    score = [int(f["score"]) for f in features]
    assert len(set(key)) == len(rows)
    missing = Counter(agency[i] for i in range(len(rows)) if i not in label)
    groups = defaultdict(list)
    for i in label:
        if agency[i] not in missing:
            groups[agency[i]].append(i)
    disclosed = {agency[i] for i in label}
    target = sorted((missing[k] for k in missing if k not in disclosed), reverse=True)
    assert (
        len(groups) == 32
        and len(target) == 8
        and sum(target) == 425
        and sum(missing.values()) == 426
    )
    matches = combinations(groups, target)

    # Per-agency summaries make the training data explicit in each fold.
    counts = {a: Counter(score[i] for i in g) for a, g in groups.items()}
    yes = {a: Counter(score[i] for i in g if label[i]) for a, g in groups.items()}
    levels = sorted(set(score))
    stats = defaultdict(list)
    freq = Counter()
    distance_counts = Counter()
    for masked in matches:
        freq.update(masked)
        held = sorted((len(groups[k]) for k in masked), reverse=True)
        distance = sum(abs(x - y) for x, y in zip(target, held, strict=True)) // 2
        distance_counts[distance] += 1
        training = groups.keys() - set(masked)
        nt = {k: sum(counts[a][k] for a in training) for k in levels}
        yt = {k: sum(yes[a][k] for a in training) for k in levels}
        assert sum(nt.values()) == 2733
        prior = sum(yt.values()) / sum(nt.values())
        # Ten pseudo-observations stabilize sparse scores. Never use test outcomes.
        rates = {k: (yt[k] + 10 * prior) / (nt[k] + 10) for k in levels}
        mask = list(chain.from_iterable(groups[a] for a in masked))
        orders = [
            sorted(mask, key=lambda i: (-abs(d[i]), agency[i], key[i])),
            sorted(mask, key=lambda i: (-score[i], key[i])),
            sorted(mask, key=lambda i: (-rates[score[i]], -abs(d[i]), key[i])),
            sorted(mask, key=lambda i: (abs(d[i]) <= 0.5, -rates[score[i]], -abs(d[i]), key[i])),
        ]
        assert all(set(order) == set(mask) for order in orders)
        # Reveal test labels only after fixing all four rankings. Uniform results
        # are exact expectations by linearity of each indicator.
        tally = Counter(score[i] for i in mask)
        found = Counter(score[i] for i in mask if label[i])
        mass = defaultdict(float)
        for i in mask:
            mass[score[i]] += abs(d[i])
        positives = sum(label[i] for i in mask)
        full = math.fsum(abs(d[i]) for i in mask)
        for k in BUDGETS:
            hit = []
            width = []
            for order in orders:
                hit.append(sum(label[i] for i in order[:k]))
                width.append(full - math.fsum(abs(d[i]) for i in order[:k]))
                assert hit[-1] + sum(label[i] for i in order[k:]) == positives
                low = math.fsum(min(0, d[i]) for i in order[k:])
                high = math.fsum(max(0, d[i]) for i in order[k:])
                truth = math.fsum(d[i] for i in order[k:] if label[i])
                assert low - 1e-10 <= truth <= high + 1e-10
                assert abs(high - low - width[-1]) < 1e-10
            # Marginalize over every uniform permutation of tied review scores.
            cutoff = score[orders[1][k - 1]]
            strict = [v for v in tally if v > cutoff]
            fraction = (k - sum(tally[v] for v in strict)) / tally[cutoff]
            assert 0 < fraction <= 1
            hit.append(sum(found[v] for v in strict) + fraction * found[cutoff])
            width.append(full - sum(mass[v] for v in strict) - fraction * mass[cutoff])
            hit.append(positives * k / len(mask))
            width.append(full * (1 - k / len(mask)))
            assert min(width) >= width[0] - 1e-10
            record = {"positives": positives, "initial_width": full}
            for i, name in enumerate(METHODS):
                record[name + "_found"] = hit[i]
                record[name + "_width"] = width[i]
            record["protected_beats_score"] = int(hit[3] > hit[1])
            record["protected_ties_score"] = int(hit[3] == hit[1])
            record["protected_loses_score"] = int(hit[3] < hit[1])
            record["protected_covers_score"] = int(
                hit[3] >= hit[1] and width[3] <= width[1] + 1e-10
            )
            record["protected_minus_random_ties"] = hit[3] - hit[4]
            stats["all", k].append(record)
            if distance <= 50:
                stats["close", k].append(record)
    return {
        "size_profile": target,
        "patterns": len(matches),
        "agency_frequency": {name: freq[name] for name in sorted(groups)},
        "closest_transfers": min(distance_counts),
        "profile_within_50": len(stats["close", 50]),
        "budgets": {s: {str(k): summaries(stats[s, k]) for k in BUDGETS} for s in ["all", "close"]},
    }


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--root", type=Path, required=True)
    args.add_argument("--check", action="store_true")
    opts = args.parse_args()
    details = evaluate(opts.root)
    write_result(details, opts.check)


def write_result(details, check):
    small = details["budgets"]["all"]["25"]
    medium = details["budgets"]["all"]["50"]
    result = {
        "title": "Does the best review queue change with the budget?",
        "answer": (
            f"With 25 checks, the protected queue found {small['Protected rate_found']:.2f} "
            f"high-impact declarations on average versus {small['Review score_found']:.2f} "
            f"by score. With 50, score led {medium['Review score_found']:.2f} to "
            f"{medium['Protected rate_found']:.2f}. Randomizing score ties preserved the reversal."
        ),
        "metric": "Mean high-impact declarations found in 50 checks",
        "unit": "",
        "digits": 2,
        "rows": [
            [
                name,
                medium[name + "_found"],
                f"{small[name + '_found']:.2f} at 25 checks. "
                f"At 50 checks the width is {medium[name + '_width']:.2f} cases.",
            ]
            for name in METHODS
        ],
        "method": (
            f"Each of {details['patterns']:,} tests hides eight whole agencies with 425 known "
            "declarations, matching the size of the missing agency block. Outside rates use "
            "2,733 records from other agencies. The protected queue first checks large changes "
            "in selection probability, then follows those rates. Width measures remaining "
            "uncertainty in the expected difference between two policies."
        ),
        "boundary": (
            "The sets overlap. These trials cannot establish what the eight missing agencies "
            "would declare. Agency classifications alone cannot establish harm."
        ),
        "source": "OMB federal AI use case inventories, 2024 and 2025",
        "sourceUrl": LINK,
        "details": details,
    }
    path = HERE / "results.json"
    if check:
        if result != json.loads(path.read_bytes()):
            raise ValueError("Recomputed results differ from results.json")
    else:
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(result["answer"])


if __name__ == "__main__":
    main()
