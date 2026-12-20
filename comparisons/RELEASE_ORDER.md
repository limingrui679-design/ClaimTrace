# What if the review stops early?

If all requested agencies answer, ask **Commerce, Education, GSA** first. If a single agency may not answer, ask **GSA, Commerce, Education**. The second sequence also has the smallest worst loss when both response conditions are possible. The distinction matters most when work ends after the second request.

[Complete plans](release-order.json) · [Frozen review lists](../product/validation/extension/frozen.csv) · [Fixed-budget analysis](../product/validation/extension/source_audit/joint/) · [Source analysis](../tools/federal_inventory/release_order.py)

## How much uncertainty remains?

For each schedule, every unresolved declaration in just one queue adds one unit of uncertainty to the difference in high-impact discoveries. Take the widest of the three intervals. The units below are counts of discoveries. A smaller number means a tighter comparison. None of the 426 open declarations is treated as resolved in the underlying inventory.

| Requests completed or attempted | All respond, best set for this budget | All respond, flexible order | One may fail, best set | One may fail, flexible order |
|---:|---:|---:|---:|---:|
| 0 | 74 | 74 | 74 | 74 |
| 1 | 61 | 61 | 74 | 74 |
| 2 | 47 | 50 | 63 | 63 |
| 3 | 30 | 30 | 50 | 50 |
| 4 | 12 | 12 | 41 | 41 |
| 5 | 5 | 5 | 33 | 33 |
| 6 | 2 | 2 | 30 | 30 |
| 7 | 0 | 0 | 30 | 30 |

The flexible order continues with TVA, NSF, PBGC and CFTC. If everyone responds, choosing Commerce and Education alone at two requests leaves width 47, but starting with Commerce costs two units at the first stop. This is the best possible worst loss over all stopping points when every response is certain. Under uncertain participation, a missed Commerce reply in that pair leaves width 67. Asking GSA and Commerce caps the remaining width at 63. Even seven requests can leave width 30 if Education does not reply.

## Check the sequence independently

The [frozen inventory study](../product/validation/extension/source_audit/joint/README.md) supplies six fixed queues. We recompute the impact of each agency directly from score-only and influence-only membership. Of nine agencies, seven can affect the widths. The order covers those seven. Each request seeks all pending declarations at one agency. Every request counts once, even a failed one. A missing reply and the stopping point are stress scenarios. The model uses no estimated response probabilities or labor costs.

At each budget, compare against the best subset facing the same failure allowance. Minimize the largest excess width over all stops and allowed response regimes. Among ties, minimize total excess, then cumulative records requested across all stops, then alphabetical order. The calculation enumerates all 5,040 orders. Four attain the minimum worst excess of three in the joint problem before tie breaks. The failed agency can differ between stopping scenarios. A sequence is chosen once, before learning anything about responses.

A second solver builds subsets from the last agency added, using the smallest achievable worst excess on the preceding subset. Independently, the tests rebuild each of the 128 subsets with and without a missing agency by counting individual declarations. Neither step substitutes a hypothetical release for an observed one.

```sh
python tools/federal_inventory/release_order.py --check
python -m unittest discover -s tools/federal_inventory -p 'test_release_order.py'
```
