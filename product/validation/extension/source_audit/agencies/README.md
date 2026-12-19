# ClaimTrace · 2025 agency inventory check

This check covers material retrieved from agencies. The [archive comparison](../archive/README.md) separately tests 223 Commerce records and 55 provisional Education labels.

**No new case-level high-impact declarations were verified.** On 19 December 2026 the public [OMB release](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) still had 426 empty responses among 3,611 entries. We matched 203 of those entries at eight agencies. All 426 retain their original pending status.

| Original public evidence | Pending rows |
| --- | ---: |
| No high-impact column in the linked ED, GSA, NSF, PBGC or CFTC files | 142 |
| TVA displayed a category outside the 2025 OMB response set | 59 |
| Blank in the designated FCA and OSC worksheet cells | 2 |
| Commerce workbook unavailable for direct inspection | 223 |

The September 2025 [GSA plan, section 1.3](https://www.gsa.gov/super-intelligence/resources/ai-strategies-and-compliance-plan) identifies face matching as high-impact. OMB record 1714 covers several functions, including face matching. Its status remains open. Agency-wide statements and the narrower component finding are context for follow-up.

## Reproduce

Python 3.11+ needs only the standard library. The checker reads local files and makes no network requests.

1. Run `python3 -B verify.py` to check the anonymous ledger, its counts, unique row mappings and hashes.
2. Save the ten external files listed under `files` in [sources.json](sources.json) using the supplied filenames in a separate folder. Run `python3 -B verify.py --inputs ../inputs`. This checks source hashes before processing, finds every blank OMB record, matches 144 records across seven agency files, checks two FCA controls and compares TVA projections with saved browser digests. A changed source stops the check.
3. Optionally supply a fresh TVA table with `python3 -B verify.py --inputs ../inputs --tva ../inputs/TVA.json`. Open [TVA](https://www.tva.com/information/tva-ai-use-case-inventory) with no filter, wait for 59 rows, and save the following expression’s JSON output separately. Keep the header and displayed order.

```js
JSON.stringify(Array.from(document.querySelectorAll("table tr"), row =>
  Array.from(row.cells, cell => cell.innerText.trim().replace(/\s+/g, " "))))
```

TVA hashes cover compact UTF-8 JSON of visible cell text. The optional file enables a fresh full-table comparison. Without it the code checks the saved title and bureau digest plus title and category digests against OMB and the recorded row ordering. It cannot detect a subsequent change on the live page.

## Matching rules

[rows.csv](rows.csv) counts OMB and TVA records from one after the header. Other indices count logical CSV rows including headers or physical rows in the first worksheet. The [summary](summary.json) contains counts and checksums. Agency joins use all fields listed under `selection`, collapse whitespace and reject duplicate keys. For PBGC, differences in line breaks require removing whitespace in problem descriptions. FCA's missing-bureau marker is normalized to blank. The ED archive member bears a 2024 timestamp, so its contents establish the input OMB used, with no inference about a later assessment.

The manifest separates context documents from required files. Commerce's download required verification, so there is no workbook digest or agency-row claim. The ledger includes no names, titles, descriptions or contacts. Keep source files outside this package.
