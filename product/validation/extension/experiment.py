"""Freeze an unresolved review queue, test equal clocks and score only complete updates."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAME = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
IDS = "60b1d2c91e877d503b4d845310f9124116b81f01a0e0f770d42e66969619f10f"
BASE = "a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0"
QUEUE = "48baecab50ad61e6231d1c1ef4974d467cc73b1cfe3095e5734d5dadc2184ab3"
ORIGINAL_RESULT = "f15db8ed587fcae9a29b75634e7b5c832c41e77c4bcf65c135283836590efaf9"
LINK = "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory"
BUDGET = 480
COSTS = {"Flat": (10, 10, 10), "Compare": (8, 16, 24), "Search": (16, 8, 24)}
RULES = ("Influence", "Score")
# OMB 2025 Validation/data_dictionary.md section 9, original choices and shorthand.
# Do not infer status by substring, case folding or a different year's terminology.
LABEL = {
    "High-impact": 1,
    "Not High-impact": 0,
    "Presumed High-Impact, but Not High-impact": 0,
    "a) High-impact": 1,
    "b) Presumed high-impact, but determined not high impact": 0,
    "c) Not high-impact": 0,
}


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


def inventory(raw, expected=None):
    """Reject ambiguous columns and row boundaries before attempting linkage."""
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        if not header or any(not x.strip() for x in header) or len(set(header)) != len(header):
            raise ValueError("Missing or duplicate CSV header")
        if expected is not None and set(header) != set(expected):
            raise ValueError("Expected the unchanged 2025 OMB CSV columns in any order")
        rows = []
        for values in reader:
            if len(values) != len(header) or any("\x00" in v for v in values):
                raise ValueError("Invalid CSV record width or null character")
            rows.append(dict(zip(header, values, strict=True)))
        if not rows:
            raise ValueError("No data records")
        return header, rows
    except (UnicodeError, csv.Error):
        raise ValueError("Malformed UTF-8 CSV") from None


def source_id(row):
    # Scope conflicts to an agency. Empty IDs are common and never form a group.
    return row["agency"].strip().casefold(), row["id"].strip().casefold()


def without_id(row):
    # Only detect conflicts. Never transfer a declaration on this reduced key.
    return tuple(row[k] for k in ("agency", "use_case_name", "problem_solved", "benefits"))


def reconcile(original, rows, marks, features, queues):
    """Use only a complete agency's original pending rows, with no new selection."""
    fresh = defaultdict(list)
    ids = Counter()
    assigned = set()
    for row in rows:
        fresh[fingerprint(row)].append(row)
        if row["id"].strip():
            ids[source_id(row)] += 1
            assigned.add(without_id(row))
    mapped, rejected = {}, {}
    for i, h in marks.items():
        ref = original[h]
        matches = fresh.get(h, ())
        count = ids[source_id(ref)]
        if len(matches) > 1:
            rejected[i] = "duplicate_fingerprint"
        elif count > 1:
            rejected[i] = "conflicting_source_id"
        elif not ref["id"].strip() and without_id(ref) in assigned:
            rejected[i] = "conflicting_rekey" if matches else "new_source_id"
        elif not matches:
            rejected[i] = "changed_identity" if count else "no_exact_match"
        elif matches[0]["agency_name"] != ref["agency_name"]:
            rejected[i] = "agency_name_changed"
        elif matches[0]["agency_bureau"] != ref["agency_bureau"]:
            rejected[i] = "bureau_changed"
        else:
            label = matches[0]["is_high_impact"].strip()
            if label in LABEL:
                mapped[i] = LABEL[label]
            else:
                rejected[i] = "unknown_category" if label else "blank"
    eligible = defaultdict(list)
    for i in marks:
        eligible[features[i]["agency"]].append(i)
    scored, deferred = {}, {}
    for agency, group in sorted(eligible.items()):
        reasons = Counter(rejected[i] for i in group if i in rejected)
        if reasons:
            deferred[agency] = {
                "n": len(group),
                "matched_labels": len(group) - sum(reasons.values()),
                "reasons": dict(sorted(reasons.items())),
            }
        else:
            scored[agency] = {
                "n": len(group),
                "high": sum(mapped[i] for i in group),
                "found": {
                    key: sum(mapped[i] for i in group if i in queue)
                    for key, queue in queues.items()
                },
            }
    return dict(matched_labels=len(mapped), scored_groups=scored, unscored_groups=deferred)


def future(raw, marks, features, queues, *, baseline=None, expected_sha256=None):
    """Check the immutable baseline before reading any candidate outcomes."""
    sha = digest(raw)
    if expected_sha256 is not None and sha != expected_sha256:
        raise ValueError("Follow-up SHA-256 mismatch")
    if baseline is None:
        if sha != BASE:
            raise ValueError("A different inventory requires --baseline with the original OMB CSV")
        baseline = raw
    if digest(baseline) != BASE:
        raise ValueError("Original 2025 OMB CSV SHA-256 mismatch")
    header, old = inventory(baseline)
    pending = [r for r in old if not r["is_high_impact"].strip()]
    original = {fingerprint(r): r for r in pending}
    if (
        len(pending) != 426
        or len(marks) != len(pending)
        or len(original) != len(pending)
        or set(original) != set(marks.values())
        or any(features[i]["agency"] != original[h]["agency"] for i, h in marks.items())
    ):
        raise ValueError("Frozen pending identities and baseline differ")
    _, rows = inventory(raw, header)
    result = reconcile(original, rows, marks, features, queues)
    return dict(
        sha256=sha,
        baseline_sha256=BASE,
        queue_sha256=QUEUE,
        input_status="unchanged_baseline" if sha == BASE else "candidate_only",
        expected_sha256_checked=expected_sha256 is not None,
        **result,
    )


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
    parser.add_argument(
        "--followup", type=Path, help="Read-only candidate CSV check. Implies --check."
    )
    parser.add_argument("--baseline", type=Path, help="Original SHA-pinned 2025 OMB CSV")
    parser.add_argument("--expected-sha256", help="Expected digest for the candidate input")
    args = parser.parse_args()
    if args.followup:
        if args.root.resolve() != HERE.parents[2]:
            parser.error("Use the ClaimTrace checkout containing this experiment")
        args.check = True
        sys.dont_write_bytecode = True
        for path, expected in (
            (HERE / "frozen.csv", QUEUE),
            (HERE / "results.json", ORIGINAL_RESULT),
            (HERE / "identities.csv", IDS),
            (args.root / "public/research/federal-oversight/frame.csv.gz", FRAME),
        ):
            if digest(path.read_bytes()) != expected:
                parser.error("Frozen evidence checksum mismatch")
    elif args.baseline is not None or args.expected_sha256 is not None:
        parser.error("--baseline and --expected-sha256 require --followup")
    d, raw, marks, features, queues = run(args.root)
    path = HERE / "frozen.csv"
    if args.check:
        if raw != path.read_bytes():
            raise ValueError("The frozen queue changed")
    else:
        path.write_bytes(raw)
    write_result(d, args.check, announce=not args.followup)
    if args.followup:
        try:
            output = future(
                args.followup.read_bytes(),
                marks,
                features,
                queues,
                baseline=args.baseline.read_bytes() if args.baseline else None,
                expected_sha256=args.expected_sha256,
            )
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(output))


def write_result(d, check, *, announce=True):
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
    if announce:
        print(result["answer"])


if __name__ == "__main__":
    main()
