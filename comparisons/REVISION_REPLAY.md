# Can a reviewer find revisions without seeing the new label?

[Interactive replay](https://limingrui679-design.github.io/ClaimTrace/revisions.html) · [336 comparisons](../showcase/revision-review.csv) · [Transition counts](revision-cells.json) · [Source manifest](revision-sources.json)

A reviewer has a copy of last month's AI inventory. In a new copy, the reviewer can see the case details and must choose which declarations to recheck. The historical files let us hide the updated declarations, rank the cases and then reveal the outcomes. This is a retrospective comparison of four rules. No model was trained and no review team was observed.

## What a 10% review finds

Take the first and last captures for each agency. Rounding up within each agency gives 147 reviews of 1,446 matched cases. One declaration became high-impact and five lost that designation.

| Priority | New high-impact found | Removed designation found | Total expected | Possible total | Chance of all six |
|---|---:|---:|---:|---:|---:|
| Random | 0.102 | 0.535 | 0.637 | 0–6 | 0.00012% |
| Previously high | 0.000 | 3.873 | 3.873 | 3–5 | 0% |
| Edited fields | 1.000 | 1.258 | 2.258 | 2–5 | 0% |
| Combined | 0.327 | 4.077 | 4.404 | 3–6 | 7.69% |

The choice depends on the cost of a miss. Combined captures the most changes in expectation at this budget. Its chance of finding the only new high-impact designation is 32.69%. Edited fields always catches that case in this replay. Four of the six changes occurred without an edit to any of the three fields we checked.

One agency accounts for the entire gain in expected discoveries from combining the signals compared with using previous status alone. In Homeland Security, the expected count rises from 0.873 to 1.654. In Environmental Protection it falls from 1 to 0.75. The other four agencies contribute no difference. Removing Homeland Security reverses the ordering at the same per-agency review rate. Six events give little basis for treating the ordering as transferable.

## Reconcile identities first

[Madison Alder's archive](https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83) tracks public copies of the 2025 federal AI use case inventories. Dates below are download dates in 2026. They do not establish when a decision changed. The 24 files cover every agency with more than one individual inventory in the pinned archive. Labor's first file lacks the declaration, Transportation's first file uses rights and safety criteria, NSF lacks the comparable field and OPM uses a different risk scale. The remaining 16 files cover six agencies.

| Agency | Capture dates | First → last rows | Same ID | Same ID, title and office | New / removed H | Alerts by position on linked cases |
|---|---|---:|---:|---:|---:|---:|
| Homeland Security | Jan 28, Jan 30, Feb 6, Jul 15 | 238 → 235 | 235 | 235 | 1 / 2 | 109 |
| Energy | Jan 30, Apr 13 | 340 → 340 | 340 | 340 | 0 / 2 | 2 |
| Education | Feb 8, Feb 9 | 77 → 77 | 77 | 77 | 0 / 0 | 0 |
| Environmental Protection | Feb 10, Apr 13, May 11 | 26 → 26 | 26 | 23 | 0 / 1 | 1 |
| NASA | Jan 30, Apr 2, May 20 | 425 → 412 | 408 | 404 | 0 / 0 | 2 |
| Veterans Affairs | Jan 30, Apr 13 | 367 → 367 | 367 | 367 | 0 / 0 | 196 |
| **All** | **6 endpoint pairs** | **1,473 → 1,457** | **1,453** | **1,446** | **1 / 5** | **310** |

We require a unique agency ID and unchanged title and office after case folding and whitespace normalisation. The federal comparison remains frozen. These agency copies supply no replacements for its 426 unknown declarations. New, missing or differently identified cases need separate reconciliation. Comparing on ID alone also yields six status changes, with seven additional pairs whose identity is less certain.

To benchmark spreadsheet differencing, assign each linked incoming record the designation at the same ordinal position in the earlier data rows. In 1,003 of 1,446 positions the earlier case ID differs. Of 310 binary change alerts, four correspond to linked changes and 306 are false alarms relative to the linkage rule. Two changes go undetected. A reorder in the Veterans Affairs files accounts for 196 false alerts.

As a sensitivity check, the ten consecutive pairs yield 2,359 linked case comparisons, six changes and 320 alerts on linked rows with a prior position. The full positional comparison before matching raises 322 alerts. Combined finds 4.392 changes in expectation for 240 checks. Cases recur across dates and three pairs appear in both views. The views overlap and must be analysed separately.

## How the review works

1. Treat H as high-impact. P means presumed high-impact but determined otherwise. Both P and N are non-high for this binary decision. A transition from H to P counts as a removal. The parser rejects blank or unrecognised declarations on case rows.
2. Give the ranking function exactly two inputs. The first is whether the prior declaration was H. The second is whether any of stage, stated problem or expected benefits changed after text normalisation. A change from blank to supplied text counts. Random uses neither signal. The two single-signal rules give one point for their signal. Combined adds both points.
3. Check the highest scores first within each file pair. Draw without replacement among cases tied at the cutoff. For a tie group of size N with K changes and r slots remaining, the probability of j hits is C(K,j) × C(N−K,r−j) / C(N,r). Add the changes above the cutoff. Convolve the exact distributions across independently drawn queues. The range is the support of this distribution. It reflects tie resolution only. The probability of finding every change is left blank for zero-event queues.
4. The same comparison runs at 1%, 5%, 10%, 20%, 50% and 100% of linked rows, rounded up per pair. Seven agency views, two horizons, six rates and four rules yield 336 summaries.

## Reproduce

Python 3.12, from the repository root. The offline replay uses the standard library and aggregate counts. It verifies both downloadable data and the interactive view's data.

```sh
python -B tools/federal_inventory/revision_replay.py
python -B -m unittest discover -s tools/federal_inventory -p 'test_revision_replay.py'
```

For the source audit, download the pinned public archive and run the two readers separately. The first checks all 24 file digests, reads the first worksheet using the existing XML reader and compares every transition cell. The second uses openpyxl, locates columns by header, and recomputes expected hits directly from each record's selection probability. Both read the first EPA file as Windows-1252 CSV. The repository publishes aggregate counts only.

```sh
curl -fL 'https://codeload.github.com/madialder/2025-federal-AI-use-case-inventory-log/zip/3d6767c54da02a05f8b705becf0a84ea01105e83' -o agency-captures.zip
python -B tools/federal_inventory/replay_sources.py agency-captures.zip
python -m pip install openpyxl==3.1.5
python -B comparisons/verify_revision_workbooks.py agency-captures.zip
```

The source check and review replay default to reading and comparing. To regenerate the aggregate outputs after inspecting a source change, pass `--write` first to [replay_sources.py](../tools/federal_inventory/replay_sources.py) with the pinned ZIP, then to [revision_replay.py](../tools/federal_inventory/revision_replay.py).
