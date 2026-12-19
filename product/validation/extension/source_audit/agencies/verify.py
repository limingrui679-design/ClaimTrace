"""Offline anonymous-ledger check or reconstruction from separately supplied official files."""

import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE / "sources.json").read_bytes())
SUMMARY = json.loads((HERE / "summary.json").read_bytes())
# Zero-based source columns, ordered as in the selection list for each agency.
INDEX = {
    "ED": (2, 0, 1, 3),
    "GSA": (0, 1),
    "NSF": (1, 0, 3, 4),
    "PBGC": (1, 0, 2, 6, 7),
    "CFTC": (1, 0, 2, 3),
    "OSC": (1, 0, 2, 10, 11),
    "FCA": (1, 0, 2, 10, 11),
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def digest(value):
    return sha(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


def norm(text):
    return " ".join(text.split())


def verify_table():
    for name, checksum in SUMMARY["sha256"].items():
        check(sha((HERE / name).read_bytes()) == checksum, "Changed file: " + name)
    result = {}
    with (HERE / "rows.csv").open(encoding="utf-8", newline="") as stream:
        for record, agency, row, status in list(csv.reader(stream))[1:]:
            n = int(record)
            check(0 < n <= SUMMARY["omb_rows"] and n not in result, "Invalid record")
            check((agency == "DOC") == (row == ""), "Unexpected row availability")
            if row:
                check(int(row) > 0, "Invalid source index")
            result[n] = agency, int(row) if row else None, status
    matched = [(a, r) for a, r, _ in result.values() if r]
    check(len(result) == SUMMARY["pending"] == 426, "Pending count")
    check(
        len(matched) == len(set(matched)) == SUMMARY["matched"] == 203,
        "Reused or missing row",
    )
    check(Counter(v[0] for v in result.values()) == SUMMARY["agency"], "Agency counts")
    check(Counter(v[2] for v in result.values()) == SUMMARY["status"], "Source counts")
    check(SUMMARY["new_row_declarations"] == 0, "Changed outcome")
    return result


def xlsx(data):
    """Read sparse cells in the first worksheet of a hash-verified XLSX."""
    with ZipFile(BytesIO(data)) as z:

        def text(node):
            return "".join(s.text or "" for s in node.iter() if s.tag.endswith("}t"))

        strings = [text(x) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for row in sheet.findall(".//{*}row"):
            vals = {}
            for c in row.findall("{*}c"):
                addr = c.attrib["r"].rstrip("0123456789")
                if len(addr) > 1:
                    continue
                raw = c.findtext("{*}v") or ""
                if c.get("t") == "s":
                    raw = strings[int(raw)]
                if c.get("t") == "inlineStr":
                    raw = text(c)
                vals[ord(addr) - 65] = raw
            yield int(row.attrib["r"]), vals


def source_rows(agency, data, spec):
    if agency == "ED":
        with ZipFile(BytesIO(data)) as z:
            (member,) = z.infolist()
            data = z.read(member)
            check(sha(data) == spec["zip_member_sha256"], "Changed ED spreadsheet")
    columns = INDEX[agency]
    if agency in ("ED", "NSF", "FCA", "OSC"):
        raw = xlsx(data)
    else:
        raw = (
            (n, dict(enumerate(r)))
            for n, r in enumerate(
                csv.reader(StringIO(data.decode("utf-8-sig"), newline="")), 1
            )
        )
    header = 2 if agency in ("NSF", "FCA", "OSC") else 1
    impact = agency in ("OSC", "FCA")
    found = False
    for n, v in raw:
        if n < header:
            continue
        if n == header:
            positions = [
                i for i, h in v.items() if re.search(r"high.impact", h, re.IGNORECASE)
            ]
            check(positions == ([6] if impact else []), agency + " schema")
            found = True
            continue
        if any(v.values()):
            check(found, agency + " header")
            fields = {
                k: v.get(i, "") for k, i in zip(spec["selection"], columns, strict=True)
            }
            yield n, fields, norm(v.get(6, "")) if impact else None


def identity(agency, columns, row):
    values = []
    for k in columns:
        v = norm(row[k])
        if agency == "PBGC" and k == "problem_solved":
            v = "".join(v.split())
        if agency == "FCA" and k == "agency_bureau" and v == "N/A":
            v = ""
        values.append(v)
    return tuple(values)


def tva(omb, ledger, fresh):
    """Reconcile saved projections and, optionally, a separately exported rendered table."""
    spec = MANIFEST["tva"]
    by_name = {
        norm(r["use_case_name"]): (n, norm(r["agency_bureau"]))
        for n, r in omb.items()
        if r["agency"] == "TVA"
    }
    check(len(by_name) == 59, "TVA names")
    bureau = sorted([[name, v[1]] for name, v in by_name.items()])
    check(
        digest(bureau) == spec["title_bureau_sorted_sha256"],
        "TVA name/bureau projection",
    )
    if fresh:
        table = json.loads(fresh.read_bytes())
        check(
            digest(table) == spec["normalized_table_with_header_original_order_sha256"],
            "Changed TVA table",
        )
        check(len(table) == 60 and all(len(row) == 5 for row in table), "TVA shape")
        check(sorted([row[:2] for row in table[1:]]) == bureau, "TVA bureaus")
        pairs = [[row[0], row[4]] for row in table[1:]]
    else:
        # Only a cross-check of recorded row order against the browser digest.
        names = sorted(by_name, key=lambda name: ledger[by_name[name][0]][1])
        pairs = [[name, "Neither"] for name in names]
    check(
        digest(pairs) == spec["title_impact_original_order_sha256"], "TVA source order"
    )
    check(digest(sorted(pairs)) == spec["title_impact_sorted_sha256"], "TVA categories")
    check(all(v == "Neither" for _, v in pairs), "Unexpected category")
    return {
        by_name[name][0]: ("TVA", i, "different_taxonomy")
        for i, (name, _) in enumerate(pairs, 1)
    }


def rebuild(folder, ledger, fresh):
    files = {}
    for name, spec in MANIFEST["files"].items():
        blob = (folder / name).read_bytes()
        check(sha(blob) == spec["sha256"], "Unexpected source: " + name)
        files[name] = blob
    omb = dict(
        enumerate(
            csv.DictReader(
                StringIO(files["ombcsv.csv"].decode("utf-8-sig"), newline="")
            ),
            1,
        )
    )
    check(len(omb) == SUMMARY["omb_rows"], "OMB inventory size")
    pending = {n for n, r in omb.items() if not r["is_high_impact"].strip()}
    check(pending == ledger.keys(), "Different OMB cohort")
    result = {
        n: ("DOC", None, "unavailable") for n in pending if omb[n]["agency"] == "DOC"
    }
    result.update(tva(omb, ledger, fresh))
    for name, spec in MANIFEST["files"].items():
        if "selection" not in spec:
            continue
        a = name.split(".")[0]
        index = {}
        for i, row, v in source_rows(a, files[name], spec):
            ident = identity(a, spec["selection"], row)
            check(ident not in index, a + " duplicate source key")
            index[ident] = i, v
        check(len(index) == spec["matched_including_controls"], a + " source count")
        for n, r in omb.items():
            if r["agency"] != a:
                continue
            match = index.pop(identity(a, spec["selection"], r), None)
            check(match is not None, a + " missing or repeated key")
            i, v = match
            if n not in pending:
                check(
                    a == "FCA"
                    and i in (3, 5)
                    and v.startswith("c)")
                    and v[2:].strip().lower() == r["is_high_impact"].lower(),
                    "Control cells",
                )
                continue
            check(not v, a + " observed an unexpected declaration")
            result[n] = (a, i, "no_impact_column" if v is None else "blank_cell")
        check(not index, a + " unmatched rows")
    check(result == ledger, "Different source mapping")
    print(
        "External files verified. 144 pending matched plus two controls in seven agency files."
    )
    print(
        "TVA matches 59 rows via",
        "supplied rendered table." if fresh else "saved projections only.",
    )
    print("DOC remains unverified at agency level for 223 rows.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--inputs",
        type=Path,
        help="Separate directory with the ten named inputs in sources.json",
    )
    ap.add_argument(
        "--tva",
        type=Path,
        help="Optional rendered table JSON from the public site, with --inputs",
    )
    args = ap.parse_args()
    if args.tva and not args.inputs:
        ap.error("--tva requires --inputs")
    ledger = verify_table()
    # Reconcile the two independently generated ledgers at case level.
    with (HERE.parent / "records.csv").open(encoding="utf-8", newline="") as f:
        original = {(r["agency"], r["csv_record"]) for r in csv.DictReader(f)}
    with (HERE / "rows.csv").open(encoding="utf-8", newline="") as f:
        traced = {(r["agency"], r["omb_record"]) for r in csv.DictReader(f)}
    if len(original) != 426 or original != traced:
        raise ValueError("Agency mappings do not cover exactly the pending cases")
    print(
        "Anonymous ledger verified. 426 pending across nine agencies, 203 agency matches."
    )
    if args.inputs:
        rebuild(args.inputs, ledger, args.tva)


if __name__ == "__main__":
    main()
