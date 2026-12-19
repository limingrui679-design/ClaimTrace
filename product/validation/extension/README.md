# Comparing verification queues at equal time

[**Same-year agency revisions**](source_audit/revisions/README.md) · Of 674 cases with known initial declarations, 665 match later DHS, EPA and NASA files. Three changed status. Keeping the original tie order preserves the lead for score under all three cost schedules. Allowing all equally optimal choices can reverse it. [Check the matching](https://claimtrace-audit.limingrui2.chatgpt.site/?test=11.0) · [Freeze the order](https://claimtrace-audit.limingrui2.chatgpt.site/?test=12.0) · [Vary the order](https://claimtrace-audit.limingrui2.chatgpt.site/?test=13.0)

**Can new evidence resolve the 426 blanks?** [Two archived copies](source_audit/archive/README.md) agree on 55 Education declarations. We held selections fixed and let up to 0, 1, 5, 10 or 55 matches be wrong. Even when accepting every match, both rules can still win. [Compare bounds](https://claimtrace-audit.limingrui2.chatgpt.site/?test=9.0) · [Allow label errors](https://claimtrace-audit.limingrui2.chatgpt.site/?test=10.0)

**[What if the title repeats?](https://claimtrace-audit.limingrui2.chatgpt.site/?test=14.0)** Under Flat costs, 29 of the 30 cases that narrow the range have repeated titles. The lower bound moves from −7 to −13 when the eight same-office matches are left open. [Inspect the matching checks](source_audit/support/README.md) · [Flat](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0) · [Compare](https://claimtrace-audit.limingrui2.chatgpt.site/?test=16.0) · [Search](https://claimtrace-audit.limingrui2.chatgpt.site/?test=17.0)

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

## Can changing the tie rule reverse the conclusion?

Yes, for every schedule. The original review order resolves ties by record key. Under Search costs, the score rule leads by 1.25 declarations per shift with that key. Counting all tied optimal subsets gives a smaller average lead of 0.57. The lead can reverse even though both rules still maximize their own objectives and complete the same number of checks as before.

| Schedule | Score, uniform mean [extremes] | Influence, uniform mean [extremes] | Score minus influence, sharp limits | Pairs where influence leads |
|---|---:|---:|---:|---:|
| Flat | 8.79 [7.75, 11.25] | 4.42 [3.00, 15.75] | −8.00 to 8.25 | <0.001% |
| Compare | 9.09 [5.00, 18.00] | 4.69 [3.00, 13.25] | −8.25 to 15.00 | <0.001% |
| Search | 10.39 [8.25, 14.00] | 9.83 [3.00, 13.75] | −5.50 to 11.00 | 20.21% |

The last column pairs optimal subsets independently and uniformly within each rule and group. We count comparisons of **total** hits across all four groups. On Search, score leads in 70.22% and 9.57% are level. These are exact combinatorial frequencies under a specified tie convention. They do not measure the chance of winning on new agencies or under a common random key.

[The audit](robustness.py) first fixes the objective and number of checks using the same inputs as the original optimizer. For every capacity it counts optimal subsets by observed hit count. A disjoint include/exclude recurrence counts each subset once. Polynomial multiplication combines the four groups and then compares rules. We use the observed labels only to evaluate the tied families. Independently, we enumerate checks per cost tier and count the choices at each cutoff with binomial coefficients. Counts, total hits and extrema agree for all 24 problems. A separate test enumerates all subsets in 160 small problems, including empty sets, tied scores and unused capacity. [Full integer counts](robustness.json) are stored as decimal strings.

## Pending verification

[**Choose agencies to check next**](source_audit/joint/) · Only 173 records affect any fixed-queue comparison. Applying one answer per case across the three schedules rules out 57,736 of the 367,425 combinations suggested by the separate bounds.

The [source audit and exact row ledger](source_audit/) trace all 426 blanks through both official file formats. We tested whether the previous year's answer could replace an absent declaration. Among 760 linked cases previously marked “Neither” and with a known current status, eight were later reported as high-impact. The historical answer cannot resolve the 77 linked blanks.

On the unresolved pool the six selections stay fixed. Shared cases cancel in the difference in discoveries. Only 74, 70 and 68 of 426 records can affect that difference under Flat, Compare and Search, respectively. With no constraints on unknown binary labels, score minus influence ranges from −37 to +37, −38 to +32 and −44 to +24. These bounds use the entire pending pool once. Agency-level counts in the audit allow a reviewer to identify which disclosures could reduce each range.

The [2025 OMB row-level file](https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv) has SHA-256 `a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0`. The checked public main-branch copy matched it. Although the [agency table](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) reports zero high-impact cases for the eight fully unresolved agencies, their 425 rows have blank classification fields. One additional FCA record is blank. We keep all 426 unknown. Aggregate zero counts cannot establish each underlying decision. No later complete row-level release was verified.

We froze the [six selections](frozen.csv) on that pool before any future scoring. The [identity ledger](identities.csv) hashes the exact ordered JSON list of agency, source ID, use case name, problem and benefits using Python's default JSON separators and ASCII escaping. It excludes the outcome. Even entries without stable source IDs have unique fingerprints in the original inventory.

### Recheck a later disclosure

The follow-up command always reads the original selections without writing them. It verifies the saved frame, identities, queue and result digests, then rebuilds all six selections. The baseline must match the pinned 2025 OMB file above. A candidate may contain a single agency or the entire inventory. It must retain all 36 column names exactly once. Row and column order can change.

Each pending row must retain the original identity, agency name and bureau. Repeated fingerprints, conflicting identifiers, missing rows and unfamiliar classifications defer the affected agency. Only the short labels and the three original choices in [OMB's 2025 dictionary, section 9](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/blob/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Validation/data_dictionary.md#9-is_high_impact) count. A blank stays unknown. No follow-up gives an agency a fresh time allowance.

`scored_groups` reports fixed-queue discoveries only for fully resolved groups. For FCA the pending group contains a single case. `unscored_groups` explains omissions without exporting row text. The [baseline check](followup_baseline.json) finds no resolved agencies and 426 blank responses. A new file is marked `candidate_only`. Confirm its publication date, reporting year and official provenance before interpreting any totals. A digest only authenticates particular bytes.

## Reproduce

From this directory, use Python 3.11 or later. The first block needs no network.

```sh
python -B experiment.py --root ../../.. --check
python -B test_followup.py
python -B test_robustness.py
python -B robustness.py --check
python -B source_audit/support/support.py
python -B source_audit/support/test_support.py
python -B views.py --check
```

Download the pinned baseline and reproduce the read-only check. Pass a later CSV only when an appropriate release is available.

```sh
curl -fsSL 'https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv' -o original.csv
python -B experiment.py --root ../../.. --followup original.csv \
  --expected-sha256 a62721202ca4b110ce3c53ffdb688d05ad27a35971a7afda4f1179b2493e31d0
# For a later file, also supply the trusted digest if available:
# python -B experiment.py --root ../../.. --baseline original.csv \
#   --followup later.csv --expected-sha256 "$LATER_SHA256"
```

To regenerate study files intentionally, run the first experiment command without `--check` or `--followup`.
