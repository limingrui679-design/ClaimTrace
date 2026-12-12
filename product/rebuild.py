"""Regenerate the browser inputs in memory. Pass --write to refresh the tracked data."""

import csv
import hashlib
import io
import json
import math
import sys
from argparse import ArgumentParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / ""
parser = ArgumentParser(description=__doc__)
parser.add_argument(
    "--write",
    action="store_true",
    help="write checked assets instead of comparing them",
)

args = parser.parse_args()
if not __debug__:
    raise SystemExit("Use normal Python mode to run the numerical checks.")
snapshots = {}


def check(path, body):
    if args.write:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(body)
    assert path.read_bytes() == body, f"{path.name} differs from its research inputs"
    snapshots[path.name] = hashlib.sha256(body).hexdigest()


def take(path, name=None):
    path = ROOT / path
    data = path.read_bytes()
    check(APP / "public" / "studies" / (name or path.name), data)
    if path.suffix == ".csv":
        return list(csv.DictReader(data.decode().splitlines()))
    return json.loads(data)


def write(name, data):
    target = APP / "app" / (name + ".json")
    if args.write:
        target.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    assert json.loads(target.read_text()) == data, (
        name + " differs from the computed result"
    )


rows = take("showcase/decision-audit.csv", "capacity.csv")
base = take("comparisons/verification-priority.csv")
alloc = []
for r in rows:
    share, n, cap = [
        int(t.replace("%", ""))
        for t in r["scenario"].split()
        if t.replace("%", "").isdigit()
    ]
    assert n == int(r["completed_slots"]) + int(r["unfilled"])
    assert float(r["capped_width"]) >= float(r["unrestricted_width"])
    alloc.append(
        [
            share,
            n,
            cap,
            int(r["completed_slots"]),
            int(r["agencies"]),
            float(r["original_width"]),
            float(r["unrestricted_width"]),
            float(r["capped_width"]),
            r["first_record"],
            r["first_agency"],
        ]
    )
assert len(alloc) == 36 and len(base) == 72
S = [
    {
        "share": s,
        "budget": n,
        "cap": c,
        "used": u,
        "agencies": g,
        "before": x,
        "free": y,
        "after": z,
        "first": f,
        "agency": a,
    }
    for s, n, c, u, g, x, y, z, f, a in alloc
]
write(
    "priorities",
    [
        {
            "total": int(r["review_slots"]),
            "share": round(100 * float(r["exploration_share"])),
            "n": int(r["declarations_checked"]),
            "target": float(r["targeted_width"]),
            "uniform": float(r["uniform_mean_width"]),
        }
        for r in base
    ],
)

import collections
import gzip

sys.path.insert(0, str(ROOT / "tools/federal_inventory"))
from prepare import OUT
from study import design, evaluate
from verification_priority import measure

reference = rows
# Reconcile all 72 comparisons, including equal-weight random-order expectations.
assert [{k: str(v) for k, v in x.items()} for x in measure()] == base
with gzip.open(OUT / "frame.csv.gz", "rt") as f:
    rows = list(csv.DictReader(f))
_, _, a = evaluate(rows, *design(rows, 100, "rank", 0), 41027)
allrows = []
for share in [25, 50, 75]:
    _, _, b = evaluate(rows, *design(rows, 100, "hybrid", share / 100), 41027)
    candidates = sorted(
        [
            (abs(bb - aa), r["agency"], r["key"], r["source_ref"])
            for r, aa, bb in zip(rows, a, b, strict=True)
            if r["declared_high"] == "unknown"
        ],
        key=lambda p: (-p[0], p[1], p[2]),
    )
    assert len(rows) == 3586 and len(candidates) == 426
    for r, ref in zip(S, reference, strict=True):
        if share != r["share"]:
            continue
        chosen = []
        counts = collections.Counter()
        gains = collections.defaultdict(list)
        for v, org, key, source in candidates:
            if counts[org] >= r["cap"]:
                continue
            counts[org] += 1
            chosen.append((v, key))
            gains[org].append(v)
            allrows.append(
                [
                    r["share"],
                    r["budget"],
                    r["cap"],
                    len(chosen),
                    org,
                    key,
                    source,
                    format(v, ".12g"),
                ]
            )
            if len(chosen) == r["budget"]:
                break
        assert (
            len(chosen) == r["used"]
            and len(counts) == r["agencies"]
            and chosen[0][1] == ref["first_record_key"]
        )
        width = math.fsum(p[0] for p in candidates) - math.fsum(p[0] for p in chosen)
        assert float(f"{width:.5f}") == r["after"]
        r["groups"] = [
            {"name": name, "count": counts[name], "gain": math.fsum(gains[name])}
            for name in counts
        ]

        # An independent optimality check: first keep each agency's best cap, then merge.
        buckets = collections.defaultdict(list)
        for weight, agency, *_ in candidates:
            buckets[agency].append(weight)
        allowed = sorted(
            [w for values in buckets.values() for w in values[: r["cap"]]], reverse=True
        )
        assert [w for w, _ in chosen] == allowed[: r["budget"]]
        assert len({key for _, key in chosen}) == len(chosen)
        assert (
            float(f"{math.fsum(p[0] for p in candidates[r['budget'] :]):.5f}")
            == r["free"]
        )
        assert float(f"{math.fsum(p[0] for p in candidates):.5f}") == r["before"]
out = io.StringIO(newline="")
writer = csv.writer(out, lineterminator="\n")
writer.writerow(
    [
        "exploration_pct",
        "budget",
        "agency_cap",
        "rank",
        "agency",
        "key",
        "inventory_ref",
        "width_reduction",
    ]
)
writer.writerows(allrows)
check(APP / "public/studies/orders.csv", out.getvalue().encode())
write("capacity", S)
print(
    "Checked 3,586 records, 426 unresolved labels, 36 capped scenarios,",
    len(allrows),
    "ordered rows and 72 priority comparisons.",
)
