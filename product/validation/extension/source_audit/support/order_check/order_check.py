"""Check one Education link with and without worksheet order. Never write a queue or label."""

import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parents[1]
sys.path.insert(0, str(AUDIT / "archive"))
import archive as arc

require = arc.require
LEDGER_SHA = "addaef2295478e8c5d945a4d70d67ea25b16d7c55c65011f1082b0a85e2bfdc5"
LINKS_SHA = "34efcfba49e47565f8153fde4b5c0059e3f6f0378fab940fbe5e3c1f3e2af554"
AGENCY_SHA = "a9c03260105eb634eb35a8d102303591ddd890cc3790138143ba4d4d2d6ef683"
ED_SHA = "13b12bd2004c8c35244654a6e63834e36adf5a4f4c731874e1c4951dfb904a6d"
COLUMNS = ["version", "sheet_row", "title", "office", "benefits", "negative"]


def pinned(blob, checksum):
    require(arc.sha(blob) == checksum, "Changed source or ledger")
    return blob


def csv_rows(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))


def original_order():
    rows = csv_rows(pinned((AUDIT / "agencies/rows.csv").read_bytes(), AGENCY_SHA))
    order = {
        int(r["source_row"]): int(r["omb_record"]) for r in rows if r["agency"] == "ED"
    }
    require(
        set(order) == set(range(2, 58)) and len(set(order.values())) == 56,
        "Original row numbers",
    )
    return dict(sorted(order.items()))


def sources(folder=None, original_package=None):
    """Read exactly four hash-checked inputs. The two snapshots are one inventory."""
    spec = json.loads((AUDIT / "agencies/sources.json").read_bytes())["files"]["ED.zip"]
    if folder is None:
        raw = {k: arc.download(arc.source(k)) for k in ("OMB", "ED08", "ED09")}
        old = (
            original_package.read_bytes()
            if original_package
            else arc.download(spec["url"])
        )
    else:
        raw = {"OMB": (folder / "ombcsv.csv").read_bytes()}
        for k in ("ED08", "ED09"):
            raw[k] = (folder / arc.PINS[k][0]).read_bytes()
        old = (folder / "ED.zip").read_bytes()
    for k, blob in raw.items():
        pinned(blob, arc.PINS[k][1])
    with ZipFile(io.BytesIO(pinned(old, ED_SHA))) as z:
        (member,) = z.namelist()
        raw["old"] = pinned(z.read(member), spec["zip_member_sha256"])
    return raw


def extract(raw):
    old = arc.sheet(raw["old"])
    omb = csv_rows(raw["OMB"])
    order = original_order()
    require(len(old) == 57 and len(omb) == 3611, "Source dimensions")
    # Check all original fields before using the worksheet order. The federal CSV was resorted.
    for pos, number in order.items():
        row = omb[number - 1]
        require(
            row["agency"] == "ED" and not row["is_high_impact"], "Pending ED population"
        )
        cols = ("use_case_name", "agency_bureau", "problem_solved", "benefits")
        require(
            [old[pos][key] for key in "CABD"] == [arc.norm(row[key]) for key in cols],
            "Source mismatch",
        )
    versions = [arc.sheet(raw[k]) for k in ("ED08", "ED09")]
    fields = "ABCGL"
    projections = [
        [tuple(sheet[i][col] for col in fields) for i in range(3, 80)]
        for sheet in versions
    ]
    require(
        all(len(sheet) == 79 for sheet in versions)
        and projections[0] == projections[1],
        "Captures disagree",
    )
    require(
        len({r[0] for r in projections[0]}) == 77 and all(r[0] for r in projections[0]),
        "Duplicate archive ID",
    )
    target = versions[0]
    require(
        all(target[i]["G"] == "c) Not high-impact" for i in range(3, 80)),
        "Reassess statuses",
    )
    classes = [{}, {}, {}]
    stream = io.StringIO()
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(COLUMNS)
    for tag, table, start, cols, negative in (
        ("original", old, 2, "CAD", ""),
        ("archive", target, 3, "BCL", 1),
    ):
        for pos in range(start, len(table) + 1):
            row = table[pos]
            require(all(row.get(k) for k in cols), "Missing match field")
            keys = [d.setdefault(row[k], len(d) + 1) for k, d in zip(cols, classes)]
            out.writerow([tag, pos, *keys, negative])
    return stream.getvalue().encode()


def count(left, right):
    """Number of strictly increasing injections of the entire left sequence."""
    ways = [1] + [0] * len(left)
    for x in right:
        for j in range(len(left) - 1, -1, -1):
            if x == left[j]:
                ways[j + 1] += ways[j]
    return ways[-1]


def ordered(left, right):
    """Each dict preserves the proposed file order. Never break a tie with a row number."""
    ways = count(list(left.values()), list(right.values()))
    if ways != 1:
        return ways, {}
    target = iter(right.items())
    return ways, {i: next(j for j, v in target if v == key) for i, key in left.items()}


def unordered(left, right):
    """One occurrence on each side. The order of either table is immaterial."""
    a, b = Counter(left.values()), Counter(right.values())
    index = {value: i for i, value in right.items() if b[value] == 1}
    return {
        i: index[value] for i, value in left.items() if a[value] == 1 and value in index
    }


def diagnostics(left, right, anchors, candidate):
    ways, links = ordered(left, right)
    free = unordered(left, right)
    require(ways == 1 and len(links) == len(left), "Alignment no longer unique")
    require(all(links[i] == j for i, j in anchors.items()), "Existing link differs")
    confirm = sum(anchors.get(i) == j for i, j in free.items() if i in anchors)
    require(len(set(free) & set(anchors)) == confirm, "Order-free conflict")
    dropped = Counter()
    for i, j in anchors.items():
        altered = {k: v for k, v in right.items() if k != j}
        _, sequence = ordered(left, altered)
        direct = unordered(left, altered)
        dropped["sequence_false_links"] += int(i in sequence)
        dropped["reciprocal_false_links"] += int(i in direct)

    # Swap each adjacent pair of source identities, even when their titles are identical.
    swaps = {}
    for name, rows in (("original", left), ("archive", right)):
        events = Counter()
        for i in range(len(rows) - 1):
            sequence = list(rows.items())
            sequence[i : i + 2] = reversed(sequence[i : i + 2])
            a, b = (
                (dict(sequence), right)
                if name == "original"
                else (left, dict(sequence))
            )
            n, links2 = ordered(a, b)
            if n != 1:
                events["impossible" if n == 0 else "ambiguous"] += 1
            elif all(links2[k] == j for k, j in anchors.items()):
                events["agrees"] += 1
                require(links2[candidate] == links[candidate], "Unstable candidate")
            else:
                events["unique_but_breaks_anchor"] += 1
            require(unordered(a, b) == free, "Order affected reciprocal rule")
        swaps[name] = dict(events)
    return {
        "ordered_injections": ways,
        "agrees_with_anchors": len(anchors),
        "unordered_anchors": confirm,
        "candidate_archive_row": links[candidate],
        "reciprocal_candidate_row": free.get(candidate),
        "delete_each_anchor": dict(dropped),
        "single_adjacent_swaps": swaps,
    }


def compute(blob):
    pending, queue = arc.audit(AUDIT)
    order = original_order()
    links = csv_rows(pinned((HERE.parent / "links.csv").read_bytes(), LINKS_SHA))
    previous = {int(x["record"]): int(x["source_row"]) for x in links}
    anchors = {pos: previous[i] for pos, i in order.items() if previous[i]}
    (candidate,) = set(order) - set(anchors)
    table = csv_rows(pinned(blob, LEDGER_SHA))
    require(len(table) == 133 and list(table[0]) == COLUMNS, "Ledger shape")

    def select(group, cols):
        return {
            int(r["sheet_row"]): tuple(r[c] for c in cols)
            for r in table
            if r["version"] == group
        }

    checks = {}
    for cols in (["title"], ["title", "office"]):
        a, b = select("original", cols), select("archive", cols)
        require(
            list(a) == list(order) and list(b) == list(range(3, 80)),
            "Physical order changed",
        )
        stats = diagnostics(a, b, anchors, candidate)
        resorted = {i: a[i] for i in sorted(order, key=order.get)}
        stats["federal_order_injections"] = ordered(resorted, b)[0]
        require(
            unordered(resorted, b) == unordered(a, b),
            "Federal sorting changed order-free links",
        )
        checks["_".join(cols)] = stats
    exact = unordered(select("original", COLUMNS[2:5]), select("archive", COLUMNS[2:5]))
    require(exact == anchors, "Reference links changed")
    dest = checks["title"]["candidate_archive_row"]
    require(
        all(
            x[k] == dest
            for x in checks.values()
            for k in ["candidate_archive_row", "reciprocal_candidate_row"]
        ),
        "Order-sensitive candidate",
    )
    require(
        set(select("archive", ["negative"]).values()) == {("1",)},
        "Archive status changed",
    )

    def key(pos):
        return pending[order[pos]]["key"]

    base = {key(i) for i in anchors}
    extra = key(candidate)
    clocks = {}
    for name in arc.PROFILES:
        i, s = (
            {k for k, r in queue.items() if r[name + " " + rule] == "1"}
            for rule in ("Influence", "Score")
        )
        accepted = arc.bounds(s, i, base | {extra}, 0)
        signed = int(extra in s) - int(extra in i)
        clocks[name] = {
            "original": arc.bounds(s, i, set(), 0),
            "exact_55": arc.bounds(s, i, base, 0),
            "conditional_56": accepted,
            "candidate_positive_55_fixed": [v + signed for v in accepted],
            "any_one_error": arc.bounds(s, i, base | {extra}, 1),
        }
    return {
        "federal_pending": len(pending),
        "original_rows": len(order),
        "archive_rows": 77,
        "record": order[candidate],
        "original_sheet_row": candidate,
        "archived_sheet_row": dest,
        "order_tests": checks,
        "clocks": clocks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument(
        "--inputs", type=Path, help="Folder containing four original files"
    )
    options.add_argument(
        "--refresh", action="store_true", help="Retrieve the four originals in memory"
    )
    parser.add_argument(
        "--original-package",
        type=Path,
        help="Use a local hash-checked ED ZIP with --refresh",
    )
    args = parser.parse_args()
    if args.original_package and not args.refresh:
        parser.error("--original-package requires --refresh")
    ledger = (HERE / "classes.csv").read_bytes()
    if args.inputs or args.refresh:
        require(
            extract(sources(args.inputs, args.original_package)) == ledger,
            "Source classes differ",
        )
    result = compute(ledger)
    require(result == json.loads((HERE / "report.json").read_bytes()), "Report differs")
    print(
        "Checked Education worksheet alignment, masked controls and conditional bounds. All 426 federal blanks remain open."
    )


if __name__ == "__main__":
    main()
