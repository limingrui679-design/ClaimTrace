// Generated from results.json and robustness.json by views.py.
export default {
  "title": "What changes when reviews have the same time budget?",
  "answer": "With linked checks taking twice as long, score finds 8.25 high-impact cases per shift and influence finds 4.00 in the original queues. When unmatched checks take twice as long, influence wins 20.2% of comparisons across equally optimal queue pairs.",
  "metric": "Mean high-impact declarations per modeled 8-hour shift",
  "unit": "",
  "digits": 2,
  "method": "We split 3,158 known cases into four groups of eight agencies with no overlap. Each queue optimizes a 480-minute budget. Flat gives every check 10 minutes. Compare doubles the time for linked records. Search doubles it for unmatched ones. Both variable schedules give ambiguous links 24 minutes.",
  "boundary": "Minutes are assumptions. We froze six selections for 426 unresolved records. No later row-level labels were verified, so the pending groups have no score.",
  "source": "OMB 2024 and 2025 federal AI use case inventories",
  "sourceUrl": "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory",
  "key": "claim",
  "tag": "32 agencies",
  "teaser": "Does one review queue always find more high-impact cases? Change the time costs or see what happens when records tie.",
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
    },
    {
      "name": "Tied queues",
      "note": "Each point averages all equally optimal selections within each group, then gives each group equal weight. Whiskers span the exact extremes. They show how much a tie can matter.",
      "rows": [
        [
          "Flat / influence",
          4.42,
          "Original 3.50. Equally optimal queues span 3.00 to 15.75.",
          [
            3.0,
            15.75
          ]
        ],
        [
          "Flat / score",
          8.79,
          "Original 8.50. Equally optimal queues span 7.75 to 11.25.",
          [
            7.75,
            11.25
          ]
        ],
        [
          "Compare / influence",
          4.69,
          "Original 4.00. Equally optimal queues span 3.00 to 13.25.",
          [
            3.0,
            13.25
          ]
        ],
        [
          "Compare / score",
          9.09,
          "Original 8.25. Equally optimal queues span 5.00 to 18.00.",
          [
            5.0,
            18.0
          ]
        ],
        [
          "Search / influence",
          9.83,
          "Original 9.75. Equally optimal queues span 3.00 to 13.75.",
          [
            3.0,
            13.75
          ]
        ],
        [
          "Search / score",
          10.39,
          "Original 11.00. Equally optimal queues span 8.25 to 14.00.",
          [
            8.25,
            14.0
          ]
        ]
      ],
      "metric": "Mean high-impact declarations per shift",
      "unit": "",
      "digits": 2,
      "rangeName": "all tied optima"
    },
    {
      "name": "Search outcomes",
      "note": "Give each eligible tied queue equal weight. Pair queues independently for each rule and group. These shares count outcomes over the four groups combined. They describe the observed records under Search costs.",
      "rows": [
        [
          "Score ahead",
          70.22,
          "Score finds more high-impact declarations."
        ],
        [
          "Level",
          9.57,
          "Both rules find the same number."
        ],
        [
          "Influence ahead",
          20.21,
          "Influence finds more high-impact declarations."
        ]
      ],
      "metric": "Share of queue pairs under Search costs",
      "unit": "%",
      "digits": 2
    },
    {
      "name": "Unresolved cases",
      "note": "Among 426 missing declarations, only rows selected by one rule alone can change the difference in discoveries. The bounds allow any binary classification. No missing case is scored.",
      "rows": [
        [
          "Flat",
          74,
          "37 score only, 37 influence only. 11 shared. The score advantage could range from -37 to +37 cases."
        ],
        [
          "Compare",
          70,
          "32 score only, 38 influence only. 21 shared. The score advantage could range from -38 to +32 cases."
        ],
        [
          "Search",
          68,
          "24 score only, 44 influence only. 16 shared. The score advantage could range from -44 to +24 cases."
        ]
      ],
      "metric": "Records chosen by exactly one queue",
      "unit": "",
      "digits": 0
    }
  ]
};
