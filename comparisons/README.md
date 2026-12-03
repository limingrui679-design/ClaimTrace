# Reference comparison

Pandas aligns the published 2024 and 2025 OMB snapshots independently by their verified unique version keys and compares every common field. The original native ClaimTrace row-diff is the reference under test.

[Measured comparison](results.csv) · [Implementation](benchmark.py)

## Result

The two implementations identify 2,537 additions, 1,084 removals, 1,019 changed common keys and 30 unchanged keys. The additional frame table splits all 3,586 eligible records by linkage status and the declared-impact label.

The new cross-tab exposes records that cannot be confidently linked to a previous inventory. It clarifies why including randomly selected records matters when review slots are scarce.

## Reproduce

These totals describe changes between released inventories under the stated matching rule. The sampling target is declared high impact and the random design retains unknown designations.

Install the reference environment with `python -m pip install -r comparisons/requirements.txt`. From the repository root, run `python -m comparisons.check`. The command recomputes every row of the public comparison.

[Upstream project](https://github.com/pandas-dev/pandas) · [Upstream source snapshot inspected](https://github.com/pandas-dev/pandas/tree/86df64e50951eb6b7b5814254c2a0d43c02c929b)

### How much can missing federal declarations change the ranking?

Rebuild the [published results](unknown-sensitivity.csv) from the repository root.

```sh
python tools/federal_inventory/unknown_sensitivity.py
python tools/federal_inventory/tipping_counts.py
```

The [exact tipping ranges](tipping-counts.csv) cover every number of high-impact declarations among 426 unknowns. They compress adjacent counts with the same policy ordering into intervals.
