"""Out-of-panel queue replay. No row-level data are written to disk."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from extract import COMMIT, DIGESTS, load, summary

SEED = 210436
DRAWS = 2000


def panels(claims):
    groups = defaultdict(list)
    for i, c in enumerate(claims):
        groups[tuple(sorted(j.worker for j in c.judgments))].append(i)
    people = [w for g in groups for w in g]
    if len(people) != len(set(people)) or any(
        len(g) != 10 or len(ix) != 6 for g, ix in groups.items()
    ):
        raise ValueError("Expected disjoint panels of ten people and six statements.")
    return list(groups.items())


def draw(claims, groups, rng, strict=False):
    screens, held = {}, {}
    order = list(range(len(claims)))
    rng.shuffle(order)
    for people, ix in groups:
        first = set(rng.sample(people, 4))
        # Shared reviewer preference preserves within-worker timing across items.
        other = rng.sample(sorted(set(people) - first), 6)
        for i in ix:
            js = claims[i].judgments
            screens[i] = tuple(j for j in js if j.worker in first)
            pool = {
                j.worker: j
                for j in js
                if j.ms is not None and (not strict or j.single and j.reliable)
            }
            held[i] = next(pool[w] for w in other if w in pool)
    return screens, held, order


def inclusion(votes, k):
    """Marginal top-k probabilities, integrating out ties at the cutoff."""
    if not 0 < k < len(votes):
        raise ValueError("Invalid cutoff.")
    counts = Counter(votes.values())
    left, mass = k, {}
    for v in sorted(counts, reverse=True):
        mass[v] = min(left, counts[v]) / counts[v]
        left -= min(left, counts[v])
    return {i: mass[v] for i, v in votes.items()}


def plan(votes, tie):
    """Rank from four prescreen votes alone. Outcomes and times are unavailable."""
    top = inclusion(votes, 12)
    half = inclusion(votes, 6)
    lottery = 6 / (len(votes) - 6)
    # Absolute coefficient in the difference of expected positive counts.
    weight = {i: abs(top[i] - (half[i] + (1 - half[i]) * lottery)) for i in votes}
    return {
        "score": sorted(tie, key=lambda i: -votes[i]),
        "influence": sorted(tie, key=lambda i: -round(weight[i], 12)),
        "split_vote": sorted(tie, key=lambda i: abs(votes[i] - 2)),
        "shuffle": tie,
    }, weight


def prefix(queue, held, limit):
    """A long task blocks the queue. Never search ahead for a cheaper item."""
    selected = []
    for i in queue:
        if held[i].ms > limit:
            break
        selected.append(i)
        limit -= held[i].ms
    return selected


def metrics(chosen, held, reference, weight):
    flags = [i for i in chosen if held[i].value <= 2]
    hits = sum(reference[i] for i in flags)
    total = sum(weight.values())
    return {
        "completed": len(chosen),
        "hits": hits,
        "false_flags": len(flags) - hits,
        "reached": sum(reference[i] for i in chosen),
        "mass_pct": 100 * sum(weight[i] for i in chosen) / total if total else None,
    }


def paired(deltas):
    x = sorted(round(d, 9) for d in deltas)
    return {
        "n": len(x),
        "mean": round(fmean(x), 5),
        "positive": sum(d > 0 for d in x),
        "zero": x.count(0),
        "negative": sum(d < 0 for d in x),
        "p10": x[len(x) // 10],
        "p90": x[len(x) * 9 // 10],
    }


def run(claims, draws=DRAWS):
    groups = panels(claims)
    ref = {i: c.label <= 2 for i, c in enumerate(claims)}
    results = {}
    for strict in (False, True):
        rng = random.Random(SEED)
        buckets = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        for _ in range(draws):
            screen, held, order = draw(claims, groups, rng, strict)
            votes = {i: sum(j.value <= 2 for j in js) for i, js in screen.items()}
            queues, weight = plan(votes, order)
            for name, q in queues.items():
                for b in (30, 60, 120, "15_items"):
                    pick = q[:15] if b == "15_items" else prefix(q, held, b * 60_000)
                    for m, v in metrics(pick, held, ref, weight).items():
                        if v is not None:
                            buckets[str(b)][name][m].append(v)
        out = results["single" if strict else "all"] = {}
        for b, table in buckets.items():
            diff = {}
            for metric in ("hits", "mass_pct", "false_flags"):
                a = table["influence"][metric]
                z = table["score"][metric]
                if a:
                    diff[metric] = paired([u - v for u, v in zip(a, z, strict=True)])
            out[b] = {
                "means": {
                    p: {m: round(fmean(y), 5) for m, y in v.items() if y}
                    for p, v in table.items()
                },
                "influence_minus_score": diff,
            }
    return {
        "research": "https://doi.org/10.1145/3340531.3412048",
        "commit": COMMIT,
        "sha256": DIGESTS,
        "source": summary(claims),
        "panels": len(groups),
        "seed": SEED,
        "draws": draws,
        "low_reference": sum(ref.values()),
        "design": "Four screeners per panel, disjoint held-out ratings. Minutes count review only. Replays reuse the same statements.",
        "results": results,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true")
    path = Path(__file__).with_name("results.json")
    result = json.dumps(run(load()), indent=2, allow_nan=False) + "\n"
    if ap.parse_args().check:
        if result != path.read_text():
            raise SystemExit("Replay mismatch")
        print("Pinned replay matches.")
    else:
        path.write_text(result)
