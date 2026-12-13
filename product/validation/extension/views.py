"""Generate the public comparison module directly from the verified results."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(data):
    core = {k: v for k, v in data.items() if k not in ("details", "rows")}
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
        "With eight hours to review, the queue that finds more declarations can leave a wider range of possible outcomes.",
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
    module = build(json.loads(src.read_text(encoding="utf-8")))
    text = (
        "// Generated from product/validation/extension/results.json by views.py.\nexport default "
        + json.dumps(module, ensure_ascii=False, indent=2, allow_nan=False)
        + ";\n"
    )
    js = a.public / "extension.js"
    raw = a.public / "extension.json"
    if a.check:
        if (
            js.read_text(encoding="utf-8") != text
            or raw.read_bytes() != src.read_bytes()
        ):
            raise SystemExit("The public views or the machine-readable results changed")
    else:
        js.write_text(text, encoding="utf-8")
        raw.write_bytes(src.read_bytes())
    print(
        len(module["views"]),
        "public views checked" if a.check else "public views generated",
    )


if __name__ == "__main__":
    main()
