# How much does a tie change a review decision?

[Compare queues](https://limingrui679-design.github.io/ClaimTrace/lottery.html) · [Probability tables](../showcase/lottery.json) · [Python](../tools/federal_inventory/lottery.py) · [Permutation tests](../tools/federal_inventory/test_lottery.py)

A record can be at the cutoff of two review queues. Giving the same record the same lottery number in both queues makes their discoveries dependent. We ask how often one priority finds more declared high-impact cases when the reviewer draws one random order. We also compute the result of drawing two orders independently.

## The aggregate hides a local reversal

Each group of eight federal agencies gets one 480-minute shift. Each queue fits the [three cost schedules](SHIFT.md). Score prioritizes the prescreening score. Influence prioritizes records with the most leverage over a policy comparison. The table counts discoveries. A separate [width measure](SHIFT.md) measures the uncertainty left in that comparison.

| Group | Records | Fixed order, Score / Influence | Score leads | Equal | Influence leads | Mean gap |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 818 | 1 / 1 | 20.94% | 35.08% | 43.98% | −0.46 |
| 2 | 795 | 7 / 2 | >99.99% | <0.01% | 0% | +6.35 |
| 3 | 746 | 17 / 10 | 100% | 0% | 0% | +6.60 |
| 4 | 799 | 5 / 0 | 95.90% | 2.78% | 1.32% | +4.15 |
| Four shifts combined | 3,158 | 30 / 13 | >99.99% | <0.01% | <0.01% | +16.64 |

The fixed ordering uses the archived record keys. The three probability columns and mean gap use a common, uniformly random order. In group 1 the Score queue checks 30 records and Influence checks 40. Under a common order Influence leads about twice as often as Score. Reserving places for ambiguous links reduces that difference to 37.33% versus 25.54%. In group 4 both queues check 40 records under the original plan. Using separate orders there changes the probability of an Influence lead from 1.32% to 1.61%.

Over four shifts together, Influence can lead by as many as 29, yet an Influence lead has probability about 6.05 × 10⁻⁹ under the common lottery. Possible extremes and their probability answer distinct questions. A reader using a fixed administrative ordering should examine the actual choices. These probabilities describe hypothetical tie orders on frozen cases. They do not estimate the chance of success at new agencies.

## Later declarations for three agencies

The [revision ledger](../product/validation/extension/source_audit/revisions/README.md) links 665 of 674 cases from DHS, EPA and NASA to later workbooks for the same reporting year. Three linked cases switched high-impact status. We form a single queue per rule on all 674 original cases before applying later labels. These agencies also appear in the four groups above. We keep this check separate.

| One shift | Original fixed gap | Later fixed gap | Original mean gap | Later mean gap |
|---|---:|---:|---:|---:|
| Fit all schedules | +6 | +6 to +7 | +7.21 | +6.38 to +6.95 |
| Also reserve ambiguous links | +5 | +5 to +6 | +6.68 | +5.89 to +6.43 |

Each range takes extrema across all 512 binary assignments to the nine unlinked cases. Each case receives the same status in both queues. No probabilities are assigned to those completions. The mean gap averages over tie orders for each completion. Its value is the same under paired and independent orders because a record's marginal chance of selection stays the same. The 426 separate records with unknown federal declarations never enter the calculation.

## Exact calculation

1. Keep the two plans with a unique optimal count in every link class for both priorities in all five comparisons. The optimizer uses the original class costs and score or absolute influence. Stop if a class count is ambiguous. Confirm the 16 original queue fingerprints and fixed counts against the [archived plans](../showcase/shift.json).
2. Within a class, record the fixed difference from cases above each cutoff. Partition the two partially admitted tie sets into Score only, Influence only and common. If a case is certain in one queue and tied in the other, its fixed contribution stays in the offset.
3. Reveal the random order one category at a time. The state counts how many keys have appeared in each of the three categories. Transition probabilities equal remaining category sizes divided by the remaining total. Once either quota fills, the other queue draws its remaining slots without replacement from its remaining eligible records.
4. Conditional on drawing u and v common keys, the first min(u,v) are selected by both and cancel. The next |u−v| form a uniform sample of the common keys. Their signed count of positives follows a hypergeometric law. Convolve that count with the two private samples and add the fixed offset. For independent orders, treat the tie sets as separate populations.
5. Relative orders on disjoint classes and agency groups are independent under a uniform permutation. Convolve the integer gap distributions across these partitions. Compute probabilities with rational arithmetic and round only for export. Independently check every mean with per-record inclusion probabilities.

The test oracle sorts every permutation of small inventories directly. Further checks cover identical and disjoint sets, asymmetric quotas, missing labels, swapping the two rules and the marginal laws of both overlap counts.

Run from the repository root with Python 3.11 or later and the standard library.

```sh
python -B tools/federal_inventory/shift.py --check
python -B tools/federal_inventory/lottery.py --check
python -B tools/federal_inventory/test_lottery.py
```
