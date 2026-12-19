"""Joint support of frozen score-minus-influence discoveries over three time assumptions."""

import argparse
import csv
import io
import itertools
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE.parents[1]
sys.path.insert(0, str(EXT))
import experiment as frozen

CLOCKS = tuple(frozen.COSTS)
ZERO = (0, 0, 0)
LEDGER = "9662013ce117e4d73d8f99d360d1484fe6f94e73cda9c0f054157a1b065f587b"


def pinned(path, expected):
    data = path.read_bytes()
    if frozen.digest(data) != expected:
        raise ValueError(f"Changed input: {path.name}")
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    index = {row["key"]: row for row in rows}
    if len(rows) != len(index) or len(index) != 426:
        raise ValueError("Expected 426 distinct pending keys")
    return index


def inputs(raw=None, baseline=None, expected=None):
    picks = pinned(EXT / "frozen.csv", frozen.QUEUE)
    ids = pinned(EXT / "identities.csv", frozen.IDS)
    ledger = pinned(HERE.parent / "records.csv", LEDGER)
    for k, r in picks.items():
        if not (
            r["agency"] == ledger[k]["agency"] == ids[k]["agency"]
            and ledger[k]["fingerprint"] == ids[k]["fingerprint"]
        ):
            raise ValueError("Different identities across inputs")
    selectors = [f"{c} {r}" for c in CLOCKS for r in frozen.RULES]
    queues = {s: {k for k, r in picks.items() if r[s] == "1"} for s in selectors}
    receipt = None
    if raw is not None:
        # Reuse the complete-agency gate. No partial matches, manual guesses or fresh ranking.
        receipt = frozen.future(
            raw,
            {k: r["fingerprint"] for k, r in ids.items()},
            picks,
            queues,
            baseline=baseline,
            expected_sha256=expected,
        )
    groups = defaultdict(list)
    rows = []
    for k, r in picks.items():
        effect = tuple(int(r[c + " Score"]) - int(r[c + " Influence"]) for c in CLOCKS)
        groups[r["agency"]].append(effect)
        if any(effect):
            rows.append((r["agency"], int(ledger[k]["csv_record"]), k, *effect))
    return dict(sorted(groups.items())), sorted(rows), receipt


def total(vectors):
    return tuple(map(sum, zip(ZERO, *vectors, strict=True)))


def limits(vectors, offset=ZERO):
    extrema = [total(tuple(f(0, x) for x in v) for v in vectors) for f in (min, max)]
    return [list(total((offset, end))) for end in extrema]


def support(vectors, offset=ZERO):
    """Bit i marks a reachable triple. The bounding box contains every partial sum."""
    lo, hi = limits(vectors, offset)
    a, b, c = [y - x + 1 for x, y in zip(lo, hi, strict=True)]

    def code(x, y, z):
        return x + a * (y + b * z)

    def index(v):
        return code(*v) - code(*lo)

    bits = 1 << index(offset)
    for v in vectors:
        step = code(*v)
        bits |= bits << step if step > 0 else bits >> -step

    def contains(v):
        return all(x <= p <= y for p, x, y in zip(v, lo, hi, strict=True)) and bool(
            bits & (1 << index(v))
        )

    return bits.bit_count(), a * b * c, contains


def conditional(vectors, offset, axis, sign):
    """At one marginal endpoint, fix just the labels forced by its direction."""
    base = total([offset] + [v for v in vectors if sign * v[axis] > 0])
    return limits([v for v in vectors if not v[axis]], base)


def joint(vectors, offset=ZERO, query=None):
    lo, hi = limits(vectors, offset)
    count, box, contains = support(vectors, offset)
    data = {
        "lower": lo,
        "upper": hi,
        "attainable": count,
        "box": box,
        "feasible_corners": [
            list(v)
            for v in itertools.product(
                *[sorted(set(pair)) for pair in zip(lo, hi, strict=True)]
            )
            if contains(v)
        ],
        "at_lower": {
            c: conditional(vectors, offset, i, -1) for i, c in enumerate(CLOCKS)
        },
        "at_upper": {
            c: conditional(vectors, offset, i, 1) for i, c in enumerate(CLOCKS)
        },
    }
    if query is not None:
        data["query"] = {"margin": list(query), "attainable": contains(query)}
    return data


def plan(groups, offset=ZERO):
    """Enumerate whole-agency releases. Hold the same binary answer across all clocks."""
    stats = {}
    for agency, rows in groups.items():
        # A released row can move all its affected clocks toward the same rule.
        # This is a checked property of these queues, not true of arbitrary designs.
        if any(min(v) < 0 < max(v) for v in rows):
            raise ValueError("Opposing signs require a different certificate test")
        lo, hi = limits(rows)
        stats[agency] = {
            "pending": len(rows),
            "distinct": sum(map(any, rows)),
            "score_only": hi,
            "influence_only": [-x for x in lo],
            "removes": [y - x for x, y in zip(lo, hi, strict=True)],
        }
    lower, upper = limits(list(itertools.chain.from_iterable(groups.values())), offset)
    # Each favorable disclosure adds one to the lower endpoint or subtracts one
    # from the upper. Strict leads require crossing zero, not reaching it.
    needs = {
        "score": [max(0, 1 - x) for x in lower],
        "influence": [max(0, 1 + x) for x in upper],
    }
    minimum = {}
    frontier = []
    options = []
    active = sorted(k for k, v in stats.items() if v["distinct"])
    for n in range(len(active) + 1):
        candidates = []
        for names in itertools.combinations(active, n):
            cleared = total(stats[k]["removes"] for k in names)
            remaining = [
                y - x - r for x, y, r in zip(lower, upper, cleared, strict=True)
            ]
            for rule, needed in needs.items():
                if all(x >= y for x, y in zip(cleared, needed, strict=True)):
                    sets = minimum.setdefault(rule, [])
                    if not sets or len(sets[0]) == n:
                        sets.append(list(names))
            rows = sum(stats[k]["pending"] for k in names)
            candidates.append((max(remaining), sum(remaining), rows, names, remaining))
        options.extend(candidates)
        worst, _, rows, names, widths = min(candidates)
        rest = [v for k in groups if k not in names for v in groups[k]]
        a, b = limits(rest)
        frontier.append(
            {
                "agencies": list(names),
                "pending": rows,
                "worst": worst,
                "widths": widths,
                "score_margin_required": [1 - x for x in a],
                "influence_margin_required": [1 + x for x in b],
            }
        )
    # Vary the number of original pending entries available for a full reconciliation.
    # A portfolio can first become feasible only at its own pending-row count.
    by_rows = []
    best = None
    for cap in sorted({c[2] for c in options}):
        choice = min(c for c in options if c[2] <= cap)
        if choice != best:
            worst, _, rows, names, widths = choice
            by_rows.append(
                {
                    "pending": rows,
                    "agencies": list(names),
                    "worst": worst,
                    "widths": widths,
                }
            )
            best = choice
    return {
        "agencies": stats,
        "minimax_by_pending_rows": by_rows,
        "minimax": frontier,
        "favorable_answers_needed": needs,
        "smallest_possible_certificates": {key: minimum.get(key, []) for key in needs},
    }


def compute(groups, receipt=None, query=None):
    solved = receipt["scored_groups"] if receipt else {}
    open_groups = {k: v for k, v in groups.items() if k not in solved}
    offset = total(
        tuple(r["found"][c + " Score"] - r["found"][c + " Influence"] for c in CLOCKS)
        for r in solved.values()
    )
    vectors = list(itertools.chain.from_iterable(open_groups.values()))
    data = {
        "clocks": list(CLOCKS),
        "queue_sha256": frozen.QUEUE,
        "identity_sha256": frozen.IDS,
        "ledger_sha256": LEDGER,
        "remaining_rows": len(vectors),
        "rows_by_clocks_affected": [
            sum(sum(map(abs, v)) == n for v in vectors) for n in range(4)
        ],
        "scored_margin": list(offset),
        "joint": joint(vectors, offset, query),
        "release_plan": plan(open_groups, offset),
    }
    if receipt is not None:
        data["conditional_on_candidate"] = receipt
    return data


def encode(rows):
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(("agency", "csv_record", "key", *CLOCKS))
    w.writerows(rows)
    return s.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--write", action="store_true", help="regenerate only the unlabeled files"
    )
    p.add_argument("--margin", nargs=3, type=int, metavar=("FLAT", "COMPARE", "SEARCH"))
    p.add_argument("--followup", type=Path)
    p.add_argument("--baseline", type=Path)
    p.add_argument("--expected-sha256")
    args = p.parse_args()
    provided = (args.followup, args.baseline, args.expected_sha256)
    if any(provided) and not all(provided):
        p.error("Supply --followup, --baseline and --expected-sha256 together")
    if args.write and (any(provided) or args.margin):
        p.error("Candidate or query results are read-only")
    groups, rows, _ = inputs()
    report = compute(groups)
    for file, content in (
        ("report.json", json.dumps(report, indent=2) + "\n"),
        ("priority.csv", encode(rows)),
    ):
        path = HERE / file
        if args.write:
            path.write_bytes(content.encode())
        if path.read_bytes() != content.encode():
            raise SystemExit(f"Changed result: {file}")
    if args.followup or args.margin:
        receipt = None
        if args.followup:
            try:
                _, _, receipt = inputs(
                    args.followup.read_bytes(),
                    args.baseline.read_bytes(),
                    args.expected_sha256,
                )
            except (ValueError, OSError) as error:
                p.error(str(error))
        print(json.dumps(compute(groups, receipt, args.margin), indent=2))
    else:
        print(
            f"Verified {len(rows)} differential records, {report['joint']['attainable']} feasible margins."
        )


if __name__ == "__main__":
    main()
