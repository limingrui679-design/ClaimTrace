# Review whole agencies at a fixed verification budget

At 25 checks, a queue that protects the policy comparison before looking for high-impact declarations found **3.70** such records on average. Ranking by review score found **3.01**. At 50 checks that ordering reversed. Breaking review score ties uniformly instead of using a stable record key preserved the reversal. Maximizing the number found and minimizing uncertainty lead to different priorities.

| Selection rule | Found at 25 | Found at 50 | Found at 100 | Width left at 50 |
| --- | ---: | ---: | ---: | ---: |
| Influence | 1.09 | 2.17 | 4.82 | 5.23 |
| Review score | 3.01 | 6.57 | 14.82 | 5.32 |
| Outside rate | 4.13 | 6.06 | 13.12 | 8.30 |
| Protected rate | 3.70 | 6.01 | 12.97 | 5.29 |
| Random ties | 2.90 | 6.84 | 15.30 | 5.32 |
| Uniform draw | 3.13 | 6.26 | 12.52 | 9.88 |

## Constructing the holdouts

The [2025 federal inventory](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) has 3,160 known outcomes in the study frame, including 444 high-impact declarations. The [2024 inventory](https://github.com/ombegov/2024-Federal-Agency-AI-Use-Case-Inventory/tree/4a29d132291261d4829b187acd8af618e7295294) supplies comparison features. See the [original file URLs and digests](../../../public/research/federal-oversight/sources.json).

Of the 426 unknown outcomes, 425 arise in eight agencies with no declarations and one in FCA. We exclude FCA's two disclosed rows from both fitting and testing. We enumerate **all 7,070** ways to withhold exactly eight of the 32 fully labeled agencies totaling 425 cases, leaving 2,733 records in 24 other agencies to fit rates. A separate subset-counting recurrence confirms the enumeration. We fix all rankings before revealing withheld labels. No unknown declaration is used for scoring or fitted as a negative.

Each set has equal weight. Thirty agencies appear in at least one holdout. HHS and NASA never fit the size constraint and always contribute to training. The sets overlap, so these figures describe sensitivity to agency composition and provide no independent trial count. Agency declarations alone do not establish harmful outcomes.

## Comparing queues

The [original paired policies](../README.md) select 100 cases each from the full frame. For every record, `d` is the mixed policy's probability of selection minus the score policy's probability. The uncertainty width contributed by a held block after checking records is the sum of absolute `d` over the unchecked portion. Width uses units of expected cases. We independently calculate the endpoints from negative and positive changes and check that they enclose the true withheld contribution.

* **Influence** sorts by absolute `d`, then agency and key. It minimizes width at a fixed budget. **Review score** sorts by the original score then key.
* **Outside rate** estimates a declaration rate for each score in the training agencies. It adds ten pseudo-observations at the overall training rate before ranking. Equal rates use influence then key. **Protected rate** checks records with an absolute probability change above 0.5 first. It applies the same rate ranking within each tier.
* **Random ties** keeps the review score ordering and averages all permutations of the cutoff tie. **Uniform draw** averages all samples of that size. Both expected counts and widths use exact inclusion probabilities.

The eight unresolved agencies contain 223, 59, 56, 49, 17, 17, 3 and 1 records. A second analysis keeps the 3,210 masks within 50 transfers of that sorted size profile, measured by half the absolute difference summed across agencies. Protected and review score queues find 2.47 versus 2.06 at 25 checks and 3.50 versus 5.08 at 50. The closest size profile still differs by 18 transfers. Differences in agencies' reporting practices remain unknown.

## Reproduce

Run from this directory with standard-library Python 3.11 or later. The repository supplies the original study and a SHA-256-checked frame. The command recalculates all six rules and three budgets and compares the complete [results](results.json), including holdout frequencies, against the saved numbers. Omit `--check` to regenerate them.

```sh
python -B experiment.py --root /path/to/ClaimTrace --check
```
