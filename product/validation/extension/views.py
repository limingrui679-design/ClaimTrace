"""Generate the public comparison module directly from the verified results."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(data):
    core = {k: v for k, v in data.items() if k not in ("details", "rows", "robustness")}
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
        "Does one review queue always find more high-impact cases? Change the time costs or see what happens when records tie.",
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
    module = build(data)
    data["answer"] = module["answer"]
    public_data = (
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()
    text = (
        "// Generated from results.json and robustness.json by views.py.\nexport default "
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
