# ClaimTrace

Follow a published claim from the source data to a decision, then rerun it when the source changes. ClaimTrace compares versioned CSVs, records the assumptions and exports an AuditBundle for independent reproduction.

[Open the audit studio](https://claimtrace-audit.limingrui2.chatgpt.site/) · [Explore federal inventory checks](https://limingrui679-design.github.io/ClaimTrace/) · [Run locally](HANDBOOK.md#quick-start)

![Targeted versus uniform follow-up for unresolved federal AI use-case declarations](showcase/comparison.png)

## Where does one more verification matter most?

The federal inventory study compares two ways to assign limited oversight slots across 3,586 published use cases. There are 426 unresolved high-impact declarations. A declaration creates the most uncertainty where the two policies differ most in the probability of selecting that record.

With 100 review slots and 50% reserved for exploration, the initial range for the difference in expected high-impact cases spans 6.78 cases. Resolving 50 declarations in priority order leaves a 5.10-case range, versus 5.99 on average for 50 uniform checks. Both values describe a modelled verification decision on the public inventory. The study enumerates options across three review budgets and three exploration rates.

[72 verification scenarios](comparisons/verification-priority.csv) · [Ranking and comparison code](tools/federal_inventory/verification_priority.py) · [Federal inventory protocol](docs/federal-oversight-protocol.md) · [Oversight policy explorer](https://limingrui679-design.github.io/ClaimTrace/previous/)

## Reproduce

```sh
python tools/federal_inventory/verification_priority.py
python -m unittest discover -s tools/federal_inventory
```

[CDC revision case](public/cases/cdc-places-depression/README.md) · [Case catalog](docs/CASE_CATALOG.md) · [Installation and product handbook](HANDBOOK.md) · [Development documentation](docs/README.md)
