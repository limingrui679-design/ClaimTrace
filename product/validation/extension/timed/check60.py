"""Independent 60-minute audit. Python 3.9+, standard library and local extract only.

Execute with python3 -B check60.py. No source records are persisted.
"""

import json
import random
from bisect import bisect_right
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import accumulate
from math import lcm
from pathlib import Path

from extract import COMMIT, load


def assign(panels, generator):
    # Match the specified randomization protocol without consulting ratings or timing.
    ties = list(range(60))
    generator.shuffle(ties)
    assignments = {}
    for group, tasks in panels:
        jury = generator.sample(group, 4)
        remainder = [x for x in group if x not in jury]
        order = generator.sample(remainder, 6)
        assert set(jury).isdisjoint(order)
        for item in tasks:
            assignments[item] = jury, order
    return ties, assignments


def priorities(ballots, ties):
    """All inputs are four categorical binary votes and the draw's random order."""
    assert len(ballots) == 60 and all(len(b) == 4 for b in ballots)
    scores = tuple(map(sum, ballots))
    # Enumerate the sixty possible rank positions. At rank r, top-12 always selects
    # ranks 1..12. The alternative selects ranks 1..6 plus 6/54 of ranks 7..60.
    # In ninths the signed contrast is [0]*6 + [8]*6 + [-1]*48.
    rank_contrast = [0] * 6 + [8] * 6 + [-1] * 48
    assert sum(rank_contrast) == 0
    ordered_scores = sorted(scores, reverse=True)
    counts = Counter(scores)
    unit = lcm(*counts.values())
    # Uniform tie permutations give each member the mean of its rank coefficients.
    signed = {
        k: sum(d for d, u in zip(rank_contrast, ordered_scores) if u == k)
        * (unit // count)
        for k, count in counts.items()
    }
    assert sum(signed[s] for s in scores) == 0
    importance = [abs(signed[s]) for s in scores]
    assert sum(importance) > 0
    queues = {
        "score": sorted(ties, key=scores.__getitem__, reverse=True),
        "influence": sorted(ties, key=importance.__getitem__, reverse=True),
        "split_vote": sorted(ties, key=lambda i: (scores[i] - 2) ** 2),
        "shuffle": list(ties),
    }
    return queues, importance


def evaluate(sequence, refs, observations, weight):
    # No change in priority after revealing elapsed times. Integer cumulative sums
    # include a job finishing exactly at the budget and block every later job.
    stops = list(accumulate(observations[i].ms for i in sequence))
    finished = set(sequence[: bisect_right(stops, 3_600_000)])
    alerts = {i for i in finished if observations[i].value < 3}
    found = len(alerts & refs)
    flagged_wrongly = len(alerts - refs)
    # Different estimands. The second is independent of verdicts after ranking.
    return {
        "completed": len(finished),
        "hits": found,
        "false_flags": flagged_wrongly,
        "reached": len(refs & finished),
        "mass_pct": Fraction(sum(weight[i] for i in finished) * 100, sum(weight)),
    }


def aggregates(samples):
    def mean(values):
        return float(round(Fraction(sum(values), len(values)), 5))

    paired = {}
    for key in ("hits", "mass_pct", "false_flags"):
        ds = sorted(
            Fraction(x - y)
            for x, y in zip(samples["influence"][key], samples["score"][key])
        )
        assert len(ds) == 2000
        paired[key] = {
            "n": len(ds),
            "mean": mean(ds),
            "positive": sum(v > 0 for v in ds),
            "zero": ds.count(0),
            "negative": sum(v < 0 for v in ds),
            "p10": float(round(ds[200], 9)),
            "p90": float(round(ds[1800], 9)),
        }
    return {
        "means": {
            k: {m: mean(values) for m, values in v.items()} for k, v in samples.items()
        },
        "influence_minus_score": paired,
    }


def audit():
    claims = load()
    observations = [{j.worker: j for j in c.judgments} for c in claims]
    # Invert the bipartite graph. Participants with identical task sets form a panel.
    task_lists = defaultdict(list)
    for idx, votes in enumerate(observations):
        for person in votes:
            task_lists[person].append(idx)
    cohorts = defaultdict(list)
    for person, tasks in task_lists.items():
        cohorts[tuple(tasks)].append(person)
    panels = [(sorted(cohorts[g]), g) for g in sorted(cohorts)]
    assert len(panels) == 10 and all(len(p) == 10 and len(g) == 6 for p, g in panels)
    assert sorted(i for _, tasks in panels for i in tasks) == list(range(60))
    refs = {i for i, claim in enumerate(claims) if claim.label < 3}
    assert len(refs) == 30
    rng = random.Random(210436)
    runs = {
        label: defaultdict(lambda: defaultdict(list)) for label in ("all", "single")
    }
    for _ in range(2000):
        ties, roles = assign(panels, rng)
        known = [
            tuple(int(entries[w].value < 3) for w in roles[i][0])
            for i, entries in enumerate(observations)
        ]
        queues, weight = priorities(known, ties)
        for label in runs:
            held = []
            for i, entries in enumerate(observations):
                screening, preference = roles[i]
                allowed = [
                    entries[w]
                    for w in preference
                    if entries[w].ms is not None
                    and (label == "all" or (entries[w].single and entries[w].reliable))
                ]
                assert allowed and allowed[0].worker not in screening
                held.append(allowed[0])
            for name, sequence in queues.items():
                outcome = evaluate(sequence, refs, held, weight)
                for metric, value in outcome.items():
                    runs[label][name][metric].append(value)
    return {
        "commit": COMMIT,
        "draws": 2000,
        "seed": 210436,
        "minutes": 60,
        "results": {label: aggregates(v) for label, v in runs.items()},
    }


if __name__ == "__main__":
    report = audit()
    expected = json.loads(Path(__file__).with_name("results.json").read_bytes())
    for k in ("seed", "draws", "commit"):
        if expected[k] != report[k]:
            raise SystemExit("Replay metadata mismatch")
    if report["results"] != {k: a["60"] for k, a in expected["results"].items()}:
        raise SystemExit("Independent 60-minute replay mismatch")
    print("Both 60-minute replays verified using exact rational weights.")
