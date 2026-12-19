"""Measure how much of Education's linkage problem the revision controls cover."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = "550a352dbea9b4404875446ec5b61a3d6b2353a44dc4f8ebf0919679dfdfa4d7"
LEDGER = "34efcfba49e47565f8153fde4b5c0059e3f6f0378fab940fbe5e3c1f3e2af554"
SOURCES = {
    "SBA": {
        "url": "https://cdn.www.sba.gov/app/uploads/2026/03/23231940/SBA%202025%20AI%20Use%20Case%20Inventory_0.xlsx?download=1",
        "sha256": "c2ff9cd51c51eb3075d912afa1b76b9adc965ae1db6fdb82de0b6d93b93329af",
    },
    "PBGC": {
        "url": "https://www.pbgc.gov/sites/default/files/documents/pbgc-individual-reported-ai-use-cases.csv",
        "sha256": "131806e812e219ac23ce2994cdfd54d181309580e63c8bb1e6982c8991f49b90",
    },
}
STRATA = ("unique_title", "repeat_title", "repeat_office")
SCENARIOS = ("none", "unique_title_only", "without_repeat_office", "all_matched")
COLUMNS = ("record", "office_group", "triple_group", "source_row")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tools(root):
    folder = root / "product/validation/extension/source_audit"
    p = folder / "revisions/revisions.py"
    spec = importlib.util.spec_from_file_location("revisions", p)
    rev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rev)
    return folder, rev, rev.module(folder / "archive/archive.py")


def inputs(root):
    folder, rev, arc = tools(root)
    frame = (root / "public/research/federal-oversight/frame.csv.gz").read_bytes()
    panel = folder / "revisions/panel.csv"
    check(
        sha(frame) == rev.FRAME and sha(panel.read_bytes()) == PANEL,
        "Frame or revision panel changed",
    )
    rows = {
        int(x["current_record"]): x
        for x in csv.DictReader(io.StringIO(gzip.decompress(frame).decode()))
    }
    controls = {int(x["omb"]) for x in arc.read_csv(panel) if x["education"] == "1"}
    pending, queues = arc.audit(folder)
    check(
        len(rows) == 3586
        and len(controls) == 497
        and not controls.intersection(pending),
        "Control population",
    )
    return rev, arc, rows, controls, pending, queues


def group(rows, key):
    """Use minimum record numbers to disclose equality without disclosing the text."""
    first = {}
    return {i: first.setdefault(key(rows[i]), i) for i in sorted(rows)}


def counts_by_title(rows):
    title = group(rows, lambda r: (r["agency"], " ".join(r["title"].split())))
    cnt = Counter(title.values())
    keep = {i for i, t in title.items() if cnt[t] > 1 or rows[i]["agency"] == "ED"}
    return title, cnt, keep


def stages(rows, ledger):
    title, cnt, keep = counts_by_title(rows)
    check(set(ledger) == keep, "Missing or extra records")
    repeated = Counter(t[0] for t in ledger.values() if t[0])
    triplets = Counter(t[1] for t in ledger.values() if t[1])
    locations = set()
    tier = {i: 0 for i in rows}
    for i, (office, triple, src) in ledger.items():
        check(
            office in keep
            and office <= i
            and title[i] == title[office]
            and ledger[office][0] == office,
            "Office group",
        )
        check(
            triple == 0
            or (
                triple in keep
                and triple <= i
                and ledger[triple][:2] == (office, triple)
            ),
            "Triple group",
        )
        if src:
            loc = (rows[i]["agency"], src)
            check(
                src >= 2 and loc not in locations and triple and triplets[triple] == 1,
                "Ambiguous or reused source",
            )
            locations.add(loc)
        tier[i] = 2 if repeated[office] > 1 else int(cnt[title[i]] > 1)
    return tier, triplets


def control_candidates(rows, ledger, tier, triplets):
    """Eligibility depends only on the original federal frame and ID availability."""

    def real_id(i):
        s = rows[i]["source_ref"]
        return s if s and s != f"2025-row-{i}" else ""

    ids = Counter((r["agency"], real_id(i)) for i, r in rows.items())
    return {
        i
        for i, (_, triple, _) in ledger.items()
        if tier[i] == 2
        and rows[i]["agency"] != "ED"
        and triple
        and triplets[triple] == 1
        and real_id(i)
        and ids[rows[i]["agency"], real_id(i)] == 1
    }


def source_cases(agency, data, arc, rev):
    check(sha(data) == SOURCES[agency]["sha256"], agency + " file changed")
    if agency == "SBA":
        return rev.cases(arc.sheet(data, literal=True), agency)
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    header = next(reader)
    check(
        header[:3] == ["Use Case ID", "Use Case Name", "Bureau/Component"]
        and header[7] == "Expected Benefit",
        "PBGC schema",
    )
    return {i: (r[0], r[1], r[2], r[6], r[7], None) for i, r in enumerate(reader, 2)}


def verified_links(rev, left, right):
    links = rev.link(left, right, "education")
    ids = Counter(rev.norm(r[0]) for r in right.values())
    for i, j in links.items():
        uid = rev.norm(left[i][0])
        check(
            uid and ids[uid] == 1 and uid == rev.norm(right[j][0]),
            "Reserved ID mismatch",
        )
    return links


def rebuild(parts):
    rev, arc, rows, _, pending, _ = parts
    raw = arc.fetch()
    archive_keys, *_ = arc.rebuild(raw, pending)
    omb = dict(
        enumerate(
            csv.DictReader(io.StringIO(raw["OMB"].decode("utf-8-sig"), newline="")), 1
        )
    )
    for i, r in rows.items():
        x = omb[i]
        check(
            x["agency"] == r["agency"]
            and rev.norm(x["use_case_name"]) == rev.norm(r["title"])
            and (x["id"].strip() or f"2025-row-{i}") == r["source_ref"],
            "Federal frame mapping",
        )
    _, _, keep = counts_by_title(rows)
    office = group(
        {i: omb[i] for i in keep},
        lambda r: (
            r["agency"],
            rev.norm(r["use_case_name"]),
            rev.norm(r["agency_bureau"]),
        ),
    )
    triple = group(
        {
            i: (o, rev.norm(omb[i]["benefits"]))
            for i, o in office.items()
            if rev.norm(omb[i]["benefits"])
        },
        lambda x: x,
    )
    ledger = {i: (office[i], triple.get(i, 0), 0) for i in keep}
    tiers, triplets = stages(rows, ledger)
    wanted = control_candidates(rows, ledger, tiers, triplets)
    check({rows[i]["agency"] for i in wanted} == set(SOURCES), "New control agency")
    for agency in ("ED", *SOURCES):
        left = {
            i: tuple(omb[i][k] for k in rev.FIELDS) + (None,)
            for i in rows
            if rows[i]["agency"] == agency
        }
        if agency == "ED":
            sheet = arc.sheet(raw["ED09"], literal=True)
            right = {
                j: tuple(v.get(k, "") for k in "ABCKLG")
                for j, v in sheet.items()
                if j > 2
            }
            links = rev.link(left, right, "education")
            check(
                {pending[i]["key"] for i in links} == archive_keys,
                "Archive join mismatch",
            )
        else:
            data = arc.download(SOURCES[agency]["url"])
            right = source_cases(agency, data, arc, rev)
            links = verified_links(rev, left, right)
        for i, j in links.items():
            if agency == "ED" or i in wanted:
                ledger[i] = (*ledger[i][:2], j)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows((i, *ledger[i]) for i in sorted(ledger))
    return out.getvalue().encode()


def bounds(queue, negative):
    result = {}
    for profile in ("Flat", "Compare", "Search"):
        score, influence = (
            {i for i, x in queue.items() if x[profile + " " + rule] == "1"}
            for rule in ("Score", "Influence")
        )
        result[profile] = [
            -len(influence - score - negative),
            len(score - influence - negative),
        ]
    return result


def summary(parts, data):
    _, _, rows, controls, pending, queue = parts
    reader = csv.DictReader(io.StringIO(data.decode()))
    check(tuple(reader.fieldnames) == COLUMNS, "Ledger schema")
    ledger = {}
    for x in reader:
        i, *fields = (int(x[k]) for k in COLUMNS)
        check(i not in ledger, "Duplicate row")
        ledger[i] = tuple(fields)
    tier, triplets = stages(rows, ledger)
    ed = {i for i, r in rows.items() if r["agency"] == "ED"}
    ids = control_candidates(rows, ledger, tier, triplets)
    linked = {i for i, (_, _, j) in ledger.items() if j}
    check(
        linked - ed == ids
        and len(ed) == 56
        and len(linked & ed) == 55
        and ed <= pending.keys(),
        "Source coverage",
    )
    source_checks = [
        {"agency": rows[i]["agency"], "record": i, "source_row": ledger[i][2]}
        for i in sorted(ids)
    ]
    strata = {}
    for t, name in enumerate(STRATA):
        ix = {i for i in rows if tier[i] == t}
        candidates = {pending[i]["key"] for i in ix & linked & ed}
        strata[name] = {
            "education": len(candidates),
            "education_pool": len(ix & ed),
            "controls": len(ix & controls),
            "flat_influence_only": sum(
                queue[k]["Flat Influence"] == "1" and queue[k]["Flat Score"] == "0"
                for k in candidates
            ),
        }
    results = {}
    for t, name in enumerate(SCENARIOS):
        negative = {pending[i]["key"] for i in ed & linked if tier[i] < t}
        results[name] = bounds(queue, negative)
    return {
        "strata": strata,
        "bounds": results,
        "repeat_office_checks": source_checks,
        "repeat_office_outside_education": sum(tier[i] == 2 for i in rows.keys() - ed),
        "sources": SOURCES,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[4])
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Rebuild linkage in memory from the pinned sources",
    )
    args = parser.parse_args()
    parts = inputs(args.root.resolve())
    data = (HERE / "links.csv").read_bytes()
    check(sha(data) == LEDGER, "Ledger digest changed")
    if args.refresh:
        check(rebuild(parts) == data, "Source projection changed")
    result = summary(parts, data)
    check(result == json.loads((HERE / "support.json").read_text()), "Result differs")
    print(result["strata"], result["bounds"])


if __name__ == "__main__":
    main()
