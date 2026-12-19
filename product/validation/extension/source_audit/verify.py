"""Check two OMB encodings and an older classification without assigning outcomes."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
EXT = HERE.parent
FRAME = HERE.parents[3] / "public/research/federal-oversight/frame.csv.gz"
PENDING = HERE / "records.csv"
FINDINGS = HERE / "audit.json"
OMB = "https://raw.githubusercontent.com/ombegov/"
BASE = (
    OMB
    + "2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/"
)
DATA = BASE + "Data/2025_individually_reported_AI_use_cases."
UPSTREAM = {
    "csv": (
        DATA + "csv",
        "a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0",
    ),
    "xlsx": (
        DATA + "xlsx",
        "5f43999c8358153a2c69988a7807769030fc4b3313e37156a029c6c244eec50e",
    ),
    "fields": (
        BASE + "Validation/data_sourcing_summary.md",
        "e77c9e7751626712abb6139cb704e1246751d57ce4814df6a2c47d965c2c62ea",
    ),
    "history": (
        OMB
        + "2024-Federal-Agency-AI-Use-Case-Inventory/4a29d132291261d4829b187acd8af618e7295294/data/2024_consolidated_ai_inventory_raw_v2.csv",
        "789e1bac6d2551e8f90e5cfc5feb37ac23c6ca9f302f5af92fea8a577caa0a83",
    ),
}
FROZEN = {
    FRAME: "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835",
    EXT
    / "identities.csv": "60b1d2c91e877d503b4d845310f9124116b81f01a0e0f770d42e66969619f10f",
    EXT
    / "frozen.csv": "48baecab50ad61e6231d1c1ef4974d467cc73b1cfe3095e5734d5dadc2184ab3",
}
KEYS = ("agency", "id", "use_case_name", "problem_solved", "benefits")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(values):
    return digest(json.dumps(values, ensure_ascii=True).encode())


def fetch(source):
    url, expected = UPSTREAM[source]
    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "ClaimTrace-Source-Check/1.0",
                        "Accept-Encoding": "identity",
                    },
                ),
                timeout=30,
            ) as f:
                payload = b"".join(iter(lambda: f.read(16384), b""))
            if digest(payload) != expected:
                raise OSError(
                    f"Unexpected {source} source: {len(payload)} bytes, {digest(payload)}"
                )
            return payload
        except (OSError, IncompleteRead):
            if attempt == 4:
                raise
            time.sleep(1 + attempt)


def inventory():
    for path, expected in FROZEN.items():
        require(
            digest(path.read_bytes()) == expected, "Frozen input changed: " + path.name
        )
    with gzip.open(FRAME, "rt", encoding="utf8") as f:
        frame = list(csv.DictReader(f))
    with (EXT / "identities.csv").open(encoding="utf8") as f:
        ids = {r["key"]: r for r in csv.DictReader(f)}
    rows = {r["key"]: r for r in frame if r["declared_high"] == "unknown"}
    require(
        len(frame) == 3586 and len(rows) == 426 and rows.keys() == ids.keys(),
        "Unexpected cohort",
    )
    require(
        len({r["fingerprint"] for r in ids.values()}) == 426,
        "Duplicate frozen identity",
    )
    return frame, rows, ids


def workbook(blob):
    # The official workbook has a blank first row. Use cell coordinates for sparse rows.
    with ZipFile(io.BytesIO(blob)) as z:
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    for node in sheet.findall(".//{*}row"):
        row = {}
        for cell in node.findall("{*}c"):
            col = cell.attrib["r"].rstrip("0123456789")
            if col not in {"A", "C", "D", "I", "M", "N"}:
                continue
            require(cell.get("t") != "s", "Expected inline Excel strings")
            row[col] = "".join(cell.itertext())
        number = int(node.attrib["r"])
        if number == 2:
            require(
                row["I"] == "Is the AI use case high-impact?",
                "Unexpected impact header",
            )
        if number > 2:
            yield number, tuple(row.get(k, "") for k in "ACDMN"), row.get("I", "")


def metadata(blob, agencies):
    out = {}
    for block in blob.decode().split("### "):
        code = re.search(r"\(([A-Z]+)\)", block.splitlines()[0])
        if not code or code[1] not in agencies:
            continue
        (line,) = (s for s in block.splitlines() if "**is_high_impact**" in s)
        original, _, _, empty = [s.strip() for s in line.strip("|").split("|")]
        if original == "-":
            require(empty == "Yes", "Undocumented absence")
            kind = "no_mapped_field"
        else:
            kind = "all_blank" if empty == "Yes" else "partially_reported"
        out[code[1]] = kind
    require(set(out) == agencies, "Missing agency mapping")
    return out


def extract(frame, rows, ids):
    """Reconstruct a redacted evidence projection in memory from four pinned files."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        raw = dict(zip(UPSTREAM, pool.map(fetch, UPSTREAM)))
    fields = metadata(raw["fields"], {r["agency"] for r in rows.values()})
    current = list(
        csv.DictReader(io.StringIO(raw["csv"].decode("utf-8-sig"), newline=""))
    )
    prior = list(csv.reader(io.StringIO(raw["history"].decode("cp1252"), newline="")))
    require("rights-impacting" in prior[0][10], "Unexpected 2024 question")
    for r in frame:
        c = current[int(r["current_record"]) - 1]
        require(
            c["is_high_impact"].strip() == r["current_classification"],
            "2025 field changed",
        )
        if r["link"] == "linked":
            old = prior[int(r["prior_record"])]
            require(
                old[10].strip() == r["previous_classification"]
                and old[2].strip().upper() == r["agency"],
                "2024 link changed",
            )
    xlsx = defaultdict(list)
    short = Counter()
    for row, values, flag in workbook(raw["xlsx"]):
        xlsx[identity(values)].append((row, flag))
        short[values[:3]] += 1
    require(
        sum(map(len, xlsx.values())) == len(current) == 3611,
        "Unexpected inventory size",
    )
    csv_ids = Counter(identity([r[k] for k in KEYS]) for r in current)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "key",
            "agency",
            "csv_record",
            "sheet1_row",
            "fingerprint",
            "short_key_matches",
            "field_status",
            "csv_impact",
            "xlsx_impact",
        ]
    )
    for key, r in sorted(rows.items()):
        c = current[int(r["current_record"]) - 1]
        vals = tuple(c[k] for k in KEYS)
        h = identity(vals)
        require(
            h == ids[key]["fingerprint"] and csv_ids[h] == len(xlsx[h]) == 1,
            "Unresolved or nonunique identity",
        )
        ((number, label),) = xlsx[h]
        writer.writerow(
            [
                key,
                r["agency"],
                r["current_record"],
                number,
                h,
                short[vals[:3]],
                fields[r["agency"]],
                c["is_high_impact"],
                label,
            ]
        )
    return buf.getvalue().encode()


def measure(frame, rows, ids, projection):
    entries = list(csv.DictReader(io.StringIO(projection.decode())))
    require(
        len(entries) == len({r["key"] for r in entries}) == len(rows),
        "Missing or duplicate keys",
    )
    require(len({r["sheet1_row"] for r in entries}) == len(rows), "Reused workbook row")
    groups = {}
    for e in entries:
        k = e["key"]
        r = rows[k]
        require(
            e["agency"] == ids[k]["agency"] == r["agency"]
            and e["fingerprint"] == ids[k]["fingerprint"],
            "Identity mismatch",
        )
        require(
            e["csv_record"] == r["current_record"]
            and 3 <= int(e["sheet1_row"]) <= 3613,
            "Record index mismatch",
        )
        require(
            e["csv_impact"] == e["xlsx_impact"] == r["current_classification"] == "",
            "Unanticipated disclosure",
        )
        group = groups.setdefault(
            r["agency"],
            {
                "field": e["field_status"],
                "records": 0,
                "ambiguous_short_key": 0,
                "historical_link": 0,
            },
        )
        require(
            e["field_status"] == group["field"] and int(e["short_key_matches"]) >= 1,
            "Inconsistent projection",
        )
        group["records"] += 1
        group["ambiguous_short_key"] += int(e["short_key_matches"]) > 1
        group["historical_link"] += r["link"] == "linked"
    linked = [r for r in frame if r["link"] == "linked"]
    observed = [r for r in linked if r["declared_high"] != "unknown"]
    negative = [r for r in observed if r["previous_classification"] == "Neither"]
    positive = [
        r
        for r in observed
        if r["previous_classification"].lower()
        in {"both", "rights-impacting", "safety-impacting"}
    ]
    similar = [
        r
        for r in negative
        if r["purpose_jaccard"] and float(r["purpose_jaccard"]) >= 0.45
    ]

    def counts(subset):
        return {
            "rows": len(subset),
            "agencies": len({r["agency"] for r in subset}),
            "high": sum(r["declared_high"] == "yes" for r in subset),
        }

    return {
        "upstream": {k: {"url": url, "sha256": h} for k, (url, h) in UPSTREAM.items()},
        "records_sha256": digest(projection),
        "agencies": groups,
        "pending": len(entries),
        "blank_in_both": len(entries),
        "ambiguous_short_key": sum(g["ambiguous_short_key"] for g in groups.values()),
        "field_status": dict(Counter(e["field_status"] for e in entries)),
        "pending_link": dict(Counter(r["link"] for r in rows.values())),
        "linked_pending_old_status": dict(
            Counter(r["previous_classification"] for r in linked if r["key"] in rows)
        ),
        "history": {
            "linked": len(linked),
            "disclosed": counts(observed),
            "neither": counts(negative),
            "neither_jaccard_at_least_045": counts(similar),
            "rights_or_safety": counts(positive),
            "other_previous_status": len(observed) - len(negative) - len(positive),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Redownload and compare all four pinned sources in memory",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="With --refresh, regenerate this audit only",
    )
    args = parser.parse_args()
    if args.write and not args.refresh:
        parser.error("--write requires --refresh")
    frame, rows, ids = inventory()
    data = extract(frame, rows, ids) if args.refresh else PENDING.read_bytes()
    result = measure(frame, rows, ids, data)
    if args.write:
        PENDING.write_bytes(data)
        FINDINGS.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8"
        )
    else:
        require(data == PENDING.read_bytes(), "Raw-source projection has changed")
        require(
            result == json.loads(FINDINGS.read_text(encoding="utf8")),
            "Published audit mismatch",
        )
    print(
        "Verified 426 pending rows, 9 agencies and",
        result["history"]["linked"],
        "historic links.",
        "Pinned sources re-fetched." if args.refresh else "Offline projection checked.",
    )
