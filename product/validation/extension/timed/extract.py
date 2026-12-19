"""In-memory CIKM 2020 research replay. The command prints aggregate checks only.

Roitero et al., https://doi.org/10.1145/3340531.3412048. See CIKM2020/RIGHTS.md
and LICENSE.md at the revision below. No participant data, claim text, PolitiFact
material, lookup keys or individual timings are redistributed by this module.
The authors provide the detailed tables for research and reproducibility.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import time
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from statistics import median

COMMIT = "4c82057ae8565322eec1d4649175dad440ca4c68"
BASE = f"https://raw.githubusercontent.com/KevinRoitero/crowdsourcingTruthfulness/{COMMIT}/CIKM2020/"
API = "https://api.github.com/repos/KevinRoitero/crowdsourcingTruthfulness/contents/CIKM2020/"
# The authors' checksums.csv identifies both files in release 1.1.
DIGESTS = {
    "DataFrame/workers_answers.csv": "19b5e41175038983c18a5c7f1aa25c2618b78eb51e6101c67108aa1671790fd6",
    "PolitiFact-Ground_Truth.csv": "f1847650c286d6ab1b892bd32a733d7760589086165d8f3dc9a68586aa48ea4e",
}


@dataclass(frozen=True, repr=False)
class Judgment:
    worker: int  # Ephemeral dense index to keep participants apart. Never export.
    value: int  # The distributed judgments already use 0..5. Do not subtract 1.
    ms: int | None  # Cumulative document time. Two missing values stay missing.
    reliable: bool  # Both endpoints present and within 11 ms of the cumulative value.
    single: bool  # Exactly one recorded access. Apply independently of reliable.
    attempt: int  # Attempt number, not a sequence of multiple ratings by this worker.
    position: int  # Slot, including two gold slots omitted from this release.


@dataclass(frozen=True, repr=False)
class Claim:
    label: int  # Hold back the expert label until scoring.
    words: int  # Author-provided word count. No statement text needed.
    judgments: tuple[Judgment, ...]  # Deterministic, nonchronological order.


def _require(ok):
    if not ok:
        raise ValueError("Unexpected CIKM source or aggregate invariant")


def _fetch(path):
    expected = DIGESTS[path]
    # Both official GitHub endpoints refer to exactly the same commit and digest.
    urls = (BASE + path, API + path + "?ref=" + COMMIT)
    for attempt in range(4):
        request = urllib.request.Request(
            urls[attempt % 2],
            headers={
                "Accept": "application/vnd.github.raw+json",
                "Accept-Encoding": "identity",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = bytearray()
                while len(raw) < 800_001:
                    block = response.read(min(16_384, 800_001 - len(raw)))
                    if not block:
                        break
                    raw.extend(block)
        except (OSError, HTTPException):
            if attempt == 3:
                raise RuntimeError("Could not fetch the pinned CIKM source") from None
            time.sleep(1 + attempt)
            continue
        if hashlib.sha256(raw).hexdigest() == expected:
            return csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if attempt < 3:
            time.sleep(1 + attempt)
    raise ValueError("Pinned source checksum mismatch")


def _int(raw):
    value = Decimal(raw)
    _require(value.is_finite() and value == int(value))
    return int(value)


def _ms(raw):
    if not raw:
        return None
    value = Decimal(raw) * 1000
    _require(value.is_finite() and value == int(value) and value > 0)
    return int(value)


def _rank(*parts):
    # Source document names can encode the label. Never sort by those names or use them as features.
    return hashlib.sha256("\x00".join(("claimtrace-v1", *parts)).encode()).digest()


def _build():
    truth = {}
    for row in _fetch("PolitiFact-Ground_Truth.csv"):
        key = row["doc_id"]
        label = _int(row["fact_check_ground_truth_value"])
        words = _int(row["statement_word_count"])
        _require(key not in truth and label in range(6) and words > 0)
        truth[key] = label, words
    _require(
        Counter(y for y, _ in truth.values()) == Counter({k: 10 for k in range(6)})
    )
    pending = defaultdict(list)
    workers = set()
    for row in _fetch("DataFrame/workers_answers.csv"):
        key = row["doc_name"]
        _require(truth[key][0] == _int(row["doc_ground_truth_value_x"]))
        _require(
            all(
                row[x] == "True"
                for x in (
                    "paid",
                    "global_form_validity",
                    "gold_question_check",
                    "time_spent_check",
                )
            )
        )
        # Do not load questionnaire or search files. Drop the original join key after hashing.
        worker = _rank("person", row["worker_id"])
        workers.add(worker)
        ms = _ms(row["doc_time_elapsed"])
        start, end = _ms(row["doc_time_start"]), _ms(row["doc_time_end"])
        reliable = (
            ms is not None
            and start is not None
            and end is not None
            and abs(end - start - ms) <= 11
        )
        accesses = _int(row["doc_accesses"])
        value = _int(row["doc_overall-truthfulness_value"])
        attempt, slot = _int(row["try_current"]), _int(row["doc_index"])
        _require(
            value in range(6)
            and slot in range(8)
            and 1 <= attempt <= 3
            and accesses > 0
        )
        _require(ms is None or ms >= 10_000)
        order = _rank("judgment", key, row["worker_id"])
        pending[key].append(
            (order, worker, value, ms, reliable, accesses == 1, attempt, slot)
        )
    indices = {w: i for i, w in enumerate(sorted(workers))}
    output = []
    for key in sorted(truth, key=lambda x: _rank("statement", x)):
        judgments = tuple(
            Judgment(indices[w], *rest) for _, w, *rest in sorted(pending[key])
        )
        _require(len(judgments) == len({j.worker for j in judgments}) == 10)
        output.append(Claim(*truth[key], judgments))
    return tuple(output)


def summary(claims):
    """Only cohort-level checks. Do not print, cache, or serialize the panel itself."""
    judgments = [j for claim in claims for j in claim.judgments]
    times = [j.ms for j in judgments if j.ms is not None]
    clean = [sum(j.single and j.reliable for j in c.judgments) for c in claims]
    return {
        "claims": len(claims),
        "judgments": len(judgments),
        "workers": len({j.worker for j in judgments}),
        "with_elapsed": len(times),
        "single_access": sum(j.single for j in judgments),
        "timestamp_consistent": sum(j.reliable for j in judgments),
        "single_and_consistent": sum(clean),
        "min_single_and_consistent_per_claim": min(clean),
        "elapsed_over_600s": sum(t > 600_000 for t in times),
        "median_elapsed_ms": median(times),
        "timed_per_claim": dict(
            sorted(
                Counter(
                    sum(j.ms is not None for j in c.judgments) for c in claims
                ).items()
            )
        ),
    }


def load():
    """Return 60 in-memory claims, ten distinct workers each. Never impute missing costs."""
    try:
        claims = _build()
        _require(
            Counter(j.worker for c in claims for j in c.judgments)
            == Counter({i: 6 for i in range(100)})
        )
        _require(
            summary(claims)
            == {
                "claims": 60,
                "judgments": 600,
                "workers": 100,
                "with_elapsed": 598,
                "single_access": 551,
                "timestamp_consistent": 530,
                "single_and_consistent": 502,
                "min_single_and_consistent_per_claim": 7,
                "elapsed_over_600s": 27,
                "median_elapsed_ms": 170480,
                "timed_per_claim": {9: 2, 10: 58},
            }
        )
        return claims
    except RuntimeError:
        raise
    except (
        ValueError,
        KeyError,
        InvalidOperation,
        csv.Error,
        TypeError,
        OverflowError,
    ):
        # Prevent parse errors from leaking input strings into logs.
        raise ValueError("CIKM file or data checks failed") from None


if __name__ == "__main__":
    print(json.dumps(summary(load()), indent=2))
