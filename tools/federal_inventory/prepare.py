"""Form a conservative crosswalk between two OMB inventories. The queue score never reads the outcome field."""

import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/research/federal-oversight"
GROUPS = {
    "veterans": "veteran",
    "patients": "patient",
    "students": "student",
    "beneficiaries": "beneficiar",
    "employees": "employee",
    "travellers": "travel",
    "applicants": "applicant",
    "farmers": "farmer",
}
STOP = set(
    "a an the of to in and for is on by through with that this as are will use case ai from".split()
)


def words(s):
    return re.findall(
        r"[a-z0-9]+",
        unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode(),
    )


def clean(s):
    return " ".join(words(s))


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:24]


def stage(s):
    v = clean(s)
    if v in {"operation and maintenance", "in production", "in mission", "deployed"}:
        return "deployed"
    if v in {"implementation and assessment", "pilot"}:
        return "pilot"
    if v in {
        "acquisition and or development",
        "initiated",
        "planned",
        "pre deployment",
        "ideation",
    }:
        return "predeployment"
    if v == "retired":
        return "retired"
    return "unknown"


def yesno(s):
    return s.strip().lower() if s.strip().lower() in {"yes", "no"} else "unknown"


def project(year, row, header, i):
    if year == 2024:
        a, title, st, desc, pii, flag = (row[header[k]] for k in [2, 0, 9, 7, 22, 10])
        reference = f"2024-row-{i}"
        withheld = False
    else:
        a, title, st, pii, flag = (
            row[k]
            for k in (
                "agency",
                "use_case_name",
                "development_stage",
                "has_pii",
                "is_high_impact",
            )
        )
        desc = row["problem_solved"] + " " + row["benefits"]
        reference = row["id"].strip() or f"2025-row-{i}"
        withheld = row["is_withheld"].strip().lower().startswith("yes")
    agency = a.strip().upper()
    titlekey = clean(title)
    if (
        withheld
        or not agency
        or titlekey in {"", "n a", "na", "withheld", "redacted", "unknown"}
    ):
        return None
    bits = set(words(desc)) - STOP
    groups = sorted(
        {k for k, prefix in GROUPS.items() if any(w.startswith(prefix) for w in bits)}
    )
    return dict(
        year=year,
        row=i,
        agency=agency,
        title=title.strip(),
        key=(agency, titlekey),
        ref=reference,
        stage=stage(st),
        pii=yesno(pii),
        tokens=bits,
        groups=groups,
        flag=flag.strip(),
    )


def writecsv(path, rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)


def compare(current, prior, status):
    both = prior is not None and bool(current["tokens"]) and bool(prior["tokens"])
    sim = (
        len(current["tokens"] & prior["tokens"])
        / len(current["tokens"] | prior["tokens"])
        if both
        else None
    )
    flags = {
        "entered_deployment": bool(
            prior
            and prior["stage"] in {"predeployment", "pilot"}
            and current["stage"] == "deployed"
        ),
        "named_group_change": bool(both and prior["groups"] != current["groups"]),
        "entered_pii": bool(prior and prior["pii"] == "no" and current["pii"] == "yes"),
        "purpose_change": bool(both and sim < 0.45),
        "unlinked_title": status != "linked",
        "deployed": current["stage"] == "deployed",
    }
    score = sum(w * int(flags[k]) for k, w in zip(flags, (3, 3, 2, 2, 1, 1)))
    return (
        score,
        "|".join(k for k, v in flags.items() if v),
        "" if sim is None else round(sim, 6),
    )


def build(raw, out):
    staging = {}
    accounting = {}
    counts = {}
    for source in json.loads((OUT / "sources.json").read_text()):
        payload = (raw / source["file"]).read_bytes()
        if hashlib.sha256(payload).hexdigest() != source["sha256"]:
            raise ValueError(source["file"])
        reader = csv.DictReader(
            io.StringIO(payload.decode(source["encoding"]), newline="")
        )
        yr = source["year"]
        rows = [
            project(yr, row, reader.fieldnames, i) for i, row in enumerate(reader, 1)
        ]
        staging[yr] = [r for r in rows if r]
        counts[yr] = collections.Counter(r["key"] for r in staging[yr])
        accounting[str(yr)] = {
            "source_rows": len(rows),
            "eligible": len(staging[yr]),
            "excluded": rows.count(None),
        }
    old = {r["key"]: r for r in staging[2024] if counts[2024][r["key"]] == 1}
    tables = {2024: [], 2025: []}
    frames = []

    def identity(r):
        k = r["key"]
        unique = counts[2024][k] <= 1 and counts[2025][k] <= 1
        return (
            digest("|".join(k))
            if unique
            else f"{r['year']}-{r['row']}-{digest('|'.join(k))}"
        )

    for yr, rows in staging.items():
        for r in rows:
            key = r["key"]
            token = identity(r)
            tables[yr].append(
                {
                    "key": token,
                    "agency": r["agency"],
                    "stage": r["stage"],
                    "pii": r["pii"],
                    "named_groups": "|".join(r["groups"]),
                    "purpose_hash": digest(" ".join(sorted(r["tokens"]))),
                }
            )
            if yr == 2024:
                continue
            status = (
                "ambiguous"
                if max(counts[2024][key], counts[2025][key]) > 1
                else ("linked" if key in old else "unmatched")
            )
            prior = old[key] if status == "linked" else None
            score, reason, sim = compare(r, prior, status)
            f = clean(r["flag"])
            outcome = {
                "high impact": "yes",
                "not high impact": "no",
                "presumed high impact but not high impact": "no",
            }.get(f, "unknown")
            frames.append(
                {
                    "key": token,
                    "agency": r["agency"],
                    "title": r["title"],
                    "source_ref": r["ref"],
                    "current_record": r["row"],
                    "prior_record": prior["row"] if prior else "",
                    "link": status,
                    "score": score,
                    "cues": reason,
                    "purpose_jaccard": sim,
                    "previous_classification": prior["flag"] if prior else "",
                    "current_classification": r["flag"],
                    "declared_high": outcome,
                }
            )
    out.mkdir(parents=True, exist_ok=True)
    for yr, rows in tables.items():
        if len({x["key"] for x in rows}) != len(rows):
            raise ValueError("Non-unique snapshot key")
        writecsv(out / f"snapshot-{yr}.csv.gz", sorted(rows, key=lambda r: r["key"]))
    writecsv(out / "frame.csv.gz", sorted(frames, key=lambda r: r["key"]))
    for yr, rows in tables.items():
        accounting[str(yr)]["duplicate_title_rows"] = sum(
            n for n in counts[yr].values() if n > 1
        )
    accounting["crosswalk"] = dict(collections.Counter(r["link"] for r in frames))
    (out / "coverage.json").write_text(
        json.dumps(accounting, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--fetch", action="store_true")
    a = p.parse_args()
    if a.fetch:
        a.raw.mkdir(parents=True, exist_ok=True)
        for spec in json.loads((OUT / "sources.json").read_text()):
            dest = a.raw / spec["file"]
            if not dest.exists():
                subprocess.run(
                    [
                        "curl",
                        "-fsSL",
                        "--retry",
                        "4",
                        "--retry-all-errors",
                        spec["url"],
                        "-o",
                        str(dest),
                    ],
                    check=True,
                )
    build(a.raw, a.out)
