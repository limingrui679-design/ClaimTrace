# One shift before the costs are known

[Choose a queue and download its keys](https://limingrui679-design.github.io/ClaimTrace/shift.html) · [All decisions](../showcase/shift.json) · [Solver](../tools/federal_inventory/shift.py) · [Independent tests](../tools/federal_inventory/test_shift.py)

A scheduler has 480 minutes. The queue must be fixed before the reviewer learns whether comparing linked records or searching for unmatched records will take longer. The [archived study](../product/validation/extension/README.md) supplied three cost schedules and two priorities. Here we require the very same records to fit each schedule. There is no mid-shift backfill.

## What fits on the unresolved inventory?

Of 426 unresolved records across nine agencies, 301 have no previous match, 77 link to an earlier record and 48 have ambiguous links. The last category describes record linkage. All 426 lack the high-impact declaration.

| Influence queue | Checks | Ambiguous | Flat min | Compare min | Search min | Remaining width |
|---|---:|---:|---:|---:|---:|---:|
| Plan for a flat ten minutes | 48 | 29 | 480 | 880 | 968 | 5.1332 |
| Allow 24 minutes each | 20 | 1 | 200 | 208 | 296 | 5.5288 |
| Fit every schedule | 40 | 0 | 400 | 480 | 480 | 5.2462 |
| Also reserve a proportional share | 35 | 4 | 350 | 456 | 480 | 5.3169 |

The flat queue can consume over two shifts. The common queue fits every schedule, but it leaves every ambiguous link unchecked. Requiring ambiguous records to receive at least 48/426 of the selected places changes the mix to 17 unmatched, 14 linked and four ambiguous records. The policy comparison widens by 0.0707 expected cases. This is an additional sensitivity exercise motivated by the omitted class.

Among the 40 records chosen by each common queue, 13 appear under both priorities. If every unknown declaration can take either value, the difference in discoveries (score minus influence) ranges from −27 to +27. With the reserve the two rules share 12 of 35 and the range is −23 to +23. Shared records cancel in this comparison. The true counts remain unknown. The CSV identifies records by frozen key and agency, in key order.

## What happened on known declarations?

Retain the four disjoint groups of eight agencies in the prior release. Hide the labels of all 3,158 records from the optimizer. Each group receives the same time limit. The two known declarations at a partially labeled agency stay outside this exercise. Group sizes are 818, 795, 746 and 799.

| Plan | Priority | Checks per group | High-impact cases found | Possible mean under ties | Remaining width |
|---|---|---:|---:|---:|---:|
| Allow 24 minutes | Score | 20 | 4.75 | 3.25–6.25 | 17.972 |
| Allow 24 minutes | Influence | 20 | 3.00 | 3.00–8.25 | 10.757 |
| Fit every schedule | Score | 35 | 7.50 | 5.50–16.75 | 12.907 |
| Fit every schedule | Influence | 40 | 3.25 | 3.00–12.75 | 10.457 |
| Also reserve a share | Score | 34.25 | 7.25 | 5.50–16.75 | 13.889 |
| Also reserve a share | Influence | 38.50 | 3.50 | 3.25–12.50 | 10.481 |

With the frozen key order, the common score plan found 1, 7, 17 and 5 high-impact declarations. The influence plan found 1, 2, 10 and 0. Changing which equally valuable records get a slot can change the apparent lead. The ranges allow any optimal subset for each priority separately. They describe tie sensitivity. A common tie order across rules can couple these choices. [Check the exact paired probabilities](LOTTERY.md) under one shared order or two independent shuffles.

Review score is a prescreening priority. Influence is the absolute difference in a record's selection probabilities under the two original oversight policies. Adding the influence of unchecked records gives the remaining width of the policy contrast in expected cases. Maximizing influence narrows that range. It can leave more high-impact cases undiscovered.

## How the selection is checked

The time schedules use (10, 10, 10), (8, 16, 24) or (16, 8, 24) minutes for unmatched, linked and ambiguous records. These are modeled workloads. The data contain no agency-level analyst timing logs. Any common convex mixture of these schedules also fits by linearity. If different checks can independently take the longest time, this protection no longer applies.

1. For each class and count, take a prefix of descending utility. Use integer review scores or absolute influence rounded to trillionths. Enumerate the first two counts. For each pair choose the largest feasible third count, since utilities are nonnegative and a larger queue wins an objective tie. For the reserve, check the proportional constraint by integer cross multiplication.
2. Break remaining ties as in the original knapsack by the smallest subset mask over sorted keys. After selection, reveal the labels. For each optimal mix, keep records above each class cutoff and fill the remaining tied slots with the fewest or most available positives. Combine extrema across mixes.
3. Independently run a record-by-record dynamic program over the two variable costs and the ambiguous count. Together these three coordinates determine all three class counts. The flat schedule is redundant because the average of the other two costs is at least 12 minutes per record. Verify both the objective and every chosen key.
4. Reproduce the 30 original single-schedule results, check unresolved selections against the archived CSV, and enumerate every subset of 72 small inventories under all six plans. Tests include zero utilities, ties, binding quotas and empty feasible queues.

## Replay from the repository root

The [2025 federal inventory](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory) and frozen group definition are bound to the source digests in the [original experiment](../product/validation/extension/experiment.py). Python 3.11 or later suffices. The solver reads bundled files and uses the standard library.

```sh
python -B tools/federal_inventory/shift.py --check
python -B tools/federal_inventory/test_shift.py
```
