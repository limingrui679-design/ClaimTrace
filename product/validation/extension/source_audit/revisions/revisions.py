"""Test the frozen audit on independently captured, revised 2025 agency inventories."""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import re
from collections import Counter
from math import gcd
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SCOPE = ("DHS", "EPA", "NASA")
CUTOFF = "260413"
FRAME = "854623b7c6198e32dc783732009caab5c8518b155c90ffb483f66986da956835"
STANDARD = "497ec81b7a6f994944d7f2ede05f7ec01855fb4330ef2fe9a7759295b44aa89a"
EDITION = "06c7ebeef5b376524211042bd9673b2a7fefd3e3"
OFFICIAL = {
    "DHS": (
        "https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx",
        "0d17e59cc0ce77d26823a8425f6b290437b9c7d6d237732b215059b048efdb08",
    ),
    "EPA": (
        "https://www.epa.gov/system/files/documents/2026-01/epas-2025-ai-use-cases-all-use-cases.xlsx",
        "ec7b49f902a99cb6b9fdafc52a42b6d82b4ec6a1be01a6463353ddf423d44a06",
    ),
    "NASA": (
        "https://www.nasa.gov/wp-content/uploads/2023/09/omb-individual-use-case-report-publishable-20260513.xlsx",
        "2aabaaeb960ff2fac480b4dcd2992f2205e51e0da2134be8888dcfb2760a47f8",
    ),
}
PINS = {
    "DHS 260128": "a22dcafce5e15bba6f2bfa3fb2fcecadee091270190c8ef7db09d28a829d1fbe",
    "DHS 260715": "cc19b824c96b2b66b2d7506107c0caa3a25c9a6e7b50ef854a210326a5f5cdfa",
    "NASA 260130": "f8b258779c75f58e04e7ebeb77569a176943a7b13b3a5004cbb70a8edf1e10a7",
    "NASA 260520": "2aabaaeb960ff2fac480b4dcd2992f2205e51e0da2134be8888dcfb2760a47f8",
    "EPA 260413": "505926fe3b1c44293d0d23cb6f678c237e134e6e4f3047a25d9f23d8a6790db5",
    "EPA 260511": "ec7b49f902a99cb6b9fdafc52a42b6d82b4ec6a1be01a6463353ddf423d44a06",
}
FIELDS = ("id", "use_case_name", "agency_bureau", "problem_solved", "benefits")
OMB_LABEL = {
    "High-impact": "H",
    "Presumed High-Impact, but Not High-impact": "P",
    "Not High-impact": "N",
}
AGENCY_LABEL = {
    "a) High-impact": "H",
    "b) Presumed high-impact but determined not high-impact": "P",
    "b) Presumed high-impact, but determined not high-impact": "P",
    "c) Not high-impact": "N",
}
POLICIES = ("literal", "title", "education", "stable")
COLUMNS = ("omb", "before", "after", "old", "new", *POLICIES)
REPORT = HERE / "summary.json"
LEDGER = HERE / "panel.csv"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def norm(x):
    return " ".join(x.split())


def cases(sheet, agency):
    """Inspect only the data worksheet. Keep the native strings for literal matching."""
    use = "ABCJKF" if agency == "DHS" else "ABCKLG"
    header = sheet[2]
    require(
        [norm(header[k]) for k in "BC" + use[-1]]
        == ["Use Case Name", "Bureau/Component", "Is the AI use case high-impact?"]
        and norm(header["A"]).startswith("Use Case ID")
        and norm(header[use[3]]).startswith("What problem is")
        and norm(header[use[4]]).startswith("What are the expected benefits"),
        f"{agency} schema",
    )
    public = {}
    for j, cells in sheet.items():
        if j <= 2 or not any(cells.get(k) for k in use):
            continue
        if agency != "DHS":
            status = norm(cells["E"])
            if status.startswith(("b) Yes", "c) Yes")):
                continue
            require(status in {"No", "a) No"}, "Unknown disclosure flag")
        public[j] = (
            *tuple(cells.get(k, "") for k in use[:-1]),
            AGENCY_LABEL[norm(cells[use[-1]])],
        )
    return public


def link(left, right, rule):
    """Use only identity fields. Every accepted key must be unique in both directions."""

    def key(row):
        uid, title, bureau, _, benefits = map(norm, row[:5])
        if rule == "literal":
            return row[:5] if uid and title and bureau else None
        if rule == "title":
            return title or None
        if rule == "education":
            return (title, bureau, benefits) if title and bureau and benefits else None
        if rule == "stable":
            return uid if uid else None
        raise ValueError(rule)

    keys = {i: key(row) for i, row in left.items()}
    offered = {j: key(row) for j, row in right.items()}
    lc, rc = Counter(keys.values()), Counter(offered.values())
    ix = {v: j for j, v in offered.items() if v and rc[v] == 1}
    out = {}
    for i, k in keys.items():
        if lc[k] != 1 or k not in ix:
            continue
        j = ix[k]
        if rule == "stable" and not all(
            norm(left[i][c]) and norm(left[i][c]) == norm(right[j][c]) for c in (1, 2)
        ):
            continue
        out[i] = j
    return out


def releases(z):
    """All non-commercial agency series with an individual workbook after April 13."""
    dates = {}
    for path in z.namelist():
        parts = path.split("/")
        if parts[-2] != "2025 inventories":
            continue
        match = re.fullmatch(r"([A-Z]+) (\d{6}) .+\.xlsx", parts[-1])
        if match:
            agency, date = match.groups()
            choices = dates.setdefault(agency, {})
            require(date not in choices, "Multiple versions on one date")
            choices[date] = path
    eligible = {a for a, d in dates.items() if max(d) > CUTOFF}
    require(eligible == set(SCOPE), "Archive support changed")
    result = {}
    for a in SCOPE:
        first, last = min(dates[a]), max(dates[a])
        require(first <= CUTOFF < last, "Incomplete control series")
        result[a] = []
        for date in (first, last):
            raw = z.read(dates[a][date])
            require(digest(raw) == PINS[f"{a} {date}"], f"{a} {date} changed")
            result[a].append(raw)
    return result


def build(frame, archive, official=False):
    omb = archive.download(archive.OMB)
    require(digest(omb) == archive.PINS["OMB"][1], "Federal file changed")
    standard = archive.download(
        archive.OMB.split("/Data/")[0] + "/Validation/data_standardization_report.md"
    )
    require(
        digest(standard) == STANDARD and EDITION in archive.OMB,
        "Unexpected standardization",
    )
    for label in [v for v in AGENCY_LABEL if v.startswith("b)")]:
        require(
            f"| is_high_impact | {label} |".encode() in standard, "Recoding missing"
        )
    rows = dict(
        enumerate(csv.DictReader(io.StringIO(omb.decode("utf-8-sig"), newline="")), 1)
    )
    require(
        len(rows) == 3611
        and sum(r["is_high_impact"] == "" for r in rows.values()) == 426,
        "Federal cohort",
    )
    url = f"https://codeload.github.com/madialder/2025-federal-AI-use-case-inventory-log/zip/{archive.REV}"
    with ZipFile(io.BytesIO(archive.download(url))) as z:
        versions = releases(z)
    panel = []
    for agency in SCOPE:
        left = {}
        for i, r in frame.items():
            if r["agency"] != agency:
                continue
            src = rows[i]
            require(
                src["agency"] == agency
                and src["id"].strip() == r["source_ref"]
                and src["use_case_name"].strip() == r["title"]
                and src["is_high_impact"] == r["current_classification"],
                "Frame mapping",
            )
            left[i] = (*tuple(src[k] for k in FIELDS), OMB_LABEL[src["is_high_impact"]])

        pre, post = [
            cases(archive.sheet(blob, literal=True), agency)
            for blob in versions[agency]
        ]
        if official:
            url, sha = OFFICIAL[agency]
            data = archive.download(url)
            require(digest(data) == sha, f"{agency} official file changed")
            require(
                cases(archive.sheet(data, literal=True), agency) == post,
                "Agency projection",
            )
        baseline = link(left, pre, "stable")
        require(
            len(baseline) == len(left)
            and all(left[i][-1] == pre[j][-1] for i, j in baseline.items()),
            "Control failure",
        )
        matches = {rule: link(left, post, rule) for rule in POLICIES}
        for i, orig in left.items():
            j = matches["stable"].get(i)
            row = dict(
                omb=i,
                before=baseline[i],
                after=j or "",
                old=orig[-1],
                new=post[j][-1] if j else "",
            )
            for rule in POLICIES:
                k = matches[rule].get(i)
                # ID is withheld from both text-only joins. Check it after the match.
                if k:
                    require(
                        norm(post[k][0]) == norm(orig[0]) and k == j,
                        "Unconfirmed text link",
                    )
                row[rule] = int(k is not None)
            panel.append(row)
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(panel, key=lambda r: r["omb"]))
    return buf.getvalue().encode()


def panel(raw, frame):
    require(
        digest(raw)
        == "550a352dbea9b4404875446ec5b61a3d6b2353a44dc4f8ebf0919679dfdfa4d7",
        "Ledger changed",
    )
    rows = list(csv.DictReader(io.StringIO(raw.decode())))
    records = {int(v["omb"]): v for v in rows}
    require(
        len(records) == len(rows) == 674
        and set(records) == {i for i, r in frame.items() if r["agency"] in SCOPE},
        "Selection changed",
    )
    for i, r in records.items():
        require(
            OMB_LABEL[frame[i]["current_classification"]] == r["old"]
            and (r["new"] in ("H", "N", "P"))
            == bool(r["after"])
            == (r["stable"] == "1"),
            "Labels or support invalid",
        )
        require(
            all(r[k] in ("0", "1") and r[k] <= r["stable"] for k in POLICIES),
            "Unconfirmed link",
        )
    for a in SCOPE:
        for period in ("before", "after"):
            linked = [
                r[period]
                for i, r in records.items()
                if frame[i]["agency"] == a and r[period]
            ]
            require(len(linked) == len(set(linked)), "Workbook row reused")
    return records


def changed(rec):
    return (rec["old"] == "H") != (rec["new"] == "H")


def stats(records, rule):
    """Keep every baseline row in the denominator, also for outcome-specific attrition."""
    linked = [r for r in records if r[rule] == "1"]
    lost = len(records) - len(linked)
    flips = sum(changed(r) for r in linked)
    return {
        "eligible": len(records),
        "matched": len(linked),
        "unmatched": lost,
        "baseline_high": sum(r["old"] == "H" for r in records),
        "baseline_high_matched": sum(r["old"] == "H" for r in linked),
        "later_high_matched": sum(r["new"] == "H" for r in linked),
        "three_way_agreement": sum(r["old"] == r["new"] for r in linked),
        "binary_changes": flips,
        "possible_changes": [flips, flips + lost],
    }


def bounds(records, left, right):
    """Binary outcome difference on a shared fixed frame. Unknown common rows cancel."""
    only_left, only_right = left - right, right - left

    def tally(ids, key):
        return sum(records[i][key] == "H" for i in ids)

    old = tally(only_left, "old") - tally(only_right, "old")
    known = tally(only_left, "new") - tally(only_right, "new")
    lo = known - sum(not records[i]["new"] for i in only_right)
    hi = known + sum(not records[i]["new"] for i in only_left)
    return {
        "original": old,
        "later": [lo, hi],
        "changed_in_union": sum(
            bool(records[i]["new"]) and changed(records[i]) for i in left | right
        ),
        "unmatched_in_union": sum(not records[i]["new"] for i in left | right),
    }


def envelopes(items, budget):
    """Conditional hit range at every common completion of the missing labels."""
    # Solve the observed rows once. Store min/max hits among all subsets tied on
    # both objective and number of checks for each remaining integral capacity.
    unit = gcd(*(c for c, _, _ in items)) or 1
    dp = [(0, 0, 0, 0)] * (budget // unit + 1)
    masks = [(0, 0, 0)]
    for cost, gain, hit in items:
        step = cost // unit
        if hit is None:
            masks += [(w + step, g + gain, n + 1) for w, g, n in masks]
            continue
        for t in range(len(dp) - 1, step - 1, -1):
            v, n, lo, hi = dp[t - step]
            option = (v + gain, n + 1, lo + hit, hi + hit)
            best = dp[t]
            if option[:2] > best[:2]:
                dp[t] = option
            elif option[:2] == best[:2]:
                dp[t] = (*best[:2], min(best[2], option[2]), max(best[3], option[3]))
    # Each feasible mask fixes a subset of unresolved rows. Infer its best
    # completion using only objective and check count, before assigning labels.
    eligible = []
    for mask, (w, g, n) in enumerate(masks):
        if w < len(dp):
            v, k, lo, hi = dp[-1 - w]
            eligible.append(((g + v, n + k), mask, lo, hi))
    top = max(a for a, *_ in eligible)
    supports = [(mask, lo, hi) for a, mask, lo, hi in eligible if a == top]
    result = []
    for bits in range(len(masks)):
        low = min(lo + (mask & bits).bit_count() for mask, lo, hi in supports)
        high = max(hi + (mask & bits).bit_count() for mask, lo, hi in supports)
        result.append((low, high))
    return top, result


def replay(root, records, frame):
    """Apply the registered queues to all eligible rows together before inspecting matches."""
    audit = module(root / "product/validation/extension/experiment.py")
    features, delta, _, _, _, _ = audit.design(root)
    pos = {r["key"]: i for i, r in enumerate(features)}
    group = {pos[frame[k]["key"]]: k for k in records}
    require(len(group) == len(records), "Feature mapping")
    output = {}
    for schedule, times in audit.COSTS.items():
        costs = {
            i: times[("unmatched", "linked", "ambiguous").index(features[i]["link"])]
            for i in group
        }
        chosen, extrema = {}, {}
        for rule in ("Score", "Influence"):
            picks = audit.select(list(group), features, delta, costs, rule)
            chosen[rule] = {group[i] for i in picks}
            gain = {
                i: int(features[i]["score"])
                if rule == "Score"
                else round(abs(delta[i]) * 10**12)
                for i in group
            }
            items = [
                (
                    costs[i],
                    gain[i],
                    int(records[k]["new"] == "H") if records[k]["new"] else None,
                )
                for i, k in group.items()
            ]
            best, extrema[rule] = envelopes(items, audit.BUDGET)
            require(
                best == (sum(gain[i] for i in picks), len(picks)), "Optimality mismatch"
            )
        score, influence = chosen["Score"], chosen["Influence"]
        # Both rules must share the very same assignment to all unresolved cases.
        ranges = [
            (a[0] - b[1], a[1] - b[0])
            for a, b in zip(extrema["Score"], extrema["Influence"], strict=True)
        ]
        output[schedule] = {
            "score": len(score),
            "influence": len(influence),
            "score_minus_influence": bounds(records, score, influence),
            "shared_label_assignments": len(ranges),
            "all_optimal_later": [min(a for a, b in ranges), max(b for a, b in ranges)],
            "assignments_allowing_either_leader": sum(a < 0 < b for a, b in ranges),
        }
    return output


def summary(root, frame, raw):
    data = panel(raw, frame)
    strata = {}
    for name in ("agency", "link", "score"):
        strata[name] = {}
        for value in sorted({frame[k][name] for k in data}):
            rows = [r for k, r in data.items() if frame[k][name] == value]
            strata[name][value] = stats(rows, "stable")
    return {
        "frame": len(frame),
        "known": sum(r["declared_high"] != "unknown" for r in frame.values()),
        "pending_unchanged": sum(
            r["declared_high"] == "unknown" for r in frame.values()
        ),
        "controls_matched_and_agree": len(data),
        "later": {k: stats(list(data.values()), k) for k in POLICIES},
        "strata": strata,
        "flips": [
            {"agency": frame[i]["agency"], "source_id": frame[i]["source_ref"], **r}
            for i, r in data.items()
            if r["new"] and changed(r)
        ],
        "clocks": replay(root, data, frame),
        "ledger_sha256": digest(raw),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[4])
    parser.add_argument(
        "--refresh", action="store_true", help="Rebuild from pinned OMB and archive"
    )
    parser.add_argument(
        "--official", action="store_true", help="Also check live agency workbooks"
    )
    args = parser.parse_args()
    root = args.root.resolve()
    src = (root / "public/research/federal-oversight/frame.csv.gz").read_bytes()
    require(digest(src) == FRAME, "Unknown policy frame")
    frame = {
        int(r["current_record"]): r
        for r in csv.DictReader(io.StringIO(gzip.decompress(src).decode()))
    }
    require(len(frame) == 3586, "Non-unique frame")
    raw = LEDGER.read_bytes()
    if args.refresh or args.official:
        archive = module(
            root / "product/validation/extension/source_audit/archive/archive.py"
        )
        require(raw == build(frame, archive, args.official), "Linkage discrepancy")
    result = summary(root, frame, raw)
    require(result == json.loads(REPORT.read_text()), "Summary differs")
    print(result["later"]["stable"])


if __name__ == "__main__":
    main()
