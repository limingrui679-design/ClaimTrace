# How much do the archived declarations change the decision?

**Neither queue has a guaranteed advantage.** The [2025 OMB release](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) leaves 426 declarations blank. A [journalist’s archive](https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83) contains two copies of Education’s inventory with explicit negative declarations for 55 matching cases. Taking all 55 as negative leaves 371 unknown. The archive provides a sensitivity check. Only OMB can revise the federal release. Both copies cover the same inventory and count as one source.

## How many more high-impact cases could the score queue find?

Each cell gives the sharp range of discoveries by score minus discoveries by influence for the [fixed selections](../../frozen.csv). Negative values favor influence. Columns allow up to the indicated number of the 55 matched declarations to be wrong. Every range includes zero.

| Clock | 0 | 1 | 5 | 10 | 55 · original |
|---|---:|---:|---:|---:|---:|
| Flat | −7 to +37 | −8 to +37 | −12 to +37 | −17 to +37 | −37 to +37 |
| Compare | −36 to +32 | −37 to +32 | −38 to +32 | −38 to +32 | −38 to +32 |
| Search | −43 to +24 | −44 to +24 | −44 to +24 | −44 to +24 | −44 to +24 |

Flat narrows most because influence selects 30 of the 55 candidates while score selects none. Compare selects three by influence and one by score, including one shared case. Search selects one by influence alone.

For each clock, shared cases cancel. To attain the lower endpoint, assign a positive label to every unrestricted influence-only case and to as many influence-only candidates as the error budget permits. Assign zero to every other case. Reverse the roles to attain the upper endpoint. These constructions attain each endpoint separately. Different clocks can need different assignments. With 55 potential errors the original bounds return exactly. The queues stay fixed throughout.

**Which matches matter most?** Six of the eight same-office repeats appear in the flat influence queue alone. Treating those eight as unknown widens the range to −13…+37. [Inspect repeated titles](../support/README.md) · [Compare the four rules](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0)

## What the archive establishes

* **Education.** Both 8 and 9 February 2026 copies have 77 declarations, all explicitly negative. Among the 56 OMB blanks, 46 have multiple title matches. Adding the office leaves eight ambiguous. Requiring a nonempty matching benefits field as well gives 55 unique matches in both copies. Of these, 50 match literally across all three fields and five differ only in benefits whitespace. The comparison preserves case and punctuation. Internal identifiers and answers must agree across copies, with no reuse. One case remains unmatched. The [OMB mapping](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/blob/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Validation/data_sourcing_summary.md) uses the office function for the problem field, which makes it a poor discriminator.
* **Commerce.** The 30 January copy matches all 223 entries by ID, title, bureau and description. Of those, 198 have blank descriptions on both sides. The six-column workbook lacks the impact question.
* **Other agencies.** The 2 April GSA copy matches 49 titles and problem descriptions. The 12 February NSF copy matches 17 IDs, titles, bureaus and summaries. The archived GSA and both NSF layouts lack the impact field. The archive revision contained no additional individual inventories for the remaining pending agencies.

Dates refer to the archive’s 2026 download sequence. The [summary](summary.json) publishes aggregate counts, bounds and source digests. Source data and linkages stay in memory during replay.

## Reproduce

Run these commands here with Python 3.11 or newer. The offline check validates the two frozen inputs and enumerates every way of omitting one of the 56 Education cases. At least one common omission must reproduce all three clocks and all five budgets. This verifies arithmetic and joint feasibility. The tests also compare the formula with exhaustive binary outcomes and reject individually feasible clocks that require incompatible omissions.

```sh
python3 -B archive.py
python3 -B test_archive.py
```

For the independent linkage check, install Requests and run the command below. It verifies seven input hashes, reconstructs the matches from the federal CSV and the journalist’s archive in memory, and checks every aggregate against the published summary. Only this online step verifies the source text.

```sh
python3 -B archive.py --refresh
```
