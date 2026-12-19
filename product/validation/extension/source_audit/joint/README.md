# Which missing declarations would settle the queue comparison?

**Check GSA first if one complete agency release is available.** With two releases, Commerce and Education together leave the smallest worst-case range. That choice depends on the constraint. If the same team can reconcile at most 223 pending entries across any number of agencies, the best set excludes Commerce.

[173 relevant records](priority.csv) · [Joint bounds and all release plans](report.json) · [Six frozen selections](../../frozen.csv) · [Source checks](../)

## What a declaration tells us

For each of three assumed eight-hour schedules, count high-impact declarations in the score queue minus those in the influence queue. The same case has one binary answer across all schedules. The comparison covers only the 426 open records. The queues, their tie order and the assumed minutes stay fixed. The earlier [100-slot policy comparison](../../../README.md) uses a different measure.

A record contributes +1 when high-impact and selected by score alone, −1 when high-impact and selected by influence alone, and zero otherwise. Of the 426 blanks, 253 cancel under every schedule. Another 146 can change one comparison, 15 can change two and 12 can change all three. The CSV lists the latter 173 records with their signed coefficients. Its record numbers refer to the [pinned OMB CSV](https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv), starting at one after the header. The signs describe selection. Every declaration remains unknown.

| Agency | Pending | Relevant records | Flat width removed | Compare | Search |
|---|---:|---:|---:|---:|---:|
| GSA | 49 | 35 | 13 | 23 | 17 |
| Commerce (DOC) | 223 | 39 | 11 | 21 | 20 |
| Tennessee Valley Authority (TVA) | 59 | 41 | 9 | 11 | 23 |
| Education (ED) | 56 | 34 | 30 | 3 | 1 |
| NSF | 17 | 16 | 8 | 7 | 3 |
| PBGC | 17 | 6 | 3 | 5 | 2 |
| CFTC | 3 | 2 | 0 | 0 | 2 |
| FCA and OSC | 2 | 0 | 0 | 0 | 0 |

## Which releases help most?

Width is the upper endpoint minus the lower endpoint, in discoveries. For each budget, minimize the widest remaining interval. Break ties by smaller summed width, fewer pending records, then alphabetically by agency code. The calculation evaluates all 128 subsets of the seven agencies that affect the comparison. It counts complete reconciliations, with no assumed probability of obtaining a file. Record and agency counts are workload measures only. We have no agency review times.

| Complete agencies | One optimal set | Pending rows | Widths left, Flat / Compare / Search |
|---:|---|---:|---:|
| 0 | None | 0 | 74 / 70 / 68 |
| 1 | GSA | 49 | 61 / 47 / 51 |
| 2 | DOC, ED | 279 | 33 / 46 / 47 |
| 3 | DOC, ED, GSA | 328 | 20 / 23 / 30 |
| 4 | DOC, ED, GSA, TVA | 387 | 11 / 12 / 7 |
| 5 | Add NSF to the four | 404 | 3 / 5 / 4 |
| 6 | Also add PBGC | 421 | 0 / 0 / 2 |
| 7 | Also add CFTC | 424 | 0 / 0 / 0 |

The best sets need not be nested. If GSA is already in hand, adding DOC leaves a maximum width of 50 instead of the two-file optimum of 47. If capacity depends on pending rows, compare DOC alone with the other six relevant agencies combined. DOC requires 223 entries and leaves widths of 63 / 49 / 48. The other six require 201 and leave 11 / 21 / 20. The report lists every change of plan as row capacity rises.

## What would establish a lead?

Each newly settled score-only high or influence-only negative raises the lower bound by one. Each score-only negative or influence-only high lowers the upper bound by one. The strict thresholds exclude a tie.

| Schedule | Initial range | Favorable answers to guarantee score leads | Favorable answers to guarantee influence leads |
|---|---:|---:|---:|
| Flat | −37 to +37 | 38 | 38 |
| Compare | −38 to +32 | 39 | 33 |
| Search | −44 to +24 | 45 | 25 |

For example, suppose DOC, ED, GSA and TVA all publish complete, comparable declarations. Let the three signed margins from those agencies be F, C and S. Adding the remaining unknowns gives intervals **[F−2, F+9], [C−9, C+3], [S−4, S+3]**. Score leads regardless of the remaining answers exactly when F ≥ 3, C ≥ 10 and S ≥ 5. Influence leads throughout exactly when F ≤ −10, C ≤ −4 and S ≤ −4.

Even with the most favorable possible answers, a strict lead across all three schedules requires at least **four complete agencies for score** or **three for influence**. No row favors opposite rules under different schedules. This checked property lets one assignment simultaneously maximize favorable answers on all three axes. The report lists every smallest qualifying set. Its actual declarations could still leave a tie or the other rule ahead.

## Why separate ranges overstate what is possible

Of 367,425 integer triples inside the three separate ranges, **309,689 are jointly attainable**. Only the all-low and all-high corners of the eight extremes are feasible. If Flat reaches +37, Compare cannot fall below −18 and Search cannot fall below −25. These counts measure feasibility. They assign no probabilities to outcomes.

The computation starts with a single reachable vector, the total from completely matched agencies or zero. For each open case with coefficient vector v, retain every current vector d and add d + v. The two choices encode the same negative or positive declaration across all clocks. A bitset stores the three coordinates in mixed radix. Each partial assignment already lies in the full box because the remaining cases may all be negative. The tests independently combine counts of multi-clock signatures and enumerate the remaining single-clock ranges. They also check small problems by exhaustive binary assignment.

## Reproduce and check a future release

From this directory with Python 3.11 or later, run the following offline checks. The last command queries an impossible corner in Flat, Compare, Search order.

```sh
python3 -B joint.py
python3 -B test_joint.py
python3 -B joint.py --margin 37 -38 24
```

For a candidate official CSV, use the [original follow-up rules](../../README.md#pending-verification). Supply its independently verified digest and the unchanged 2025 federal baseline. The command prints a conditional report and leaves the committed files untouched.

```sh
python3 -B joint.py --baseline original.csv --followup candidate.csv --expected-sha256 "$CANDIDATE_SHA256"
```

The shared matcher defers an agency unless every pending identity and label passes. Repeated IDs, ambiguous matches and partial declarations therefore cannot narrow the ranges. The conditional report sums the differences for the accepted groups and computes a fresh release plan for the rest. Confirm the reporting period, source authority and definition separately. Neither archival proxies nor unrelated timing data enter these calculations.
