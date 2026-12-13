// Generated from product/validation/extension/results.json by views.py.
export default {
  "title": "What changes when reviews have the same time budget?",
  "answer": "When matched records take twice as long, score finds 8.25 high-impact declarations per shift versus 4.00 for influence. Influence leaves less uncertainty in policy comparisons (10.34 versus 13.34 expected cases).",
  "metric": "Mean high-impact declarations per modeled 8-hour shift",
  "unit": "",
  "digits": 2,
  "method": "We split 3,158 known cases into four groups of eight agencies with no overlap. Each queue optimizes a 480-minute budget. Flat gives every check 10 minutes. Compare doubles the time for linked records. Search doubles it for unmatched ones. Both variable schedules give ambiguous links 24 minutes.",
  "boundary": "Minutes are assumptions. We froze six selections for 426 unresolved records. No later row-level labels were verified, so the pending groups have no score.",
  "source": "OMB 2024 and 2025 federal AI use case inventories",
  "sourceUrl": "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory",
  "key": "claim",
  "tag": "32 agencies",
  "teaser": "With eight hours to review, the queue that finds more declarations can leave a wider range of possible outcomes.",
  "action": "Compare shifts",
  "filter": "Measure",
  "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension",
  "views": [
    {
      "name": "Declarations found",
      "note": "Each estimate averages four disjoint groups of agencies. Times are scenarios. The 426 unresolved declarations stay outside the labeled sample.",
      "rows": [
        [
          "Flat / influence",
          3.5,
          "48.00 checks. Remaining width 10.34 cases."
        ],
        [
          "Flat / score",
          8.5,
          "48.00 checks. Remaining width 10.54 cases."
        ],
        [
          "Compare / influence",
          4.0,
          "47.75 checks. Remaining width 10.34 cases."
        ],
        [
          "Compare / score",
          8.25,
          "39.00 checks. Remaining width 13.34 cases."
        ],
        [
          "Search / influence",
          9.75,
          "60.00 checks. Remaining width 10.18 cases."
        ],
        [
          "Search / score",
          11.0,
          "60.00 checks. Remaining width 10.37 cases."
        ]
      ],
      "metric": "Mean high-impact declarations per modeled 8-hour shift",
      "unit": "",
      "digits": 2
    },
    {
      "name": "Remaining uncertainty",
      "note": "Each policy receives 480 simulated minutes per group. A narrower range of possible differences makes the comparison more informative.",
      "rows": [
        [
          "Flat / influence",
          10.337659,
          "Group range 10.10 to 10.55. Found 3.50 high-impact cases per shift."
        ],
        [
          "Flat / score",
          10.536732,
          "Group range 10.41 to 10.79. Found 8.50 high-impact cases per shift."
        ],
        [
          "Compare / influence",
          10.344012,
          "Group range 10.22 to 10.58. Found 4.00 high-impact cases per shift."
        ],
        [
          "Compare / score",
          13.340458,
          "Group range 10.52 to 18.44. Found 8.25 high-impact cases per shift."
        ],
        [
          "Search / influence",
          10.179867,
          "Group range 9.97 to 10.38. Found 9.75 high-impact cases per shift."
        ],
        [
          "Search / score",
          10.370486,
          "Group range 10.24 to 10.62. Found 11.00 high-impact cases per shift."
        ]
      ],
      "metric": "Width of comparison (expected cases)",
      "unit": "",
      "digits": 2
    },
    {
      "name": "Records checked",
      "note": "Each policy receives 480 simulated minutes per group. A narrower range of possible differences makes the comparison more informative.",
      "rows": [
        [
          "Flat / influence",
          48.0,
          "Group range 48.00 to 48.00. Found 3.50 high-impact cases per shift."
        ],
        [
          "Flat / score",
          48.0,
          "Group range 48.00 to 48.00. Found 8.50 high-impact cases per shift."
        ],
        [
          "Compare / influence",
          47.75,
          "Group range 40.00 to 54.00. Found 4.00 high-impact cases per shift."
        ],
        [
          "Compare / score",
          39.0,
          "Group range 30.00 to 51.00. Found 8.25 high-impact cases per shift."
        ],
        [
          "Search / influence",
          60.0,
          "Group range 60.00 to 60.00. Found 9.75 high-impact cases per shift."
        ],
        [
          "Search / score",
          60.0,
          "Group range 60.00 to 60.00. Found 11.00 high-impact cases per shift."
        ]
      ],
      "metric": "Mean reviews per eight-hour shift",
      "unit": "",
      "digits": 2
    }
  ]
};
