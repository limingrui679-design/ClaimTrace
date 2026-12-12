"""Translate checked study outputs into public comparison views."""

import json
import math
import sys
from pathlib import Path


def row(name, val, note, ci=None):
    return [name, val, *(ci or [None, None]), note]


def chart(
    label,
    axis,
    unit,
    note,
    question,
    read,
    rows,
    goal=0,
    step=0.1,
    precision=2,
    lower=False,
):
    assert rows and len({r[0] for r in rows}) == len(rows)
    assert all(math.isfinite(r[1]) and (r[2] is None or r[3] >= r[2]) for r in rows)
    return dict(
        id=label.lower().replace(" ", "-"),
        label=label,
        axis=axis,
        unit=unit,
        note=note,
        question=question,
        read=read,
        rows=rows,
        goal=goal,
        step=step,
        precision=precision,
        direction="le" if lower else "ge",
    )


def story(tag, title, lead, source, method, scope, views):
    return dict(
        tag=tag,
        title=title,
        lead=lead,
        source=source,
        method=method,
        scope=scope,
        views=views,
    )


def build(x):
    assert x["unsupported_records"] == 425
    rule = {"influence": "Influence", "score": "Original score", "uniform": "Random"}

    def group(metric, design="agency_cluster", n=50):
        return [
            row(
                rule[t["rule"]],
                t[metric],
                f"{t['review_agencies']:.1f} agencies reached on average · {t['found_yes']:.2f} positive declarations",
            )
            for t in x["rows"]
            if t["mask"] == design and t["checks"] == n
        ]

    return story(
        "Federal AI inventory · Masked declarations",
        "What should a review queue optimize?",
        "With 50 checks, the influence rule leaves the narrowest interval in the agency stress test. The original score uncovers more high-impact declarations. The two goals lead to different queues.",
        "US federal AI inventory · 3,160 known declarations · 200 masks per design",
        "Hide 426 known labels in each repetition. Compare the same three rules at equal budgets. Influence measures how strongly a label can change the contrast between two oversight policies. Restore the hidden labels only to evaluate the decisions.",
        "Of 426 genuinely unknown labels, 425 are at eight agencies with no declared outcomes. The masking test measures performance where truth is available. The actual unknown labels remain unknown.",
        [
            chart(
                "Uncertainty",
                "Mean residual interval width",
                "expected cases",
                "Agency-clustered masks · 50 checks. Smaller widths give a tighter policy comparison.",
                "What does the extra precision buy?",
                "Influence targets cases able to change the comparison. A narrower interval can be useful even if the reviewed cases include fewer high-impact declarations.",
                group("remaining_width"),
                5.5,
                0.1,
                3,
                True,
            ),
            chart(
                "Discoveries",
                "Mean high-impact declarations found",
                "positive declarations",
                "Same agency masks and 50 checks. Here, higher counts are better.",
                "Would the same queue find more cases?",
                "Under an objective of finding declared high-impact cases, the original score wins on average. The ranking changes with the objective.",
                group("found_yes"),
                7,
                0.5,
                3,
            ),
            chart(
                "Clustered labels",
                "Mean absolute estimation error",
                "expected cases",
                "Agency-clustered masks. Estimate the unresolved contrast using the unmasked rate.",
                "Does precision translate into accuracy?",
                "Influence beats random review on this error in only 107 of 200 clustered masks. An interval and a point estimate answer different questions.",
                group("prior_mae"),
                0.8,
                0.05,
                3,
                True,
            ),
            chart(
                "Random labels",
                "Mean absolute estimation error",
                "expected cases",
                "Uniform masks with 50 checks. Compare with the clustered-label view.",
                "What if missing records are scattered?",
                "Influence beats random review in 191 of 200 uniformly masked repetitions. Concentrated missingness makes this result much less transferable.",
                group("prior_mae", "uniform"),
                0.1,
                0.02,
                3,
                True,
            ),
        ],
    )


HERE = Path(__file__).resolve().parent
MODEL = {
    "name": "ClaimTrace",
    "key": "claim",
    "ink": "#005561",
    "pale": "#e4f3f1",
    "bg": "#0d2d40",
    "accent": "#67e2d0",
    "headline": "What should 50 checks find?",
    "context": "US federal AI inventory  /  masked labels",
    "cap": "Mean discoveries under agency masking",
    "nav": "Masking test",
    "repo": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation",
}


def payload():
    base = json.loads((HERE / "results.json").read_text())
    return dict(**MODEL, **build(base))


if __name__ == "__main__":
    data = payload()
    out = HERE / "evidence.json"
    if "--check" in sys.argv:
        if data != json.loads(out.read_text()):
            raise SystemExit("Public view differs from the study")
    else:
        out.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    print(data["key"], len(data["views"]), "comparisons")
