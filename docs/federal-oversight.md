# How should a public agency spend 100 AI oversight reviews?

In the 2025 federal inventory, a review team could start with the systems showing the largest changes. That finds more cases already declared high-impact but leaves the remaining population unrepresented. ClaimTrace replays three budgets and six allocation rules against archived federal disclosures to quantify that trade.

| 100 review slots | Expected declared high-impact cases | Expected agencies reached | Cases with a selection chance |
|---|---:|---:|---:|
| Simple random | 12.38 | 21.98 | 3,586 |
| Agency-stratified random | 12.46 | 22.09 | 3,586 |
| Highest change scores | 24.00 | 15.00 | 100 |
| 75 ranked + 25 stratified random | 22.73 | 21.02 | 3,586 |
| 50 ranked + 50 stratified random | 17.92 | 21.00 | 3,586 |

**Oversight recommendation.** Use 75 targeted and 25 stratified random reviews when both detection and surveillance matter. Relative to the ranked-only design, this gives up 1.27 expected declared high-impact cases, reaches about six additional agencies and gives every eligible case a known inclusion probability. Cases with missing impact classifications also warrant attention: the hybrid expects 8.41 in its queue. The design can estimate inventory totals with inverse-probability weights. An audit of harms would require new adjudicated evidence. [Full frontier](../public/research/federal-oversight/frontier.csv) · [Agency allocations](../public/research/federal-oversight/agencies.csv)

### Resolving the reporting change

The official files contain 2,133 rows in 2024 and 3,611 individually reported rows in 2025. Of the latter, 3,586 are eligible across 41 agencies. The 2024 source lacks a comparable stable case ID. Exact, unique agency and normalised title pairs link 1,049 cases. We surface 101 ambiguous current rows and 2,436 unmatched current titles. An absent match can mean a rename or a reporting change. Aggregated commercial-product counts are documented separately by OMB and use a different unit. [Reconstruction and definitions](federal-oversight-protocol.md) · [Coverage](../public/research/federal-oversight/coverage.json)

The change score examines purpose wording, named groups, stage and PII disclosure. Named groups are recorded mentions, with the vocabulary visible in the source code. Broader or differently structured descriptions can change those signals. The 2025 high-impact designation is opened after ranking. Of 3,586 frame members, 444 report high impact, 2,716 report a negative designation and 426 have unknown status. Historical rights/safety labels and current high-impact classifications are retained as separately named fields. [Crosswalk](../public/research/federal-oversight/classification-crosswalk.csv) · [Preparation](../tools/federal_inventory/prepare.py)

### What an analyst receives

Each sampled record carries a release-specific source reference, its agency, reasons for prioritisation and selection probability. Link to the matching disclosure, confirm that the named group or purpose genuinely changed, and ask the agency for clarification when its disclosure is incomplete. Retain ambiguous identity for manual follow-up before attributing a year-to-year change. [Example review queues](../public/research/federal-oversight/seeded-queues.csv)

```sh
npm ci
npm run audit:federal
python3 tools/federal_inventory/verify.py
python3 tools/federal_inventory/prepare.py --raw /tmp/omb-inventory --fetch --out /tmp/omb-derived
```

The normal workflow compares the two compressed public projections with the repository's own CSV parser and keyed diff engine. A separate Python implementation reconstructs the finite-population allocation and compares its exact inclusion probabilities and expected yields with 1,000 seeded samples per 100-slot design. [Pinned federal sources](../public/research/federal-oversight/sources.json) · [Sampling checks](../public/research/federal-oversight/sampling-check.csv)

[Matched sensitivity to 426 missing declarations](../comparisons/unknown-sensitivity.csv). At 100 reviews with half assigned to exploration, pure ranking has a higher expected high-impact yield throughout the feasible range. The agency coverage and inclusion probabilities above quantify the complementary benefit of exploration.

For the recommended 75 ranked and 25 stratified reviews, the yield comparison hinges on the missing declarations. If at most 141 of the 426 missing labels are high-impact, ranking alone has higher expected yield for every assignment of those labels. From 142 to 183, the identities of the high-impact cases matter. From 184 upward, the hybrid has higher expected yield for every assignment. These are conditional breakpoints for the archived disclosure frame. The calculation checks all 427 counts using exact inclusion fractions and applies the same labels to both policies. [All nine design comparisons](../comparisons/tipping-counts.csv) · [Reproduce the boundaries](../tools/federal_inventory/tipping_counts.py)
