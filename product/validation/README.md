# Which verification queue answers the question?

At 50 checks per queue, prioritizing records that most change the policy comparison cuts the remaining uncertainty substantially. Ranking by the original review score finds more high-impact declarations. These objectives lead to different queues.

| 426 masked records | Queue | Mean width left | Mean absolute estimation error | Mean high-impact declarations found |
| --- | --- | ---: | ---: | ---: |
| Uniform | Influence | 5.175 | 0.086 | 2.220 |
| Uniform | Review score | 5.346 | 0.099 | 11.540 |
| Uniform | Random | 11.130 | 0.930 | 7.240 |
| Agency clusters | Influence | 5.225 | 0.732 | 5.080 |
| Agency clusters | Review score | 5.331 | 0.739 | 8.305 |
| Agency clusters | Random | 10.589 | 1.106 | 7.275 |

Influence beat random on absolute estimation error in 191 of 200 uniform masks and only 107 of 200 agency-cluster masks. Under clustering its median error exceeded random's, 0.772 versus 0.657. The lower mean partly reflects fewer large misses. Interval width is a worst-case measure. Simply using its midpoint gave higher mean error than random verification in both 50-check tests.

## Reproduce

From the directory containing this file, run the following with standard-library Python 3.11 or later.

```sh
python study.py --root /path/to/ClaimTrace --check
```

Omit `--check` to rebuild [results.json](results.json). The script verifies the digest of `public/research/federal-oversight/frame.csv.gz` and imports the repository's allocation design from `tools/federal_inventory/study.py`. Original projections and source hashes accompany the frame. The [2024 OMB archive](https://github.com/ombegov/2024-Federal-Agency-AI-Use-Case-Inventory) supplies comparison features. The [2025 inventory](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory) supplies declared outcomes.

## Paired protocol

Calculate inclusion probabilities on all 3,586 records for two 100-slot policies. The first ranks by review score. The second reserves half its slots for stratified exploration. For each record, d is the second probability minus the first. Only agency, score and stable record key enter the queue design.

Among 3,160 disclosed labels, 444 are high-impact. Draw 426 labels uniformly without replacement or shuffle agencies and take their records in random order until 426 are hidden, potentially taking a partial final agency. Use seeds 48101 through 48300 and an offset of 10000 for random queues. Every method reviews the same number of records from the same mask, with budgets of 25, 50 and 100 and no agency cap. Influence sorts by absolute d. The original score and uniform permutation provide comparison queues.

For the unchecked portion, sum negative d values for the lower bound and positive d values for the upper bound. Width and error are in expected cases. The point estimate uses the high-impact frequency among visible declarations before verification times the sum of unchecked d. Compare this with the sum of d times the withheld binary outcomes. Contributions from inspected and already visible records cancel. The JSON includes the interval midpoint comparison. All reported trials are repeated simulations on one inventory.

**Scope matters.** Of the 426 genuinely unresolved declarations, 425 belong to eight agencies with no known outcomes. The test never scores or imputes the actual unknowns. It cannot validate transfer to those agencies. A declaration measures a reporting decision and establishes no harm or audit finding.

### Inspect the published figures

[Open the interactive study](https://claimtrace-audit.limingrui2.chatgpt.site/?study=uncertainty). The target control changes the decision threshold on a fixed comparison. The values in the table and downloaded chart use the same rows. From this directory, run `python3 figures.py --check` to compare computed results with the published panels. Run `node cover.mjs preview.png` with Chrome installed after installing the product’s pinned Playwright dependency to render the social preview. The readout uses the same numeric data as the study. The main experiment retains its own settings when the study closes.
