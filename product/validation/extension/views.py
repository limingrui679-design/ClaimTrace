"""Generate the public comparison module directly from the verified results."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(data):
    core = {
        k: v
        for k, v in data.items()
        if k not in ("details", "rows", "robustness", "timed", "archive", "revisions", "support")
    }
    d = data["details"]
    views = []

    def add(title, caption, rows=None, metric=None, unit=None, digits=None):
        active = rows if rows is not None else data["rows"]
        if len({r[0] for r in active}) != len(active) or len(active) < 2:
            raise ValueError(title)
        for r in active:
            if len(r) == 4 and not r[3][0] <= r[1] <= r[3][1]:
                raise ValueError(r)
        views.append(
            {
                "name": title,
                "note": caption,
                "rows": active,
                "metric": metric or data["metric"],
                "unit": data["unit"] if unit is None else unit,
                "digits": data["digits"] if digits is None else digits,
            }
        )

    tag, teaser, button = (
        "32 agencies",
        "Compare two review queues, check later agency revisions or try a separate study with recorded review times.",
        "Compare shifts",
    )
    add(
        "Declarations found",
        "Each estimate averages four disjoint groups of agencies. Times are scenarios. The 426 unresolved declarations stay outside the labeled sample.",
    )
    for field, title, metric in [
        ("width", "Remaining uncertainty", "Width of comparison (expected cases)"),
        ("checked", "Records checked", "Mean reviews per eight-hour shift"),
    ]:
        vals = []
        for profile, policies in d["disjoint"].items():
            for policy, v in policies.items():
                by = [x[field] for x in v["folds"]]
                vals.append(
                    [
                        profile + " / " + policy.lower(),
                        v[field],
                        f"Group range {min(by):.2f} to {max(by):.2f}. Found {v['found']:.2f} high-impact cases per shift.",
                    ]
                )
        add(
            title,
            "Each policy receives 480 simulated minutes per group. A narrower range of possible differences makes the comparison more informative.",
            vals,
            metric,
            "",
            2,
        )

    profiles = data["robustness"]["profiles"]
    tied = []
    pending = []
    for k, p in profiles.items():
        for rule, entry in p["observed_groups"].items():
            lo, hi = entry["minimum"], entry["maximum"]
            tied.append(
                [
                    f"{k} / {rule.lower()}",
                    round(entry["uniform_mean"], 2),
                    f"Original {entry['original']:.2f}. Equally optimal queues span {lo:.2f} to {hi:.2f}.",
                    [lo, hi],
                ]
            )
        queue = p["pending"]
        lo, hi = queue["margin"]
        pending.append(
            [
                k,
                queue["distinct"],
                (
                    f"{hi} score only, {-lo} influence only. {queue['overlap']} shared. "
                    f"The score advantage could range from {lo} to +{hi} cases."
                ),
            ]
        )
    add(
        "Tied queues",
        "Each point averages all equally optimal selections within each group, then gives each group equal weight. Whiskers span the exact extremes. They show how much a tie can matter.",
        tied,
        "Mean high-impact declarations per shift",
        "",
        2,
    )
    views[-1]["rangeName"] = "all tied optima"
    shares = profiles["Search"]["independent_uniform_ties"]
    add(
        "Search outcomes",
        "Give each eligible tied queue equal weight. Pair queues independently for each rule and group. These shares count outcomes over the four groups combined. They describe the observed records under Search costs.",
        [
            [label, round(100 * shares[k]["share"], 2), hint]
            for label, k, hint in [
                ("Score ahead", "score", "Score finds more high-impact declarations."),
                ("Level", "tie", "Both rules find the same number."),
                (
                    "Influence ahead",
                    "influence",
                    "Influence finds more high-impact declarations.",
                ),
            ]
        ],
        "Share of queue pairs under Search costs",
        "%",
        2,
    )
    add(
        "Unresolved cases",
        "Among 426 missing declarations, only rows selected by one rule alone can change the difference in discoveries. The bounds allow any binary classification. No missing case is scored.",
        pending,
        "Records chosen by exactly one queue",
        "",
        0,
    )
    # The external panel has its own task, labels, unit and clock.
    timed = data["timed"]
    hour = timed["results"]["all"]["60"]["means"]
    strict = timed["results"]["single"]["60"]["means"]
    labels = {
        "score": "Score first",
        "influence": "Influence first",
        "split_vote": "Split votes",
        "shuffle": "Random order",
    }
    context = {
        "title": "What can a second reader flag in one hour?",
        "tag": "60 statements · CIKM 2020",
        "answer": (
            f"Score first finds {hour['score']['hits']:.2f} expert-confirmed low ratings per hour. "
            f"Influence first finds {hour['influence']['hits']:.2f}, but reaches a larger share of the statements’ weight in the policy comparison."
        ),
        "source": "Roitero et al. · CIKM 2020 · doi:10.1145/3340531.3412048",
        "sourceUrl": timed["research"],
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/timed",
        "method": "Four readers screen each statement. A different reader supplies a rating and recorded time. In each of 2,000 replays all queues use the same held-out records. The first unfinished check stops the queue.",
        "boundary": "The experiment reuses 60 fact-checking statements and 100 readers. The clock measures page time after screening. Federal review costs and missing declarations remain unknown.",
    }
    for title, note, table, field, metric, unit in [
        (
            "Timed flags",
            "A hit requires both a held-out reader and the expert to rate a statement 0–2 on a 0–5 truthfulness scale. Score prioritizes low votes. Split votes prioritizes ties.",
            hour,
            "hits",
            "Mean confirmed flags in 60 minutes",
            "",
        ),
        (
            "Policy weight",
            "Compare taking the top 12 with taking six leaders plus six random draws from the rest. Influence ranks the absolute difference in selection chances. Reaching a statement does not settle its label.",
            hour,
            "mass_pct",
            "Share of total policy weight reached in 60 minutes",
            "%",
        ),
        (
            "Single visits",
            "Restrict the timing pool from 598 to 502 judgments with one visit and consistent timestamps. Keep the same screening votes and tie order.",
            strict,
            "hits",
            "Mean confirmed flags in 60 minutes",
            "",
        ),
    ]:
        rows = [
            [
                label,
                table[k][field],
                f"{v['completed']:.2f} reviews completed on average, {v['hits']:.2f} confirmed flags and {v['false_flags']:.2f} false alarms.",
            ]
            for k, label in labels.items()
            for v in (table[k],)
        ]
        add(title, note, rows, metric, unit, 2)
        views[-1]["context"] = context
    archive = data["archive"]
    clocks = archive["fixed_queue_sensitivity"]
    archive_context = {
        "title": "Can the archive settle the ranking?",
        "tag": "Education · 55 provisional matches",
        "answer": (
            "Neither queue has a guaranteed lead. Under equal review times, "
            "the difference in high-impact cases found ranges from −37 to +37. "
            "Accepting all 55 archived negatives narrows it to −7 through +37."
        ),
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/archive",
        "method": (
            "Keep both queues fixed. Match Education records by office, title and description. "
            "Fifty match literally and five after normalizing spaces. The two archived copies count as one source. "
            "Each range spans possible counts for score minus influence. Negative differences favor influence."
        ),
        "boundary": (
            "OMB still has 426 blanks. Accepting the matches would leave 371. The archived Commerce file matches "
            "223 cases but omits the classification. These ranges describe missing labels, not sampling error."
        ),
    }
    for title, note, budgets in [
        (
            "Archive bounds",
            "Compare the original range with the range if all 55 provisional matches hold. "
            "Shorter bars indicate less uncertainty. Change the reference to compare widths.",
            [("Original", "55"), ("Archive", "0")],
        ),
        (
            "Label errors",
            "Allow up to five matched negatives to be wrong, then up to ten. With five errors, "
            "Compare and Search already return to their full original ranges.",
            [("Up to 5", "5"), ("Up to 10", "10")],
        ),
    ]:
        chart = []
        for clock, result in clocks.items():
            for label, budget in budgets:
                lower, upper = result["max_error_bounds"][budget]
                chart.append([
                    f"{clock} · {label}", upper - lower,
                    f"Score minus influence ranges from {lower:+d} to {upper:+d} cases. Both queues can lead.",
                ])
        add(title, note, chart, "Width of possible differences in cases found", "", 0)
        views[-1]["context"] = archive_context
    panel = data["revisions"]
    linked = panel["later"]["stable"]
    context = {
        "tag": "DHS · EPA · NASA",
        "title": "Which records changed after publication?",
        "answer": (
            f"Of {linked['eligible']} published cases, {linked['matched']} had a unique match in a later agency file. "
            f"{linked['binary_changes']} changed high-impact status, all at Homeland Security. "
            f"{linked['unmatched']} outcomes remain unresolved."
        ),
        "source": "DHS 2025 revision · workbook",
        "sourceUrl": "https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/revisions",
        "method": (
            "Start with 674 known declarations in three agencies with later files in the archive. "
            "Within each agency, match ID, title and office after normalizing spaces. "
            "Require uniqueness on both sides before comparing classifications."
        ),
        "boundary": (
            "These are revised declarations for the same reporting year. The three agencies are a selected group. "
            "The separate 426 blank declarations still have no official follow-up here."
        ),
    }
    chart = []
    for key, name in [("literal", "All five fields"), ("education", "Text without ID"),
                      ("title", "Title alone"), ("stable", "ID, title, office")]:
        r = panel["later"][key]
        chart.append([name, r["matched"],
                      f"{r['binary_changes']} status changes observed. {r['unmatched']} cases remain unresolved."])
    add("Agency revisions", "The five-field match misses a case whose description changed. "
        "Matching ID, title and office recovers it. Only unique matches count.", chart,
        "Records matched across releases", "", 0)
    views[-1]["context"] = context
    for ties in (False, True):
        chart = []
        for clock, trial in panel["clocks"].items():
            selected = trial["score_minus_influence"]
            lo, hi = trial["all_optimal_later"] if ties else selected["later"]
            detail = (
                f"Either rule can lead in {trial['assignments_allowing_either_leader']} of "
                f"{trial['shared_label_assignments']} possible completions."
                if ties else f"Original score lead: {selected['original']}. Both rules keep their initial selections."
            )
            for label, value in (("Min", lo), ("Max", hi)):
                chart.append([f"{clock} · {label}", value, f"From {lo:+d} to {hi:+d} cases. {detail}"])
        title = "All optimal queues" if ties else "Fixed queues"
        add(title, "Read each pair as the smallest and largest possible lead for score. "
            "Negative values favor influence. Endpoints are possibilities, not probabilities.",
            chart, "High-impact cases found by score minus influence", "", 0)
        views[-1]["context"] = {
            **context,
            "title": "Can a different tie choice reverse the lead?" if ties
                     else "Does the original lead survive revisions?",
            "answer": ("Yes. Each cost schedule admits a tie choice and missing labels that put influence ahead. "
                       "The same inputs can favor score." if ties else
                       "Yes for the original queue order. Even the lowest lead stays positive in all three schedules. "
                       "Choose All optimal queues to see what happens when ties change."),
            "method": "Give each rule 480 modeled minutes across the same 674 cases. "
                      "Use each assignment of the nine missing statuses for both rules. " +
                      ("Keep all queues tied on objective and check count." if ties else
                       "Keep the original stable-key tie rule throughout."),
            "boundary": "Flat assumes equal costs. Compare charges more for linked records. Search charges more for unmatched records. "
                        "Bounds describe the revised three-agency panel only. The 426 original blanks remain open.",
        }
    # Keep the original 14 deep links stable. The reference for a range compares widths.
    support = data["support"]
    strata = support["strata"]
    code = context["code"].rsplit("/", 1)[0] + "/support"
    totals = {key: sum(v[key] for v in strata.values()) for key in ("education", "controls")}
    checks = len(support["repeat_office_checks"])
    repeated = {key: n - strata["unique_title"][key] for key, n in totals.items()}
    chart = []
    for tier, label in [
        ("unique_title", "unique title"),
        ("repeat_title", "other offices"),
        ("repeat_office", "same office"),
    ]:
        for key, name in [("education", "ED"), ("controls", "Panel")]:
            n = strata[tier][key]
            hint = f"{n} of {totals[key]} " + ("Education" if key == "education" else "revision panel") + " matches."
            chart.append([f"{name} · {label}", round(100 * n / totals[key], 1), hint])
    add(
        "Repeated titles",
        "ED is the Department of Education. The panel covers later files from DHS, EPA and NASA. "
        "Each record appears once. Same office means both title and office repeat.",
        chart,
        "Share of matches within each group",
        "%",
        1,
    )
    views[-1]["context"] = {
        "title": "Do the checks cover repeated titles?",
        "tag": "Education and the revision panel",
        "answer": (
            f"Titles repeat for {repeated['education']} of {totals['education']} Education matches, "
            f"but only {repeated['controls']} of {totals['controls']} revision matches. "
            f"Education has {strata['repeat_office']['education']} matches that also repeat within one office. The panel has none."
        ),
        "method": "We grouped federal records by agency, title and office. We matched them to a second file by title, office and benefits, then checked IDs where available.",
        "boundary": (
            f"Two pairs from SBA and PBGC supplied {checks} additional same-office checks. "
            "All four IDs agreed. These pairs show the rule can distinguish repeated titles in source copies. "
            "The 426 federal blanks stay open."
        ),
        "source": "2025 federal inventory · OMB",
        "sourceUrl": data["sourceUrl"],
        "code": code,
    }
    views[-1]["filings"] = [
        ["SBA workbook", support["sources"]["SBA"]["url"]],
        ["PBGC records", support["sources"]["PBGC"]["url"]],
    ]

    allowances = [
        ("none", "None", 0),
        ("unique_title_only", "Unique titles", strata["unique_title"]["education"]),
        ("without_repeat_office", "Distinct offices", totals["education"] - strata["repeat_office"]["education"]),
        ("all_matched", "All matches", totals["education"]),
    ]
    for clock, explanation in [
        ("Flat", "Each check takes ten modeled minutes."),
        ("Compare", "Checks with historical matches take twice as long as unmatched checks."),
        ("Search", "Unmatched checks take twice as long as checks with historical matches."),
    ]:
        chart, endpoints = [], []
        for key, label, n in allowances:
            lo, hi = support["bounds"][key][clock]
            if lo > 0 or hi < 0:
                raise ValueError("Recheck the direction of the lead")
            endpoints.append([lo, hi])
            chart.append([
                f"{label} ({n})", hi - lo,
                f"Range {lo:+d} to {hi:+d} cases. Width {hi - lo}.",
            ])
        lo, hi = endpoints[-1]
        all_but_repeats = endpoints[-2][0]
        if all_but_repeats != lo:
            answer = (
                f"Accepting all {totals['education']} archived matches gives a range of −{-lo} to +{hi} cases. "
                f"Leaving the {strata['repeat_office']['education']} same-office repeats open moves the lower bound to "
                f"−{-all_but_repeats}. Either queue can lead."
            )
        else:
            answer = (
                f"The range stays at −{-lo} to +{hi} cases whether we accept only unique titles "
                "or all 55 matches. The repeated titles make no difference under this schedule."
            )
        add(
            "Match rules · " + clock,
            "Negative values favor influence. Positive values favor score. "
            "The distinct offices rule accepts a title only when it occurs once in that office.",
            chart, "Possible lead for score over influence in cases", "", 0,
        )
        views[-1]["endpoints"] = endpoints
        views[-1]["context"] = {
            "title": "How much do repeated titles matter?",
            "tag": "Education matches · " + clock,
            "answer": answer,
            "source": archive_context["source"],
            "sourceUrl": archive_context["sourceUrl"],
            "code": code,
            "method": explanation + " Hold both queues fixed. Count each accepted match as a negative declaration. Give every remaining blank either outcome. The numbers in parentheses count accepted matches.",
            "boundary": "All 77 entries in each archived copy are negative. The uncertainty concerns which federal cases the archive covers. Times are assumptions. These ranges show possible outcomes.",
        }

    core["answer"] = (
        f"With linked checks taking twice as long, score finds {d['disjoint']['Compare']['Score']['found']:.2f} high-impact cases per shift and influence finds {d['disjoint']['Compare']['Influence']['found']:.2f} in the original queues. "
        f"When unmatched checks take twice as long, influence wins {shares['influence']['share']:.1%} of comparisons across equally optimal queue pairs."
    )
    core.update(
        {
            "key": "claim",
            "tag": tag,
            "teaser": teaser,
            "action": button,
            "filter": "Measure",
            "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension",
            "views": views,
        }
    )
    return core


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--public", type=Path, default=(HERE / "../../../public").resolve()
    )
    a = parser.parse_args()
    src = HERE / "results.json"
    data = json.loads(src.read_bytes())
    data["robustness"] = json.loads((HERE / "robustness.json").read_bytes())
    data["timed"] = json.loads((HERE / "timed" / "results.json").read_bytes())
    data["archive"] = json.loads(
        (HERE / "source_audit" / "archive" / "summary.json").read_bytes()
    )
    data["revisions"] = json.loads(
        (HERE / "source_audit" / "revisions" / "summary.json").read_bytes()
    )
    data["support"] = json.loads(
        (HERE / "source_audit" / "support" / "support.json").read_bytes()
    )
    module = build(data)
    data["answer"] = module["answer"]
    public_data = (
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()
    text = (
        "// Generated from study, robustness and timed results by views.py.\nexport default "
        + json.dumps(module, ensure_ascii=False, indent=2, allow_nan=False)
        + ";\n"
    )
    js = a.public / "extension.js"
    raw = a.public / "extension.json"
    if a.check:
        if js.read_text(encoding="utf-8") != text or raw.read_bytes() != public_data:
            raise SystemExit("The public views or the machine-readable results changed")
    else:
        js.write_text(text, encoding="utf-8")
        raw.write_bytes(public_data)
    print(
        len(module["views"]),
        "public views checked" if a.check else "public views generated",
    )


if __name__ == "__main__":
    main()
