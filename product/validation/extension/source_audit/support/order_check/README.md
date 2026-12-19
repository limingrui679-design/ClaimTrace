# Does the last Education case match after a rewrite?

**One candidate survives removing worksheet order.** Federal data record 1502 and archive worksheet row 4 have the same title and office. The benefits text changed. The archive calls that case non-high-impact. Accepting the link as a sensitivity assumption narrows the Compare range for score minus influence by **one case**, from −36…+32 to −35…+32. Either queue could still win. The 426 official blanks and all six original selections stay fixed.

[Report](report.json) · [Anonymous field matches](classes.csv) · [Original 55 links](../../archive/) · [Duplicate-title controls](../)

## Which evidence supports the link?

1. Recover Education's original **worksheet order** from [the earlier published workbook](https://www.ed.gov/sites/ed/files/2024-09/GenAI%20use%20cases%20for%20AI%20Inventory_0.zip) and the [four-field mapping](../../agencies/rows.csv). The federal CSV uses a different order. The original 56 entries have no stable IDs. Compare them to the 77 archived entries, with the 8 and 9 February 2026 captures treated as one source. Both captures agree on physical row, ID, title, office, benefits and declaration.
2. Hide benefit descriptions, IDs and declarations from both matching rules. Collapse whitespace and preserve punctuation and case. Count every way of matching the 56 entries to an increasing subsequence of the 77. Using titles alone yields one complete alignment. Using titles and offices also yields one. Both reproduce all 55 previous three-field links when the benefits text is revealed. These are internal consistency checks on the same files.
3. Discard order altogether. Require a key to occur **once on each side**. Ten titles qualify, including the candidate and nine earlier links. A title plus office qualifies in 48 cases, including the candidate and 47 earlier links. This second rule abstains on all eight original same-office repeats.
4. Both rules point to earlier row 3 and archived row 4. The candidate appears as ED-0002 in both captures. Its description retains the Treasury download, reformatting and upload to the financial system. The new text adds a data-quality objective. The archived declaration applies to that version. No shared ID establishes that the original record had the same status.

## Can a unique alignment be wrong?

Yes. Swap every adjacent pair individually, keeping identities attached to the rows. The title-and-office rule produces **eight unique alignments that conflict with earlier links**. Keeping federal CSV order instead of recovering original worksheet order yields **zero** complete alignments under both keys. Position alone is unsafe even when a complete match appears unique. Neither federal sorting nor any adjacent swap changes the order-free matches.

| Match key | Table perturbed | Swaps | No complete alignment | Unique, conflicts with a prior link | Unique, consistent |
| --- | --- | ---: | ---: | ---: | ---: |
| Title | Original | 55 | 48 | 7 | 0 |
| Title | Archive | 76 | 45 | 7 | 24 |
| Title and office | Original | 55 | 51 | 4 | 0 |
| Title and office | Archive | 76 | 48 | 4 | 24 |

We also deleted the counterpart of each of the 55 prior links separately from the archive. Neither rule assigned a substitute to the affected record in these tests. The tests cannot rule out a replacement project with the same title and office. A deletion without replacement is an easier case.

## What does the candidate change?

Only Compare assigns the candidate to one queue alone, the influence queue. The ranges below count additional declarations found by score relative to influence under the existing time assumptions. The positive and negative scenarios keep the 55 previous links as negatives. The last column permits any one of the 56 provisional negatives to be wrong.

| Schedule | All open | 55 accepted, candidate open | Candidate negative | Candidate positive | Up to one error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flat | −37…+37 | −7…+37 | −7…+37 | −7…+37 | −8…+37 |
| Compare | −38…+32 | −36…+32 | −35…+32 | −36…+31 | −36…+32 |
| Search | −44…+24 | −43…+24 | −43…+24 | −43…+24 | −44…+24 |

## Reproduce

Run here with Python 3.11 or newer. The offline commands check the pinned ledgers, recompute the table and compare increasing-match counts against all subsets for 961 small sequence pairs. Numbers in each field of [classes.csv](classes.csv) denote equal values within that column across the two versions. Row numbers start at one and include headers. The archive-only negative indicator enters the scenario after matching.

```sh
python3 -B order_check.py
python3 -B test_order_check.py
```

For a separate source verification, run `python3 -B order_check.py --refresh` with Requests installed. Education returned HTTP 403 during a direct recheck. Use `python3 -B order_check.py --refresh --original-package /path/to/ED.zip` with a previously saved original package to fetch the other three files. Alternatively, place the four unchanged files below together and run `python3 -B order_check.py --inputs /path/to/files`. The script checks SHA-256 before parsing [the agency package](../../agencies/sources.json) and [the other three inputs](../../archive/summary.json). It reconstructs all equality classes and compares them byte for byte. No raw text or personal details enter the ledger.

- `ED.zip` from [Education](https://www.ed.gov/sites/ed/files/2024-09/GenAI%20use%20cases%20for%20AI%20Inventory_0.zip)
- `ombcsv.csv` from [the pinned federal CSV](https://raw.githubusercontent.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Data/2025_individually_reported_AI_use_cases.csv)
- `ED 260208 ai-inventory-2025-113183.xlsx` and `ED 260209 ai-inventory-2025-113183.xlsx` from [the archived 2025 inventories](https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83/2025%20inventories)
