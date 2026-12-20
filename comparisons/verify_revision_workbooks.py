"""Alternate openpyxl extraction and direct per-record allocation on real files.

Run with a local archive after running replay_sources.py. No project helpers.
"""

import csv
import hashlib
import io
import json
import math
import re
import sys
import warnings
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent


def require(ok, what):
    if not ok:
        raise ValueError(what)


def text(v):
    return " ".join(str(v).casefold().split()) if v is not None else ""


def rows(blob, name):
    if name.endswith(".xlsx"):
        with warnings.catch_warnings(), closing(io.BytesIO(blob)) as f:
            warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
            with closing(load_workbook(f, read_only=True, data_only=True)) as book:
                page = book.worksheets[0]
                page.reset_dimensions()
                raw = list(page.values)
    else:
        raw = list(csv.reader(io.StringIO(blob.decode("cp1252"))))
    header = list(map(text, raw[1]))

    def find(regex):
        (col,) = [i for i, k in enumerate(header) if re.search(regex, k)]
        return col

    cols = list(
        map(
            find,
            [
                "^use case id",
                "^use case name",
                "^bureau/component|^va admin",
                "^is the ai use case high-impact|^high-impact status",
                "^stage of development|^development stage",
                "^what problem|^problem to be solved",
                "^what are the expected benefits|^expected benefits",
            ],
        )
    )
    res = {}
    for r in raw[2:]:
        keys = [text(r[i]) if i < len(r) else "" for i in cols]
        if not any(keys):
            continue
        uid = tuple(keys[:3])
        require(all(uid) and uid not in res and keys[3][:2] in ("a)", "b)", "c)"), name)
        res[uid] = (dict(a="H", b="P", c="N")[keys[3][0]], *keys[4:])
    return res


def compare(left, right):
    old = list(left)
    agg = Counter()
    for j, (k, b) in enumerate(right.items()):
        if k not in left:
            continue
        a = left[k]
        which = "out" if j >= len(old) else ("same" if old[j] == k else "other")
        previous = "-" if which == "out" else left[old[j]][0]
        agg[(a[0], b[0], which, previous, *[s != t for s, t in zip(a[1:], b[1:])])] += 1
    return agg


def trial(left, right, rule, pct):
    scores = []
    for k in left.keys() & right.keys():
        old, new = left[k], right[k]
        high = int(old[0] == "H")
        edit = int(old[1:] != new[1:])
        rank = {"random": 0, "prior": high, "edits": edit, "combined": high + edit}[
            rule
        ]
        scores.append((rank, int(new[0] == "H") - high))
    n = (len(scores) * pct + 99) // 100
    cut = sorted(scores, reverse=True)[n - 1][0]
    m = sum(s > cut for s, d in scores)
    width = sum(s == cut for s, d in scores)
    weights = [
        1.0 if s > cut else (n - m) / width if s == cut else 0.0 for s, d in scores
    ]
    hits = [w * abs(d) for w, (_, d) in zip(weights, scores)]
    gain = [w for w, (_, d) in zip(weights, scores) if d > 0]
    return n, math.fsum(hits), math.fsum(gain)


def main(path):
    panel = json.loads((HERE / "revision-cells.json").read_text())
    pins = json.loads((HERE / "revision-sources.json").read_text())
    raw = {}
    with ZipFile(path) as z:
        for agency, group in pins.items():
            for source in group:
                name = source["name"]
                (member,) = [
                    f for f in z.namelist() if f.endswith("/2025 inventories/" + name)
                ]
                blob = z.read(member)
                require(hashlib.sha256(blob).hexdigest() == source["sha256"], name)
                if agency in panel["excluded"]:
                    continue
                date = datetime.strptime(name.split()[1], "%y%m%d").date().isoformat()
                raw[agency, date] = rows(blob, name)
    comparisons = defaultdict(list)
    for p in panel["pairs"]:
        agency = p["agency"]
        a, b = raw[agency, p["start"]], raw[agency, p["end"]]
        require(len(a) == p["old"] and len(b) == p["new"], "wrong file sizes")
        expected = Counter()
        for r in p["cells"]:
            expected[
                tuple(
                    r[k]
                    for k in (
                        "old_status",
                        "new_status",
                        "position",
                        "previous_at_position",
                        "stage",
                        "problem",
                        "benefits",
                    )
                )
            ] += r["n"]
        require(expected == compare(a, b), (agency, p["start"], p["end"]))
        for h in ("endpoint", "adjacent"):
            if p[h]:
                for group in (agency, "All"):
                    comparisons[h, group].append((a, b))
    with (HERE.parent / "showcase/revision-review.csv").open() as f:
        table = list(csv.DictReader(f))
    require(len(table) == 336, "scenario count")
    for row in table:
        n, hits, gain = map(
            sum,
            zip(
                *(
                    trial(a, b, row["rule"], int(row["percent"]))
                    for a, b in comparisons[row["horizon"], row["agency"]]
                )
            ),
        )
        require(
            n == int(row["reviews"])
            and abs(hits - float(row["expected"])) < 1e-7
            and abs(gain - float(row["new_high"])) < 1e-7,
            row,
        )
    print(
        f"{sum(map(len,pins.values()))} file hashes, {len(raw)} snapshots, {len(panel['pairs'])} pair tables, {len(table)} allocations verified with openpyxl and record weights"
    )


if __name__ == "__main__":
    main(sys.argv[1])
