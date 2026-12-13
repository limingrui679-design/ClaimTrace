"""Freeze an unresolved review queue, test equal clocks and score only complete updates."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAME = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
IDS = "60b1d2c91e877d503b4d845310f9124116b81f01a0e0f770d42e66969619f10f"
BASE = "a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0"
LINK = "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory"
BUDGET = 480
COSTS = {"Flat": (10, 10, 10), "Compare": (8, 16, 24), "Search": (16, 8, 24)}
RULES = ("Influence", "Score")
LABEL = {"High-impact": 1, "Not High-impact": 0, "Presumed High-Impact, but Not High-impact": 0}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(row):
    fields = ("agency", "id", "use_case_name", "problem_solved", "benefits")
    return digest(json.dumps([row[k] for k in fields], ensure_ascii=True).encode())


def design(root):
    frame = (root / "public/research/federal-oversight/frame.csv.gz").read_bytes()
    assert digest(frame) == FRAME
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(frame).decode())))
    data = (HERE / "identities.csv").read_bytes()
    assert digest(data) == IDS
    frozen = {r["key"]: r for r in csv.DictReader(io.StringIO(data.decode()))}
    pending = [i for i, r in enumerate(rows) if r["declared_high"] == "unknown"]
    assert set(frozen) == {rows[i]["key"] for i in pending} and len(pending) == 426
    marks = {i: frozen[rows[i]["key"]]["fingerprint"] for i in pending}
    assert len(set(marks.values())) == 426
    spec = importlib.util.spec_from_file_location("parent", root / "product/validation/study.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    features = [{k: x[k] for k in ("key", "agency", "link", "score")} for x in rows]
    delta = module.weights(root, [{k: x[k] for k in ("key", "agency", "score")} for x in features])
    unknown = {rows[i]["agency"] for i in pending}
    groups = defaultdict(list)
    for i, r in enumerate(features):
        if r["agency"] not in unknown:
            groups[r["agency"]].append(i)
    assert len(groups) == 32
    ordered = sorted(groups, key=lambda k: (-len(groups[k]), k))
    blocks = [[] for _ in range(4)]
    for j, k in enumerate(ordered):
        idx = j % 4 if (j // 4) % 2 == 0 else 3 - j % 4
        blocks[idx].extend(groups[k])
    assert len(set().union(*blocks)) == sum(map(len, blocks)) == 3158
    assert all(len({features[i]["agency"] for i in block}) == 8 for block in blocks)
    outcomes = {
        i: int(r["declared_high"] == "yes")
        for i, r in enumerate(rows)
        if r["declared_high"] in ("yes", "no")
    }
    return features, delta, outcomes, blocks, pending, marks


def select(group, features, d, cost, rule):
    # Exact zero-one knapsack. Integer picounits make ties reproducible.
    ordered = sorted(group, key=lambda i: features[i]["key"])
    gains = [
        round(abs(d[i]) * 10**12) if rule == "Influence" else int(features[i]["score"])
        for i in ordered
    ]
    unit = math.gcd(*cost.values())
    limit = BUDGET // unit
    best = [(0, 0, 0)] * (limit + 1)
    for j, (i, g) in enumerate(zip(ordered, gains, strict=True)):
        step = cost[i] // unit
        for t in range(limit, step - 1, -1):
            value, n, bits = best[t - step]
            option = (value + g, n + 1, bits | (1 << j))
            if option[:2] > best[t][:2]:
                best[t] = option
    value, n, bits = best[limit]
    chosen = {i for j, i in enumerate(ordered) if (bits >> j) & 1}
    assert len(chosen) == n and sum(cost[i] for i in chosen) <= BUDGET
    assert value == sum(g for g, i in zip(gains, ordered, strict=True) if i in chosen)
    # Independently enumerate item counts by cost tier. For fixed counts the
    # optimum must use the largest gains in each tier.
    tiers = defaultdict(list)
    for i, gain in zip(ordered, gains, strict=True):
        tiers[cost[i]].append(gain)
    buckets = []
    for price, items in sorted(tiers.items(), reverse=True):
        sums = [0]
        for gain in sorted(items, reverse=True)[: BUDGET // price]:
            sums.append(sums[-1] + gain)
        buckets.append((price, sums))

    def check(t, budget):
        price, sums = buckets[t]
        available = min(budget // price, len(sums) - 1)
        if t == len(buckets) - 1:
            return sums[available]
        return max(sums[x] + check(t + 1, budget - price * x) for x in range(available + 1))

    assert value == check(0, BUDGET)
    return chosen


def inspect(group, chosen, d, cost, labels=None):
    rest = set(group) - chosen
    low = math.fsum(min(0, d[i]) for i in rest)
    high = math.fsum(max(0, d[i]) for i in rest)
    assert math.isclose(high - low, math.fsum(abs(d[i]) for i in rest))
    record = {
        "checked": len(chosen),
        "minutes": sum(cost[i] for i in chosen),
        "width": round(high - low, 8),
    }
    if labels is not None:
        assert all(i in labels for i in group)
        assert low - 1e-8 <= math.fsum(d[i] * labels[i] for i in rest) <= high + 1e-8
        record["found"] = sum(labels[i] for i in chosen)
    return record


def future(raw, marks, features, queues):
    fresh = defaultdict(list)
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        fresh[fingerprint(row)].append(LABEL.get(row["is_high_impact"].strip()))
    mapped = {
        i: fresh[h][0] for i, h in marks.items() if len(fresh[h]) == 1 and fresh[h][0] is not None
    }
    eligible = defaultdict(list)
    for i in marks:
        eligible[features[i]["agency"]].append(i)
    scored = {}
    for agency, ids in eligible.items():
        if all(i in mapped for i in ids):
            scored[agency] = {
                "n": len(ids),
                "high": sum(mapped[i] for i in ids),
                "found": {
                    key: sum(mapped[i] for i in ids if i in queue) for key, queue in queues.items()
                },
            }
    if digest(raw) == BASE:
        assert all(fresh[h] == [None] for h in marks.values())
    return dict(sha256=digest(raw), matched_labels=len(mapped), scored_groups=scored)


def run(root):
    features, d, labels, blocks, unknown, marks = design(root)
    summary = {}
    plans = {}
    queues = {}
    for name, values in COSTS.items():
        unit = dict(zip(("unmatched", "linked", "ambiguous"), values, strict=True))
        costs = {i: unit[r["link"]] for i, r in enumerate(features)}
        summary[name] = {}
        for rule in RULES:
            key = f"{name} {rule}"
            queues[key] = select(unknown, features, d, costs, rule)
            plans[key] = inspect(unknown, queues[key], d, costs)
            trials = []
            for block in blocks:
                picks = select(block, features, d, costs, rule)
                record = inspect(block, picks, d, costs, labels)
                record["agencies"] = sorted({features[i]["agency"] for i in block})
                record["rows"] = len(block)
                trials.append(record)
            summary[name][rule] = {
                "folds": trials,
                **{
                    k: round(sum(x[k] for x in trials) / 4, 6)
                    for k in ("minutes", "found", "checked", "width")
                },
            }
        assert summary[name]["Influence"]["width"] <= summary[name]["Score"]["width"] + 1e-8
    stream = io.StringIO()
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(["key", "agency", *queues.keys()])
    for i in unknown:
        w.writerow(
            [
                features[i]["key"],
                features[i]["agency"],
                *(int(i in queue) for queue in queues.values()),
            ]
        )
    return (
        dict(
            profile_minutes={k: list(v) for k, v in COSTS.items()},
            disjoint=summary,
            pending=plans,
            unknown=len(unknown),
            by_agency=dict(sorted(Counter(features[i]["agency"] for i in unknown).items())),
            queue_sha256=digest(stream.getvalue().encode()),
        ),
        stream.getvalue().encode(),
        marks,
        features,
        queues,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--followup", type=Path)
    args = parser.parse_args()
    d, raw, marks, features, queues = run(args.root)
    path = HERE / "frozen.csv"
    if args.check:
        if raw != path.read_bytes():
            raise ValueError("The frozen queue changed")
    else:
        path.write_bytes(raw)
    write_result(d, args.check)
    if args.followup:
        print(json.dumps(future(args.followup.read_bytes(), marks, features, queues)))


def write_result(d, check):
    summary = d["disjoint"]
    score = summary["Compare"]["Score"]
    influence = summary["Compare"]["Influence"]
    result = {
        "title": "What changes when reviews have the same time budget?",
        "answer": (
            f"When matched records take twice as long, score finds {score['found']:.2f} "
            f"high-impact declarations per shift versus {influence['found']:.2f} for influence. "
            f"Influence leaves less uncertainty in policy comparisons "
            f"({influence['width']:.2f} versus {score['width']:.2f} expected cases)."
        ),
        "metric": "Mean high-impact declarations per modeled 8-hour shift",
        "unit": "",
        "digits": 2,
        "rows": [
            [
                f"{k} / {rule.lower()}",
                row["found"],
                f"{row['checked']:.2f} checks. Remaining width {row['width']:.2f} cases.",
            ]
            for k, p in summary.items()
            for rule, row in p.items()
        ],
        "method": (
            "We split 3,158 known cases into four groups of eight agencies with no overlap. "
            "Each queue optimizes a 480-minute budget. Flat gives every check 10 minutes. "
            "Compare doubles the time for linked records. Search doubles it for unmatched "
            "ones. Both variable schedules give ambiguous links 24 minutes."
        ),
        "boundary": (
            "Minutes are assumptions. We froze six selections for 426 unresolved records. "
            "No later row-level labels were verified, so the pending groups have no score."
        ),
        "source": "OMB 2024 and 2025 federal AI use case inventories",
        "sourceUrl": LINK,
        "details": d,
    }
    path = HERE / "results.json"
    if check:
        if json.loads(path.read_bytes()) != result:
            raise ValueError("Recomputed results differ from results.json")
    else:
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(result["answer"])


if __name__ == "__main__":
    main()
