"""Compute paired discovery differences for a common random order of tied records."""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from math import comb

from shift import BUDGET, PLANS, ROOT, TIERS, Item, optimize, original

sys.path.insert(0, str(ROOT))
from product.validation.extension.source_audit.revisions import revisions

DEST = ROOT / "showcase/lottery.json"
ORDERS = {"common": True, "separate": False}


@dataclass(frozen=True)
class Cut:
    certain: frozenset
    tied: frozenset
    seats: int


def boundary(bucket, n):
    """Extract one tier's last partially admitted value from a ranked bucket."""
    if not 0 <= n <= len(bucket):
        raise ValueError("Quota outside bucket")
    if n == 0 or n == len(bucket) or bucket[n - 1].value > bucket[n].value:
        return Cut(frozenset(x.key for x in bucket[:n]), frozenset(), 0)
    edge = bucket[n - 1].value
    sure = frozenset(x.key for x in bucket if x.value > edge)
    return Cut(sure, frozenset(x.key for x in bucket if x.value == edge), n - len(sure))


@lru_cache(maxsize=512)
def draw(n, hits, k):
    """Distribution of positives in k uniform draws without replacement."""
    if not (0 <= k <= n and 0 <= hits <= n):
        raise ValueError("Impossible sample")
    return {
        j: F(comb(hits, j) * comb(n - hits, k - j), comb(n, k))
        for j in range(max(0, k - n + hits), min(hits, k) + 1)
    }


def convolve(left, right):
    out = defaultdict(F)
    for a, p in left.items():
        for b, q in right.items():
            out[a + b] += p * q
    return dict(out)


@lru_cache(maxsize=128)
def overlaps(x, y, c, a, b):
    """Joint law of the two counts drawn from the shared tie.

    State (i,j,k) counts the A-only, B-only and common keys seen so far.
    Once a quota is reached, ignore its remaining private keys. The other
    quota takes a simple random sample from its remaining candidates.
    """
    if not (0 <= a <= x + c and 0 <= b <= y + c and min(x, y, c) >= 0):
        raise ValueError("Inconsistent tie sizes")
    if not c:
        return {(0, 0): F(1)}
    states = {(0, 0, 0): F(1)}
    result = defaultdict(F)
    while states:
        pending = defaultdict(F)
        for (i, j, k), p in states.items():
            if i + k == a:
                for t, w in draw(y - j + c - k, c - k, b - j - k).items():
                    result[k, k + t] += p * w
            elif j + k == b:
                for t, w in draw(x - i + c - k, c - k, a - i - k).items():
                    result[k + t, k] += p * w
            else:
                total = x + y + c - i - j - k
                for remaining, state in (
                    (x - i, (i + 1, j, k)),
                    (y - j, (i, j + 1, k)),
                    (c - k, (i, j, k + 1)),
                ):
                    if remaining:
                        pending[state] += p * F(remaining, total)
        states = pending
    if sum(result.values()) != 1:
        raise ArithmeticError("Incomplete overlap law")
    return dict(result)


def flip(d):
    return {-v: p for v, p in d.items()}


@lru_cache(maxsize=256)
def difference(x, y, c, a, b):
    """Condition on overlap sizes. In the common set, the two samples are nested."""
    out = defaultdict(F)
    for (u, v), weight in overlaps(x[0], y[0], c[0], a, b).items():
        private = convolve(draw(*x, a - u), flip(draw(*y, b - v)))
        band = draw(*c, abs(u - v))
        for gap, p in convolve(private, flip(band) if v > u else band).items():
            out[gap] += weight * p
    return dict(out)


def law(a, b, truth, *, shared):
    keys = a.certain | b.certain | a.tied | b.tied
    if any(truth.get(k) not in (0, 1) for k in keys):
        raise ValueError("An eligible record lacks a binary declaration")

    def stats(keys):
        return len(keys), sum(truth[k] for k in keys)

    fixed = stats(a.certain)[1] - stats(b.certain)[1]
    both = a.tied & b.tied if shared else frozenset()
    d = difference(
        stats(a.tied - both), stats(b.tied - both), stats(both), a.seats, b.seats
    )
    return {k + fixed: p for k, p in d.items()}


def metrics(d):
    if sum(d.values()) != 1 or any(p <= 0 for p in d.values()):
        raise ValueError("Invalid probability mass")
    return {
        "mean": sum(v * p for v, p in d.items()),
        "win": sum(p for v, p in d.items() if v > 0),
        "tie": d.get(0, 0),
        "loss": sum(p for v, p in d.items() if v < 0),
    }


def numeric(x):
    return float(f"{float(x):.13g}")


def summary(d):
    return dict(
        **{k: numeric(v) for k, v in metrics(d).items()},
        low=min(d),
        mass=[numeric(d.get(k, 0)) for k in range(min(d), max(d) + 1)],
    )


def policies(indices, features, delta, plan):
    rules = []
    for rule in ("Score", "Influence"):
        items = [
            Item(
                features[i]["key"],
                TIERS.index(features[i]["link"]),
                int(features[i]["score"])
                if rule == "Score"
                else round(abs(delta[i]) * 10**12),
            )
            for i in indices
        ]
        queue, counts, _, optima, buckets = optimize(
            items, PLANS[plan], BUDGET, plan == "Reserve"
        )
        if len(optima) != 1:
            raise ValueError("A tie between class counts would need its own rule")
        rules.append(
            (queue, [boundary(b, n) for b, n in zip(buckets, counts, strict=True)])
        )
    return [r[0] for r in rules], list(zip(*(r[1] for r in rules), strict=True))


def distributions(cuts, truth):
    result = {}
    for order, shared in ORDERS.items():
        d = {0: F(1)}
        for a, b in cuts:
            d = convolve(d, law(a, b, truth, shared=shared))
        result[order] = d

    # Independently recover the mean from per-record inclusion probabilities.
    def marginal(cut):
        base = sum(truth[k] for k in cut.certain)
        if not cut.tied:
            return F(base)
        return base + F(cut.seats * sum(truth[k] for k in cut.tied), len(cut.tied))

    target = sum(marginal(a) - marginal(b) for a, b in cuts)
    if any(metrics(d)["mean"] != target for d in result.values()):
        raise ArithmeticError("Mean differs from per-record inclusion probabilities")
    return result


def describe(queues, truth, d):
    hits = [sum(truth[k] for k in q) for q in queues]
    if hits[0] - hits[1] not in d["common"]:
        raise ArithmeticError("Stable ordering missing from support")
    return dict(
        rows=len(truth),
        fixed=hits,
        checked=list(map(len, queues)),
        **{o: summary(d[o]) for o in ORDERS},
    )


def revisions_panel(features, blocks):
    raw = (ROOT / "public/research/federal-oversight/frame.csv.gz").read_bytes()
    if original.digest(raw) != original.FRAME:
        raise ValueError("Source changed")
    frame = {
        int(r["current_record"]): r
        for r in csv.DictReader(io.StringIO(gzip.decompress(raw).decode()))
    }
    records = revisions.panel(revisions.LEDGER.read_bytes(), frame)
    pos = {f["key"]: i for i, f in enumerate(features)}
    panel = {frame[k]["key"]: r for k, r in records.items()}
    indices = [pos[key] for key in panel]
    if (
        len(pos) != len(features)
        or len(panel) != len(records)
        or not set(indices) <= set().union(*blocks)
    ):
        raise ValueError("Panel linkage failed")
    return indices, panel


def later_bounds(queues, cuts, panel):
    observed = {k: int(r["new"] == "H") for k, r in panel.items() if r["new"]}
    missing = sorted(set(panel) - observed.keys())
    if len(missing) != 9:
        raise ValueError("Check revised support")
    results = defaultdict(list)
    stable = []
    for vals in product((0, 1), repeat=len(missing)):
        truth = observed | dict(zip(missing, vals, strict=True))
        hits = [sum(truth[k] for k in q) for q in queues]
        stable.append(hits[0] - hits[1])
        for method, d in distributions(cuts, truth).items():
            results[method].append(metrics(d))
    bounds = {"fixed_gap": [min(stable), max(stable)]}
    for method, rows in results.items():
        bounds[method] = {
            k: [numeric(f(row[k] for row in rows)) for f in (min, max)] for k in rows[0]
        }
    return bounds


def compute():
    features, delta, labels, blocks, unknown, _ = original.design(ROOT)
    indices, panel = revisions_panel(features, blocks)
    reference = json.loads((ROOT / "showcase/shift.json").read_bytes())
    if set(unknown) & set().union(*blocks) or len(unknown) != 426:
        raise ValueError("Unresolved inventory mixed into the evaluation")
    output = {
        "unresolved": len(unknown),
        "panel": {
            "rows": len(panel),
            "matched": sum(bool(r["new"]) for r in panel.values()),
            "changed": sum(
                bool(r["new"]) and (r["new"] == "H") != (r["old"] == "H")
                for r in panel.values()
            ),
            "assignments": 512,
        },
        "plans": {},
    }
    for plan in ("Shared", "Reserve"):
        rows = []
        pooled = {o: {0: F(1)} for o in ORDERS}
        all_truth = {}
        all_q = [set(), set()]
        for i, group in enumerate(blocks):
            queues, cuts = policies(group, features, delta, plan)
            truth = {features[k]["key"]: labels[k] for k in group}
            if len(truth) != len(group) or set(truth) & all_truth.keys():
                raise ValueError("Repeated records")
            all_truth.update(truth)
            d = distributions(cuts, truth)
            row = describe(queues, truth, d)
            for j, name in enumerate(("Score", "Influence")):
                q = queues[j]
                ref = reference["groups"][i]["rules"][name][plan]
                if (
                    original.digest(("\n".join(sorted(q)) + "\n").encode())
                    != ref["selection_sha256"]
                    or row["fixed"][j] != ref["found"]
                ):
                    raise ValueError("Archived stable queue drifted")
                all_q[j].update(q)
            for o in ORDERS:
                pooled[o] = convolve(pooled[o], d[o])
            rows.append(row)
        queues, cuts = policies(indices, features, delta, plan)
        earlier = {k: int(r["old"] == "H") for k, r in panel.items()}
        if any(all_truth[k] != v for k, v in earlier.items()):
            raise ValueError("Agency and federal declarations disagree at baseline")
        output["plans"][plan] = {
            "blocks": rows,
            "total": describe(all_q, all_truth, pooled),
            "earlier": describe(queues, earlier, distributions(cuts, earlier)),
            "later": later_bounds(queues, cuts, panel),
        }
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = json.dumps(compute(), indent=2, allow_nan=False) + "\n"
    if args.check:
        if DEST.read_text() != text:
            raise SystemExit("Paired lottery results changed")
    else:
        DEST.write_text(text)
    print(
        "Reproduced two plans, four agency blocks and 512 possible panel completions per plan."
    )
