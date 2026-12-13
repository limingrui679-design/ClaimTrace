# Comparing verification queues at equal time

We assigned 3,158 known declarations from 32 fully labeled agencies to four disjoint groups. Each agency appears once. Each queue had 480 modeled minutes per group. Review score found more high-impact declarations on average at every cost schedule. Influence consistently left a narrower range for the policy comparison.

| Minutes for unmatched / linked / ambiguous | Mean checks, influence / score | Mean high-impact declarations found | Mean width remaining, expected cases |
| --- | ---: | ---: | ---: |
| Flat, 10 / 10 / 10 | 48 / 48 | 3.50 / 8.50 | 10.34 / 10.54 |
| Compare, 8 / 16 / 24 | 47.75 / 39 | 4.00 / 8.25 | 10.34 / 13.34 |
| Search, 16 / 8 / 24 | 60 / 60 | 9.75 / 11.00 | 10.18 / 10.37 |

The means conceal variation. In the Compare case, score found 1, 10, 17 and 5 declarations. Influence found 1, 2, 10 and 3. These are four observed groups under assumed costs. We have no analyst timing records and make no estimate of actual labor savings.

## Fixed groups and optimization

We excluded agencies with any unknown labels, including two known FCA records. Agencies ranked by descending size then name fill the four groups in alternating forward and reverse passes. The resulting groups have 818, 795, 746 and 799 records. Selection uses only the original score, link status, agency and stable record key.

As in the [paired study](../README.md), each row's influence is the absolute difference in its selection probability between two 100-slot policies. The sum over unchecked cases is the width of the remaining range for expected high-impact declarations found by one policy relative to the other. The second objective maximizes the sum of original review scores. Neither optimizer sees outcomes during selection.

We solved each zero-one knapsack by dynamic programming with influence rounded to 12 decimal places. Ties favor more checks, then the first choice retained in ascending key order. An independent enumeration over numbers of checks per cost tier verifies each optimum. The true withheld contribution must lie in its derived range.

## Pending verification

The [2025 OMB row-level file](https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv) has SHA-256 `a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0`. The checked public main-branch copy matched it. Although the [agency table](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) reports zero high-impact cases for the eight fully unresolved agencies, their 425 rows have blank classification fields. One additional FCA record is blank. We keep all 426 unknown. Aggregate zero counts cannot establish each underlying decision. No later complete row-level release was verified.

We froze the [six selections](frozen.csv) on that pool before any future scoring. The [identity ledger](identities.csv) hashes the exact ordered JSON list of agency, source ID, use case name, problem and benefits using Python's default JSON separators and ASCII escaping. It excludes the outcome. Even entries without stable source IDs have unique fingerprints in the original inventory.

For a future update with the same schema, the follow-up command reports hits only for groups with a unique exact match and a recognized classification on every pending row. Any duplicate, text change, missing row or blank declaration leaves that group unscored. FCA covers its single unresolved case. Group-level counts describe the same fixed selection across the pool. No group receives a new time allowance. The current file matches all 426 fingerprints with zero usable labels. A high-impact declaration alone establishes no adverse event.

## Reproduce

Run with standard-library Python 3.11 or later from this directory. The first command verifies the frame, fingerprint ledger, fixed queue and all [results](results.json). The second reads a downloaded original or updated OMB file and prints its digest and matched outcomes separately. Omit `--check` only when intentionally regenerating the saved selections and results.

```sh
python -B experiment.py --root /path/to/ClaimTrace --check
python -B experiment.py --root /path/to/ClaimTrace --check --followup /path/to/omb.csv
```
