# Can another release resolve the 426 blank declarations?

[**Prioritize the next disclosure**](joint/) · Among 426 blanks, 173 can affect the difference in discoveries between the frozen queues. The joint analysis locates these rows, ranks whole-agency follow-ups and computes the exact evidence needed for either rule to lead under all three time assumptions.

The [follow-up at eight agencies](agencies/README.md) traces 203 of the 426 cases back to the original agency materials. A [separate archival check](archive/README.md) matches the remaining 223 in a copy of the Commerce inventory. That file omits the classification. Two Education copies yield 55 provisional negative declarations among the original 203. Only the sensitivity analysis uses those labels.

**All 426 stay open.** Every pending case has a unique five-field match in both OMB files for 2025. The high-impact cell is empty in both formats. These are two encodings of one release. Their agreement checks extraction and linkage. It provides no independent outcome.

| What OMB recorded for the agency | Agencies | Pending |
| --- | --- | ---: |
| No mapped high-impact field | DOC 223, ED 56, GSA 49, NSF 17, PBGC 17, CFTC 3 | 365 |
| Field mapped but empty across the agency | TVA 59, OSC 1 | 60 |
| One blank among three records | FCA | 1 |

The [OMB source mapping](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/blob/06c7ebeef5b376524211042bd9673b2a7fefd3e3/Validation/data_sourcing_summary.md) documents the field available at collection time. FCA-0004 is the single pending Farm Credit Administration case. The other two cases have explicit declarations. An agency total of zero cannot distinguish a blank from an explicit negative.

## Two shortcuts tested

**Linking by agency, ID and title.** This leaves 46 Education records with multiple workbook matches. Using the original problem and benefits as well resolves each identity. The [row ledger](records.csv) lists the one-based CSV data record (header excluded), physical worksheet row (header on row 2), match count for the shorter key and SHA-256 fingerprint for the full key. The last two columns preserve the empty source cells. No contact fields are included.

**Treating last year's answer as this year's label.** The [2024 question](https://github.com/ombegov/2024-Federal-Agency-AI-Use-Case-Inventory/tree/4a29d132291261d4829b187acd8af618e7295294) asked about rights and safety. The [2025 question](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3) asked about high impact. Only 77 pending records link by a unique normalized agency and title across years. All 77 previously said “Neither.” Another 48 have ambiguous links, and 301 have no match.

We tested the shortcut on the 972 cross-year links with disclosed 2025 outcomes. Among 760 previously marked “Neither,” 8 later reported high impact. Even restricting to the 359 links with reported purpose-token Jaccard similarity of at least 0.45, two did so. Of 203 previous rights or safety cases, 174 later reported high impact. Nine other links had less specific prior answers. These comparisons describe linked records. Changes in scope or wording may contribute to disagreement. The observed counts do not estimate the missing agencies' rates.

## How reliable are the Education links?

[Read the repeated-title audit](support/README.md) or [change which matches count](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0). We checked all 3,586 public records for examples where a title repeats within one office. Two pairs outside Education had unique IDs and distinct descriptions. All four matches passed an ID check. These original-source checks and the [later release panel](revisions/README.md) answer different questions. The agency copies test whether text resolves a duplicate. The revisions also test what happens after an agency edits a record.

## Verify from the repository root

Python 3.11+ with the standard library is sufficient.

```sh
python3 -B product/validation/extension/source_audit/verify.py
python3 -B product/validation/extension/source_audit/verify.py --refresh
```

The first command runs offline. It checks the frozen inputs, the row ledger and the comparisons in [audit.json](audit.json). The second re-fetches four commit-pinned files, verifies their SHA-256 digests, independently joins both 2025 formats, checks the original classifications at the saved cross-year record numbers and compares the rebuilt ledger byte for byte. It holds upstream data in memory. Add `--write` to the second command only to regenerate the two audit files. A later inventory belongs in the [frozen follow-up procedure](../README.md#pending-verification).
