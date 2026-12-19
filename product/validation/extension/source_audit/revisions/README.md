# Do later agency declarations change the comparison?

Three agencies published revised workbooks for the same reporting year. Of 674 eligible cases, **665 matched and three switched high-impact status**. All three changes appear in the Department of Homeland Security update. Nine later outcomes remain unresolved. These revisions leave the score queue ahead under ClaimTrace’s fixed tie rule. Other equally optimal queues can reverse the ranking.

[Official DHS workbook](https://www.dhs.gov/sites/default/files/2026-07/26_0612_mgmt_cx_2025-june-update-dhs-ai-use-case-inventory.xlsx) · [EPA workbook](https://www.epa.gov/system/files/documents/2026-01/epas-2025-ai-use-cases-all-use-cases.xlsx) · [NASA workbook](https://www.nasa.gov/wp-content/uploads/2023/09/omb-individual-use-case-report-publishable-20260513.xlsx) · [Results](summary.json) · [Audit ledger](panel.csv)

## What changed?

Each row identifies the one-based data record in the [federal CSV](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/blob/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv) and physical worksheet rows, including headers. P means presumed high-impact and subsequently determined not high-impact. H means high-impact and N means not high-impact. Only H counts as a discovery.

| Public case ID | Federal record | First DHS sheet | Updated DHS sheet | Declaration |
|---|---:|---:|---:|---|
| DHS-2415 | 43 | 107 | 136 | H → P |
| DHS-365 | 95 | 118 | 137 | H → P |
| DHS-2400 | 193 | 77 | 202 | N → H |

The second case kept its ID, title and reporting office while its problem and benefits text changed. Both other cases retained all five original identity fields and office. The sources record agency decisions. They do not explain the causes of the revisions or establish whether an application caused harm.

## How coverage affects the conclusion

We selected every noncommercial individual workbook series in the [pinned archive](https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83) with a capture after the [April 13, 2026 OMB summary](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3). We took the earliest and last XLSX in each series. Dates indicate archive captures. Agencies may have posted the files earlier.

| Agency | First → last capture in 2026 | Original eligible | Matched later | Original H retained | Later H matched |
|---|---|---:|---:|---:|---:|
| DHS | Jan 28 → Jul 15 | 238 | 235 | 55/55 | 54 |
| EPA | Apr 13 → May 11 | 26 | 26 | 1/1 | 1 |
| NASA | Jan 30 → May 20 | 410 | 404 | 1/1 | 1 |

The original public analysis frame excludes 18 withheld records at these agencies. All 674 eligible rows matched the early workbooks and agreed in all three declaration categories. In each agency, both sides must have a unique ID and identical title and office after collapsing whitespace. The join does not use outcomes. No record is reused. Both spelling variants of P follow [OMB’s recodings](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/blob/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Validation/data_standardization_report.md).

Among the 665 later matches, 662 agreed. Retaining the entire 674-row denominator gives **3 to 12 possible binary changes**. All nine unlinked cases originally had negative declarations. The [results](summary.json) break down attrition by agency, original review score and the original 2024–2025 link status. All three changes had review score 2. These agencies account for 674 of 3,160 known rows, with 55 of their 57 initial positives at DHS. There is no basis here to extrapolate to agencies with missing declarations. All 426 pending rows stay unchanged.

| Alternative linkage within agency | Later matches | Original H matched | Changes visible |
|---|---:|---:|---:|
| Literal ID, title, problem, benefits and office | 386 | 51 | 2 |
| Unique title | 662 | 55 | 3 |
| Title, office and nonempty benefits, as in the Education check | 497 | 51 | 2 |
| Unique ID with title and office confirmation | 665 | 57 | 3 |

The text-only joins hide IDs until after linkage. Each accepted match agrees with the reserved ID. The Education rule misses one revision while retaining two offsetting changes. A stable aggregate count can therefore conceal a change in which cases qualify. This result tests the rule on these agencies only.

[Breaking down the 497 controls](../support/README.md) reveals a gap. Only two controls have a repeated title and neither repeats within the same office. The separate [Education comparison](https://claimtrace-audit.limingrui2.chatgpt.site/?test=14.0) tests whether the conclusion depends on that distinction.

## Can different queues still win?

The [existing optimizer](../../experiment.py) gets one modeled 480-minute shift per rule over all 674 original cases. It uses the original score, historical link status, full-frame influence and key. We never replace a case whose later status is missing. Positive values are extra high-impact declarations found by score relative to influence.

| Cost schedule | Checks per rule | Original difference | Later, fixed key | Later, any tied optimum | Assignments allowing either leader |
|---|---:|---:|---:|---:|---:|
| Flat | 48 | +10 | +10 to +11 | −1 to +21 | 8 / 512 |
| Compare | 51 | +9 | +8 to +9 | −8 to +18 | 512 / 512 |
| Search | 60 | +3 | +4 | −19 to +17 | 512 / 512 |

For fixed queues, common rows cancel. To bound the effect of ties, we first solve the known rows at each residual time allowance and retain both hit extremes among subsets tied on objective and check count. Each possible subset of the nine unresolved cases has a cost and gain. Combining it with the corresponding residual optimum identifies every eligible choice before assigning outcomes. We then evaluate all 512 binary assignments, using the **same labels for both rules**. The rules may select different tied optima. Counts measure feasibility across assignments, without probabilities or assumptions about missingness. A separate test compares this calculation with brute force on 160 small instances.

## Reproduce

From this directory run the following with Python 3.11 or later. Both checks are offline and use the standard library. The first verifies digests and recalculates the analysis from the frozen frame and ledger.

```sh
python3 -B revisions.py
python3 -B test_revisions.py
```

With Requests installed, `python3 -B revisions.py --refresh` downloads the pinned archive and OMB sources and reconstructs every linkage. The `--official` option includes this step and checks all three agency workbooks against their original digests and archived projections. On 19 December 2026 the official EPA and NASA workbooks matched the archived bytes. DHS had different file bytes and identical analysis fields. Changed source files fail the check. The code keeps full workbooks in memory, and the ledger omits names, descriptions and contacts.

Run `python3 -B check_tiers.py` here for an independent offline check of all three schedules. It reconstructs inclusion probabilities with exact fractions and enumerates feasible numbers of reviews at each price. For every optimal allocation it counts the lowest and highest possible hits among ties at each cutoff, assigning the same nine missing outcomes to both queues in each of 512 scenarios. It compares all fixed-key and tie-sensitive results with [the published clocks](summary.json) using only the standard library, the frozen frame and [the ledger](panel.csv).
