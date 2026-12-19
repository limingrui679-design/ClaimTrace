// Generated from study, robustness and timed results by views.py.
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
  "teaser": "Compare two review queues, check later agency revisions or try a separate study with recorded review times.",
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
    },
    {
      "name": "Timed flags",
      "note": "A hit requires both a held-out reader and the expert to rate a statement 0–2 on a 0–5 truthfulness scale. Score prioritizes low votes. Split votes prioritizes ties.",
      "rows": [
        [
          "Score first",
          10.61,
          "18.38 reviews completed on average, 10.61 confirmed flags and 0.66 false alarms."
        ],
        [
          "Influence first",
          7.6035,
          "17.40 reviews completed on average, 7.60 confirmed flags and 1.07 false alarms."
        ],
        [
          "Split votes",
          5.2415,
          "16.07 reviews completed on average, 5.24 confirmed flags and 1.38 false alarms."
        ],
        [
          "Random order",
          4.693,
          "16.39 reviews completed on average, 4.69 confirmed flags and 1.55 false alarms."
        ]
      ],
      "metric": "Mean confirmed flags in 60 minutes",
      "unit": "",
      "digits": 2,
      "context": {
        "title": "What can a second reader flag in one hour?",
        "tag": "60 statements · CIKM 2020",
        "answer": "Score first finds 10.61 expert-confirmed low ratings per hour. Influence first finds 7.60, but reaches a larger share of the statements’ weight in the policy comparison.",
        "source": "Roitero et al. · CIKM 2020 · doi:10.1145/3340531.3412048",
        "sourceUrl": "https://doi.org/10.1145/3340531.3412048",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/timed",
        "method": "Four readers screen each statement. A different reader supplies a rating and recorded time. In each of 2,000 replays all queues use the same held-out records. The first unfinished check stops the queue.",
        "boundary": "The experiment reuses 60 fact-checking statements and 100 readers. The clock measures page time after screening. Federal review costs and missing declarations remain unknown."
      }
    },
    {
      "name": "Policy weight",
      "note": "Compare taking the top 12 with taking six leaders plus six random draws from the rest. Influence ranks the absolute difference in selection chances. Reaching a statement does not settle its label.",
      "rows": [
        [
          "Score first",
          52.37693,
          "18.38 reviews completed on average, 10.61 confirmed flags and 0.66 false alarms."
        ],
        [
          "Influence first",
          56.35383,
          "17.40 reviews completed on average, 7.60 confirmed flags and 1.07 false alarms."
        ],
        [
          "Split votes",
          22.30212,
          "16.07 reviews completed on average, 5.24 confirmed flags and 1.38 false alarms."
        ],
        [
          "Random order",
          27.53896,
          "16.39 reviews completed on average, 4.69 confirmed flags and 1.55 false alarms."
        ]
      ],
      "metric": "Share of total policy weight reached in 60 minutes",
      "unit": "%",
      "digits": 2,
      "context": {
        "title": "What can a second reader flag in one hour?",
        "tag": "60 statements · CIKM 2020",
        "answer": "Score first finds 10.61 expert-confirmed low ratings per hour. Influence first finds 7.60, but reaches a larger share of the statements’ weight in the policy comparison.",
        "source": "Roitero et al. · CIKM 2020 · doi:10.1145/3340531.3412048",
        "sourceUrl": "https://doi.org/10.1145/3340531.3412048",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/timed",
        "method": "Four readers screen each statement. A different reader supplies a rating and recorded time. In each of 2,000 replays all queues use the same held-out records. The first unfinished check stops the queue.",
        "boundary": "The experiment reuses 60 fact-checking statements and 100 readers. The clock measures page time after screening. Federal review costs and missing declarations remain unknown."
      }
    },
    {
      "name": "Single visits",
      "note": "Restrict the timing pool from 598 to 502 judgments with one visit and consistent timestamps. Keep the same screening votes and tie order.",
      "rows": [
        [
          "Score first",
          11.0815,
          "18.28 reviews completed on average, 11.08 confirmed flags and 0.70 false alarms."
        ],
        [
          "Influence first",
          7.9885,
          "17.29 reviews completed on average, 7.99 confirmed flags and 1.10 false alarms."
        ],
        [
          "Split votes",
          5.584,
          "15.85 reviews completed on average, 5.58 confirmed flags and 1.44 false alarms."
        ],
        [
          "Random order",
          4.875,
          "16.15 reviews completed on average, 4.88 confirmed flags and 1.55 false alarms."
        ]
      ],
      "metric": "Mean confirmed flags in 60 minutes",
      "unit": "",
      "digits": 2,
      "context": {
        "title": "What can a second reader flag in one hour?",
        "tag": "60 statements · CIKM 2020",
        "answer": "Score first finds 10.61 expert-confirmed low ratings per hour. Influence first finds 7.60, but reaches a larger share of the statements’ weight in the policy comparison.",
        "source": "Roitero et al. · CIKM 2020 · doi:10.1145/3340531.3412048",
        "sourceUrl": "https://doi.org/10.1145/3340531.3412048",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/timed",
        "method": "Four readers screen each statement. A different reader supplies a rating and recorded time. In each of 2,000 replays all queues use the same held-out records. The first unfinished check stops the queue.",
        "boundary": "The experiment reuses 60 fact-checking statements and 100 readers. The clock measures page time after screening. Federal review costs and missing declarations remain unknown."
      }
    },
    {
      "name": "Archive bounds",
      "note": "Compare the original range with the range if all 55 provisional matches hold. Shorter bars indicate less uncertainty. Change the reference to compare widths.",
      "rows": [
        [
          "Flat · Original",
          74,
          "Score minus influence ranges from -37 to +37 cases. Both queues can lead."
        ],
        [
          "Flat · Archive",
          44,
          "Score minus influence ranges from -7 to +37 cases. Both queues can lead."
        ],
        [
          "Compare · Original",
          70,
          "Score minus influence ranges from -38 to +32 cases. Both queues can lead."
        ],
        [
          "Compare · Archive",
          68,
          "Score minus influence ranges from -36 to +32 cases. Both queues can lead."
        ],
        [
          "Search · Original",
          68,
          "Score minus influence ranges from -44 to +24 cases. Both queues can lead."
        ],
        [
          "Search · Archive",
          67,
          "Score minus influence ranges from -43 to +24 cases. Both queues can lead."
        ]
      ],
      "metric": "Width of possible differences in cases found",
      "unit": "",
      "digits": 0,
      "context": {
        "title": "Can the archive settle the ranking?",
        "tag": "Education · 55 provisional matches",
        "answer": "Neither queue has a guaranteed lead. Under equal review times, the difference in high-impact cases found ranges from −37 to +37. Accepting all 55 archived negatives narrows it to −7 through +37.",
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/archive",
        "method": "Keep both queues fixed. Match Education records by office, title and description. Fifty match literally and five after normalizing spaces. The two archived copies count as one source. Each range spans possible counts for score minus influence. Negative differences favor influence.",
        "boundary": "OMB still has 426 blanks. Accepting the matches would leave 371. The archived Commerce file matches 223 cases but omits the classification. These ranges describe missing labels, not sampling error."
      }
    },
    {
      "name": "Label errors",
      "note": "Allow up to five matched negatives to be wrong, then up to ten. With five errors, Compare and Search already return to their full original ranges.",
      "rows": [
        [
          "Flat · Up to 5",
          49,
          "Score minus influence ranges from -12 to +37 cases. Both queues can lead."
        ],
        [
          "Flat · Up to 10",
          54,
          "Score minus influence ranges from -17 to +37 cases. Both queues can lead."
        ],
        [
          "Compare · Up to 5",
          70,
          "Score minus influence ranges from -38 to +32 cases. Both queues can lead."
        ],
        [
          "Compare · Up to 10",
          70,
          "Score minus influence ranges from -38 to +32 cases. Both queues can lead."
        ],
        [
          "Search · Up to 5",
          68,
          "Score minus influence ranges from -44 to +24 cases. Both queues can lead."
        ],
        [
          "Search · Up to 10",
          68,
          "Score minus influence ranges from -44 to +24 cases. Both queues can lead."
        ]
      ],
      "metric": "Width of possible differences in cases found",
      "unit": "",
      "digits": 0,
      "context": {
        "title": "Can the archive settle the ranking?",
        "tag": "Education · 55 provisional matches",
        "answer": "Neither queue has a guaranteed lead. Under equal review times, the difference in high-impact cases found ranges from −37 to +37. Accepting all 55 archived negatives narrows it to −7 through +37.",
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/archive",
        "method": "Keep both queues fixed. Match Education records by office, title and description. Fifty match literally and five after normalizing spaces. The two archived copies count as one source. Each range spans possible counts for score minus influence. Negative differences favor influence.",
        "boundary": "OMB still has 426 blanks. Accepting the matches would leave 371. The archived Commerce file matches 223 cases but omits the classification. These ranges describe missing labels, not sampling error."
      }
    },
    {
      "name": "Agency revisions",
      "note": "The five-field match misses a case whose description changed. Matching ID, title and office recovers it. Only unique matches count.",
      "rows": [
        [
          "All five fields",
          386,
          "2 status changes observed. 288 cases remain unresolved."
        ],
        [
          "Text without ID",
          497,
          "2 status changes observed. 177 cases remain unresolved."
        ],
        [
          "Title alone",
          662,
          "3 status changes observed. 12 cases remain unresolved."
        ],
        [
          "ID, title, office",
          665,
          "3 status changes observed. 9 cases remain unresolved."
        ]
      ],
      "metric": "Records matched across releases",
      "unit": "",
      "digits": 0,
      "context": {
        "tag": "DHS · EPA · NASA",
        "title": "Which records changed after publication?",
        "answer": "Of 674 published cases, 665 had a unique match in a later agency file. 3 changed high-impact status, all at Homeland Security. 9 outcomes remain unresolved.",
        "source": "DHS 2025 revision · workbook",
        "sourceUrl": "https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/revisions",
        "method": "Start with 674 known declarations in three agencies with later files in the archive. Within each agency, match ID, title and office after normalizing spaces. Require uniqueness on both sides before comparing classifications.",
        "boundary": "These are revised declarations for the same reporting year. The three agencies are a selected group. The separate 426 blank declarations still have no official follow-up here."
      }
    },
    {
      "name": "Fixed queues",
      "note": "Read each pair as the smallest and largest possible lead for score. Negative values favor influence. Endpoints are possibilities, not probabilities.",
      "rows": [
        [
          "Flat · Min",
          10,
          "From +10 to +11 cases. Original score lead: 10. Both rules keep their initial selections."
        ],
        [
          "Flat · Max",
          11,
          "From +10 to +11 cases. Original score lead: 10. Both rules keep their initial selections."
        ],
        [
          "Compare · Min",
          8,
          "From +8 to +9 cases. Original score lead: 9. Both rules keep their initial selections."
        ],
        [
          "Compare · Max",
          9,
          "From +8 to +9 cases. Original score lead: 9. Both rules keep their initial selections."
        ],
        [
          "Search · Min",
          4,
          "From +4 to +4 cases. Original score lead: 3. Both rules keep their initial selections."
        ],
        [
          "Search · Max",
          4,
          "From +4 to +4 cases. Original score lead: 3. Both rules keep their initial selections."
        ]
      ],
      "metric": "High-impact cases found by score minus influence",
      "unit": "",
      "digits": 0,
      "context": {
        "tag": "DHS · EPA · NASA",
        "title": "Does the original lead survive revisions?",
        "answer": "Yes for the original queue order. Even the lowest lead stays positive in all three schedules. Choose All optimal queues to see what happens when ties change.",
        "source": "DHS 2025 revision · workbook",
        "sourceUrl": "https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/revisions",
        "method": "Give each rule 480 modeled minutes across the same 674 cases. Use each assignment of the nine missing statuses for both rules. Keep the original stable-key tie rule throughout.",
        "boundary": "Flat assumes equal costs. Compare charges more for linked records. Search charges more for unmatched records. Bounds describe the revised three-agency panel only. The 426 original blanks remain open."
      }
    },
    {
      "name": "All optimal queues",
      "note": "Read each pair as the smallest and largest possible lead for score. Negative values favor influence. Endpoints are possibilities, not probabilities.",
      "rows": [
        [
          "Flat · Min",
          -1,
          "From -1 to +21 cases. Either rule can lead in 8 of 512 possible completions."
        ],
        [
          "Flat · Max",
          21,
          "From -1 to +21 cases. Either rule can lead in 8 of 512 possible completions."
        ],
        [
          "Compare · Min",
          -8,
          "From -8 to +18 cases. Either rule can lead in 512 of 512 possible completions."
        ],
        [
          "Compare · Max",
          18,
          "From -8 to +18 cases. Either rule can lead in 512 of 512 possible completions."
        ],
        [
          "Search · Min",
          -19,
          "From -19 to +17 cases. Either rule can lead in 512 of 512 possible completions."
        ],
        [
          "Search · Max",
          17,
          "From -19 to +17 cases. Either rule can lead in 512 of 512 possible completions."
        ]
      ],
      "metric": "High-impact cases found by score minus influence",
      "unit": "",
      "digits": 0,
      "context": {
        "tag": "DHS · EPA · NASA",
        "title": "Can a different tie choice reverse the lead?",
        "answer": "Yes. Each cost schedule admits a tie choice and missing labels that put influence ahead. The same inputs can favor score.",
        "source": "DHS 2025 revision · workbook",
        "sourceUrl": "https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/revisions",
        "method": "Give each rule 480 modeled minutes across the same 674 cases. Use each assignment of the nine missing statuses for both rules. Keep all queues tied on objective and check count.",
        "boundary": "Flat assumes equal costs. Compare charges more for linked records. Search charges more for unmatched records. Bounds describe the revised three-agency panel only. The 426 original blanks remain open."
      }
    },
    {
      "name": "Repeated titles",
      "note": "ED is the Department of Education. The panel covers later files from DHS, EPA and NASA. Each record appears once. Same office means both title and office repeat.",
      "rows": [
        [
          "ED · unique title",
          16.4,
          "9 of 55 Education matches."
        ],
        [
          "Panel · unique title",
          99.6,
          "495 of 497 revision panel matches."
        ],
        [
          "ED · other offices",
          69.1,
          "38 of 55 Education matches."
        ],
        [
          "Panel · other offices",
          0.4,
          "2 of 497 revision panel matches."
        ],
        [
          "ED · same office",
          14.5,
          "8 of 55 Education matches."
        ],
        [
          "Panel · same office",
          0.0,
          "0 of 497 revision panel matches."
        ]
      ],
      "metric": "Share of matches within each group",
      "unit": "%",
      "digits": 1,
      "context": {
        "title": "Do the checks cover repeated titles?",
        "tag": "Education and the revision panel",
        "answer": "Titles repeat for 46 of 55 Education matches, but only 2 of 497 revision matches. Education has 8 matches that also repeat within one office. The panel has none.",
        "method": "We grouped federal records by agency, title and office. We matched them to a second file by title, office and benefits, then checked IDs where available.",
        "boundary": "Two pairs from SBA and PBGC supplied 4 additional same-office checks. All four IDs agreed. These pairs show the rule can distinguish repeated titles in source copies. The 426 federal blanks stay open.",
        "source": "2025 federal inventory · OMB",
        "sourceUrl": "https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/support"
      },
      "filings": [
        [
          "SBA workbook",
          "https://cdn.www.sba.gov/app/uploads/2026/03/23231940/SBA%202025%20AI%20Use%20Case%20Inventory_0.xlsx?download=1"
        ],
        [
          "PBGC records",
          "https://www.pbgc.gov/sites/default/files/documents/pbgc-individual-reported-ai-use-cases.csv"
        ]
      ]
    },
    {
      "name": "Match rules · Flat",
      "note": "Negative values favor influence. Positive values favor score. The distinct offices rule accepts a title only when it occurs once in that office.",
      "rows": [
        [
          "None (0)",
          74,
          "Range -37 to +37 cases. Width 74."
        ],
        [
          "Unique titles (9)",
          73,
          "Range -36 to +37 cases. Width 73."
        ],
        [
          "Distinct offices (47)",
          50,
          "Range -13 to +37 cases. Width 50."
        ],
        [
          "All matches (55)",
          44,
          "Range -7 to +37 cases. Width 44."
        ]
      ],
      "metric": "Possible lead for score over influence in cases",
      "unit": "",
      "digits": 0,
      "endpoints": [
        [
          -37,
          37
        ],
        [
          -36,
          37
        ],
        [
          -13,
          37
        ],
        [
          -7,
          37
        ]
      ],
      "context": {
        "title": "How much do repeated titles matter?",
        "tag": "Education matches · Flat",
        "answer": "Accepting all 55 archived matches gives a range of −7 to +37 cases. Leaving the 8 same-office repeats open moves the lower bound to −13. Either queue can lead.",
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/support",
        "method": "Each check takes ten modeled minutes. Hold both queues fixed. Count each accepted match as a negative declaration. Give every remaining blank either outcome. The numbers in parentheses count accepted matches.",
        "boundary": "All 77 entries in each archived copy are negative. The uncertainty concerns which federal cases the archive covers. Times are assumptions. These ranges show possible outcomes."
      }
    },
    {
      "name": "Match rules · Compare",
      "note": "Negative values favor influence. Positive values favor score. The distinct offices rule accepts a title only when it occurs once in that office.",
      "rows": [
        [
          "None (0)",
          70,
          "Range -38 to +32 cases. Width 70."
        ],
        [
          "Unique titles (9)",
          68,
          "Range -36 to +32 cases. Width 68."
        ],
        [
          "Distinct offices (47)",
          68,
          "Range -36 to +32 cases. Width 68."
        ],
        [
          "All matches (55)",
          68,
          "Range -36 to +32 cases. Width 68."
        ]
      ],
      "metric": "Possible lead for score over influence in cases",
      "unit": "",
      "digits": 0,
      "endpoints": [
        [
          -38,
          32
        ],
        [
          -36,
          32
        ],
        [
          -36,
          32
        ],
        [
          -36,
          32
        ]
      ],
      "context": {
        "title": "How much do repeated titles matter?",
        "tag": "Education matches · Compare",
        "answer": "The range stays at −36 to +32 cases whether we accept only unique titles or all 55 matches. The repeated titles make no difference under this schedule.",
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/support",
        "method": "Checks with historical matches take twice as long as unmatched checks. Hold both queues fixed. Count each accepted match as a negative declaration. Give every remaining blank either outcome. The numbers in parentheses count accepted matches.",
        "boundary": "All 77 entries in each archived copy are negative. The uncertainty concerns which federal cases the archive covers. Times are assumptions. These ranges show possible outcomes."
      }
    },
    {
      "name": "Match rules · Search",
      "note": "Negative values favor influence. Positive values favor score. The distinct offices rule accepts a title only when it occurs once in that office.",
      "rows": [
        [
          "None (0)",
          68,
          "Range -44 to +24 cases. Width 68."
        ],
        [
          "Unique titles (9)",
          67,
          "Range -43 to +24 cases. Width 67."
        ],
        [
          "Distinct offices (47)",
          67,
          "Range -43 to +24 cases. Width 67."
        ],
        [
          "All matches (55)",
          67,
          "Range -43 to +24 cases. Width 67."
        ]
      ],
      "metric": "Possible lead for score over influence in cases",
      "unit": "",
      "digits": 0,
      "endpoints": [
        [
          -44,
          24
        ],
        [
          -43,
          24
        ],
        [
          -43,
          24
        ],
        [
          -43,
          24
        ]
      ],
      "context": {
        "title": "How much do repeated titles matter?",
        "tag": "Education matches · Search",
        "answer": "The range stays at −43 to +24 cases whether we accept only unique titles or all 55 matches. The repeated titles make no difference under this schedule.",
        "source": "Archived 2025 federal inventories · madialder",
        "sourceUrl": "https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83",
        "code": "https://github.com/limingrui679-design/ClaimTrace/tree/main/product/validation/extension/source_audit/support",
        "method": "Unmatched checks take twice as long as checks with historical matches. Hold both queues fixed. Count each accepted match as a negative declaration. Give every remaining blank either outcome. The numbers in parentheses count accepted matches.",
        "boundary": "All 77 entries in each archived copy are negative. The uncertainty concerns which federal cases the archive covers. Times are assumptions. These ranges show possible outcomes."
      }
    }
  ]
};
