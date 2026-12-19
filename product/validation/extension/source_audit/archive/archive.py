"""Verify a separate archival sensitivity analysis without changing a frozen OMB label."""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
REV = "3d6767c54da02a05f8b705becf0a84ea01105e83"
BASE = f"https://raw.githubusercontent.com/madialder/2025-federal-AI-use-case-inventory-log/{REV}/2025%20inventories/"
OMB = "https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv"
PINS = {
    "OMB": (OMB, "a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0"),
    "DOC": (
        "DOC 260130 Artificial-Intelligence-Use-Case-Inventory-FY25.xlsx",
        "9a478525a93c948545396df0c01c34afaa83ed6a68001f51d24e1535d44d3157",
    ),
    "ED08": (
        "ED 260208 ai-inventory-2025-113183.xlsx",
        "44fc1f6e4b14bc2006fa6c3c34f04407ffbc4c8e9e50bd8f7a706a256c3da164",
    ),
    "ED09": (
        "ED 260209 ai-inventory-2025-113183.xlsx",
        "6136f2c0b3f0376ada59a53fd3bb97c70578fcc17c079a84341fef22ce36e075",
    ),
    "NSF01": (
        "NSF 260130 NSF-EO13960-AI-Use-Case-Inventory.xlsx",
        "90d41caf61a85ab6ca383da0bbf841613e25139e19c407faaca98361ce13c349",
    ),
    "NSF02": (
        "NSF 260212 NSF-EO13960-AI-Use-Case-Inventory.xlsx",
        "25edca697a197fee0b39443292036f088193370eb5115141863754004f550218",
    ),
    "GSA": (
        "GSA 260402 GSA-AI-use-case-inventory-2025.csv",
        "804d8e796a86ca6982020e4ddacd1fcdfdc1feae7a1427cce286eec20c3f7cab",
    ),
}
BUDGETS = (0, 1, 5, 10, 55)
PROFILES = ("Flat", "Compare", "Search")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def source(name):
    return PINS[name][0] if name == "OMB" else BASE + quote(PINS[name][0])


def download(url):
    import requests

    for attempt in range(3):
        try:
            r = requests.get(url, timeout=35)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if attempt == 2:
                raise


def fetch():
    archive_url = f"https://codeload.github.com/madialder/2025-federal-AI-use-case-inventory-log/zip/{REV}"
    data = {"OMB": download(OMB)}
    with ZipFile(io.BytesIO(download(archive_url))) as z:
        for name, (fn, _) in PINS.items():
            if name != "OMB":
                (entry,) = [
                    path
                    for path in z.namelist()
                    if path.endswith("/2025 inventories/" + fn)
                ]
                data[name] = z.read(entry)
    for name, blob in data.items():
        require(sha(blob) == PINS[name][1], name + " digest changed")
    return data


def norm(s):
    return " ".join(s.split())


def sheet(b, *, literal=False):
    # Read data cells by physical address. Never consult the answer dictionaries on other sheets.
    with ZipFile(io.BytesIO(b)) as z:

        def text(x):
            return "".join(t.text or "" for t in x.findall(".//{*}t"))

        strings = [text(x) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        tree = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    out = {}
    for row in tree.findall(".//{*}row"):
        cells = {}
        for x in row.findall("{*}c"):
            v = x.findtext("{*}v") or ""
            if x.get("t") == "s":
                v = strings[int(v)]
            if x.get("t") == "inlineStr":
                v = text(x)
            if norm(v):
                cells[x.attrib["r"].rstrip("0123456789")] = v if literal else norm(v)
        if cells:
            out[int(row.attrib["r"])] = cells
    return out


def observed(b):
    return list(csv.reader(io.StringIO(b.decode("utf-8-sig"), newline="")))


def edu_choices(row, ed):
    c = [
        (j, r) for j, r in ed.items() if j > 2 and r["B"] == norm(row["use_case_name"])
    ]
    p = [(j, r) for j, r in c if r["C"] == norm(row["agency_bureau"])]
    e = [(j, r) for j, r in p if r.get("L") == norm(row["benefits"]) and r.get("L")]
    return (len(c), len(p), len(e)), e


def rebuild(raw, pending):
    omb = list(csv.DictReader(io.StringIO(raw["OMB"].decode("utf-8-sig"), newline="")))
    require(
        len(omb) == 3611
        and set(pending)
        == {i for i, r in enumerate(omb, 1) if not r["is_high_impact"]},
        "OMB cohort",
    )
    sheets = {a: sheet(b) for a, b in raw.items() if a not in ["GSA", "OMB"]}
    for a in ["DOC", "NSF01", "NSF02"]:
        require(
            not any(
                re.search(r"high.impact", h, re.IGNORECASE)
                for h in sheets[a][2].values()
            ),
            a + " header",
        )
    gsa = observed(raw["GSA"])
    require(
        len(gsa) == 50
        and not any(re.search(r"high.impact", h, re.IGNORECASE) for h in gsa[0]),
        "GSA header",
    )
    checked_gsa = {(norm(r[0]), norm(r[1])) for r in gsa[1:]}
    expected_gsa = {
        (norm(r["use_case_name"]), norm(r["problem_solved"]))
        for r in omb
        if r["agency"] == "GSA"
    }
    require(len(checked_gsa) == 49 and checked_gsa == expected_gsa, "GSA mismatch")
    checked_nsf = {
        tuple(v.get(k, "") for k in "ABDE") for j, v in sheets["NSF02"].items() if j > 2
    }
    expected_nsf = {
        tuple(
            norm(r[k])
            for k in ("id", "use_case_name", "agency_bureau", "problem_solved")
        )
        for r in omb
        if r["agency"] == "NSF"
    }
    require(len(checked_nsf) == 17 and checked_nsf == expected_nsf, "NSF mismatch")
    docs = sheets["DOC"]
    require(
        sum("F" not in v for j, v in docs.items() if j > 2) == 198,
        "DOC description count",
    )
    require(len(docs) == 225 and set(docs[2]) == set("ABCDEF"), "DOC dimensions")
    doc_lookup = {
        tuple(r.get(k, "") for k in "ABDF"): j for j, r in docs.items() if j > 2
    }
    require(len(doc_lookup) == 223, "DOC duplicate key")
    for a in ["ED08", "ED09"]:
        s = sheets[a]
        require(len(s) == 79 and "high-impact" in s[2]["G"].lower(), "ED header")
        require(len({r["A"] for j, r in s.items() if j > 2}) == 77, "ED IDs")
        require(
            all(
                r.get("G", "").lower() == "c) not high-impact"
                for j, r in s.items()
                if j > 2
            ),
            "ED vocabulary changed",
        )
    literal = {a: sheet(raw[a], literal=True) for a in ("ED08", "ED09")}
    used = set()
    candidates = set()
    titles = offices = verbatim = 0
    for n, d in sorted(pending.items()):
        a = d["agency"]
        row = omb[n - 1]
        require(
            row["agency"] == a
            and sha(
                json.dumps(
                    [
                        row[k]
                        for k in (
                            "agency",
                            "id",
                            "use_case_name",
                            "problem_solved",
                            "benefits",
                        )
                    ]
                ).encode()
            )
            == d["fingerprint"],
            "OMB identity",
        )
        if a == "DOC":
            doc_lookup.pop(
                tuple(
                    norm(row[k])
                    for k in ("id", "use_case_name", "agency_bureau", "problem_solved")
                )
            )
        if a == "ED":
            counts, first = edu_choices(row, sheets["ED08"])
            other, second = edu_choices(row, sheets["ED09"])
            require(counts == other and len(first) <= 1, "ED changed or ambiguous")
            titles += int(counts[0] > 1)
            offices += int(counts[1] > 1)
            if not first:
                continue
            (j, r), (k, t) = first[0], second[0]
            require(
                r["A"] == t["A"] and r["G"] == t["G"],
                "Inconsistent ED identity or status",
            )
            require(r["A"] not in used, "source reused")
            used.add(r["A"])
            candidates.add(d["key"])
            differences = [
                tuple(
                    c
                    for c, field in zip(
                        "BCL", ("use_case_name", "agency_bureau", "benefits")
                    )
                    if literal[version][pos][c] != row[field]
                )
                for version, pos in (("ED08", j), ("ED09", k))
            ]
            require(
                differences[0] == differences[1] and differences[0] in ((), ("L",)),
                "literal match changed",
            )
            verbatim += int(not differences[0])
    require(not doc_lookup, "Unmatched DOC rows")
    return candidates, titles, offices, verbatim


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(root):
    ledger = root / "records.csv"
    require(
        sha(ledger.read_bytes())
        == "9662013ce117e4d73d8f99d360d1484fe6f94e73cda9c0f054157a1b065f587b",
        "Original records changed",
    )
    frozen = root.parent / "frozen.csv"
    require(
        sha(frozen.read_bytes())
        == "48baecab50ad61e6231d1c1ef4974d467cc73b1cfe3095e5734d5dadc2184ab3",
        "queue changed",
    )
    pending = {int(r["csv_record"]): r for r in read_csv(ledger)}
    queue = {r["key"]: r for r in read_csv(frozen)}
    require(
        len(pending) == len(queue) == 426
        and all(
            r["agency"] == queue[r["key"]]["agency"]
            and r["csv_impact"] == r["xlsx_impact"] == ""
            for r in pending.values()
        ),
        "base audit changed",
    )
    return pending, queue


def bounds(score, influence, candidates, errors):
    """Sharp endpoints if at most errors of the candidate negatives are wrong."""
    require(0 <= errors <= len(candidates), "error budget")

    def extreme(only):
        return len(only - candidates) + min(errors, len(only & candidates))

    return [-extreme(influence - score), extreme(score - influence)]


def compare(queue, candidates):
    results = {}
    for profile in PROFILES:
        i, s = (
            {k for k, r in queue.items() if r[profile + " " + rule] == "1"}
            for rule in ("Influence", "Score")
        )
        baseline = [-len(i - s), len(s - i)]
        conditional = [-len(i - s - candidates), len(s - i - candidates)]
        sensitivity = {str(k): bounds(s, i, candidates, k) for k in BUDGETS}
        require(
            sensitivity["0"] == conditional and sensitivity["55"] == baseline,
            "boundary mismatch",
        )
        results[profile] = {
            "score_candidate_rows_selected": len(s & candidates),
            "influence_candidate_rows_selected": len(i & candidates),
            "original_score_minus_influence": baseline,
            "conditional_score_minus_influence": conditional,
            "max_error_bounds": sensitivity,
        }
    return results


def aggregate(queue, candidates, titles, offices, verbatim):
    return {
        "inputs": {k: {"url": source(k), "sha256": v[1]} for k, v in PINS.items()},
        "archive_status": {
            "field_absent": sum(r["agency"] == "DOC" for r in queue.values()),
            "archive_negative": len(candidates),
            "unmatched": sum(r["agency"] == "ED" for r in queue.values())
            - len(candidates),
        },
        "ed_ambiguous_title": titles,
        "ed_ambiguous_office_title": offices,
        "ed_literal_matches": verbatim,
        "ed_whitespace_only_matches": len(candidates) - verbatim,
        "omb_blank": len(queue),
        "conditional_unknown": len(queue) - len(candidates),
        "fixed_queue_sensitivity": compare(queue, candidates),
    }


def validate(result, queue):
    # A single omitted case must support every profile and budget simultaneously.
    ed = {key for key, r in queue.items() if r["agency"] == "ED"}
    require(len(ed) == 56, "Education cohort")
    feasible = sum(
        aggregate(queue, ed - {missing}, 46, 8, 50) == result for missing in ed
    )
    require(feasible > 0, "no joint solution for the three clocks")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--audit", type=Path, default=HERE.parent)
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    require(not a.write or a.refresh, "--write requires --refresh")
    pending, queue = audit(a.audit)
    summary = HERE / "summary.json"
    if a.refresh:
        result = aggregate(queue, *rebuild(fetch(), pending))
        validate(result, queue)
        if a.write:
            summary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
        require(result == json.loads(summary.read_bytes()), "archival replay mismatch")
    else:
        validate(json.loads(summary.read_bytes()), queue)
    print("Three clocks and five error budgets verified. All 426 OMB blanks unchanged.")


if __name__ == "__main__":
    main()
