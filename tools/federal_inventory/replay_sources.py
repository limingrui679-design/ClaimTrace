"""Rebuild anonymous transition cells from pinned, dated agency inventories."""

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from product.validation.extension.source_audit.archive.archive import REV, sheet

PINS = ROOT / "comparisons/revision-sources.json"
PANEL = ROOT / "comparisons/revision-cells.json"
LINKED = {"DHS", "DOE", "ED", "EPA", "NASA", "VA"}
OMIT = {
    "DOL": "Earlier file has no comparable declaration.",
    "DOT": "Earlier file uses rights/safety categories and has no ID.",
    "NSF": "No comparable high-impact field.",
    "OPM": "Low/medium risk classification is a different scale.",
}
LABELS = {
    "a) High-impact": "H",
    "b) Presumed high-impact, but determined not high-impact": "P",
    "b) Presumed high-impact but determined not high-impact": "P",
    "c) Not high-impact": "N",
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def clean(s):
    return " ".join(s.split()).casefold()


@dataclass(frozen=True)
class Entry:
    title: str
    office: str
    status: str
    stage: str
    problem: str
    benefits: str


def parse(agency, name, data):
    if name.endswith(".csv"):
        check(agency == "EPA", "unrecognised CSV")
        rows = {
            i: dict(zip("ABCDEFGHIJKL", row))
            for i, row in enumerate(
                csv.reader(io.StringIO(data.decode("cp1252"), newline="")), 1
            )
        }
    else:
        rows = sheet(data)
    a, b, c, d = (
        ("D", "E", "F", "G")
        if agency == "VA"
        else (
            ("E", "F", "J", "K") if agency in ("DHS", "DOE") else ("F", "G", "K", "L")
        )
    )
    head = rows[2]
    check(
        head["A"].startswith("Use Case ID")
        and head["B"].strip() == "Use Case Name"
        and head["C"].strip() in ("VA Admin or Staff Office", "Bureau/Component")
        and head[b].strip() in ("High-Impact Status", "Is the AI use case high-impact?")
        and "stage" in clean(head[a])
        and "problem" in clean(head[c])
        and "benefit" in clean(head[d]),
        name + " schema",
    )
    out = {}
    for i, row in sorted(rows.items()):
        if i <= 2:
            continue
        if agency == "DHS" and row == {"Q": "\x60"}:
            continue
        ident, title, office = (clean(row.get(k, "")) for k in "ABC")
        status = LABELS.get(row.get(b, "").strip())
        check(
            ident and title and office and status and ident not in out,
            f"{name} incomplete declaration or duplicate ID on row {i}",
        )
        out[ident] = Entry(
            title, office, status, *(clean(row.get(k, "")) for k in (a, c, d))
        )
    check(out, name + " no records")
    return out


def match(old, new):
    """Lock the pair set before comparing outcomes. Never use labels as a key."""
    common = old.keys() & new.keys()
    return {
        i
        for i in common
        if (old[i].title, old[i].office) == (new[i].title, new[i].office)
    }


def describe(old, new):
    linked = match(old, new)
    common = old.keys() & new.keys()
    # Align naive alerts with the same NEW records used by the linkage rule.
    # Evaluate row-based alerts only where there is an old row at the same index.
    old_order = list(old)
    cells = Counter()
    for pos, (key, y) in enumerate(new.items()):
        if key not in linked:
            continue
        x = old[key]
        previous = old_order[pos] if pos < len(old_order) else None
        ordinal = "out" if previous is None else "same" if previous == key else "other"
        before = old[previous].status if previous else "-"
        cells[
            x.status,
            y.status,
            ordinal,
            before,
            x.stage != y.stage,
            x.problem != y.problem,
            x.benefits != y.benefits,
        ] += 1
    return {
        "old": len(old),
        "new": len(new),
        "common_ids": len(common),
        "id_only_changes": sum(
            (old[k].status == "H") != (new[k].status == "H") for k in common
        ),
        "position_only_alerts": sum(
            (x.status == "H") != (y.status == "H")
            for x, y in zip(old.values(), new.values())
        ),
        "cells": [
            dict(
                old_status=u,
                new_status=v,
                position=p,
                previous_at_position=z,
                stage=s,
                problem=w,
                benefits=b,
                n=n,
            )
            for (u, v, p, z, s, w, b), n in sorted(cells.items())
        ],
    }


def capture(name):
    return datetime.strptime(name.split()[1], "%y%m%d").date().isoformat()


def collect(path):
    pins = json.loads(PINS.read_text())
    check(set(pins) == LINKED | OMIT.keys(), "agency universe changed")
    snapshots = defaultdict(dict)
    with ZipFile(path) as z:
        folder = "2025-federal-AI-use-case-inventory-log-" + REV + "/2025 inventories/"
        archived = defaultdict(list)
        for f in z.namelist():
            if f.startswith(folder) and f != folder and "/" not in f[len(folder) :]:
                name = f[len(folder) :]
                archived[name.split()[0]].append(name)
        check(
            {k for k, v in archived.items() if len(v) > 1} == set(pins),
            "repeat universe changed",
        )
        for agency, sources in sorted(pins.items()):
            check(
                sorted(archived[agency]) == sorted(r["name"] for r in sources),
                "capture count changed",
            )
            for row in sources:
                name = row["name"]
                raw = z.read(folder + name)
                check(
                    hashlib.sha256(raw).hexdigest() == row["sha256"],
                    name + " digest mismatch",
                )
                if agency in LINKED:
                    d = capture(name)
                    check(d not in snapshots[agency], name + " duplicate capture")
                    snapshots[agency][d] = parse(agency, name, raw)
    results = []
    for agency, versions in snapshots.items():
        dates = sorted(versions)
        for start, end in sorted(set(pairwise(dates)) | {(dates[0], dates[-1])}):
            results.append(
                dict(
                    agency=agency,
                    start=start,
                    end=end,
                    adjacent=dates.index(end) == dates.index(start) + 1,
                    endpoint=(start, end) == (dates[0], dates[-1]),
                    **describe(versions[start], versions[end]),
                )
            )
    return dict(
        revision=REV,
        source_pin=hashlib.sha256(PINS.read_bytes()).hexdigest(),
        excluded=OMIT,
        pairs=results,
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("zip", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    study = collect(args.zip)
    payload = json.dumps(study, indent=2, sort_keys=True) + "\n"
    if args.write:
        PANEL.write_text(payload)
    else:
        check(payload == PANEL.read_text(), "revision cells changed")
    print(
        len(study["pairs"]),
        "distinct dated pairs from",
        len(LINKED),
        "agencies verified",
    )


if __name__ == "__main__":
    main()
