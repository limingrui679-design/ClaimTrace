# How well do the linkage checks cover repeated titles?

**Only two of 497 matched revision records had a repeated title in the federal data.** Education had 46 such records among 55 archival matches. Under the flat time allowance, repeated titles account for 29 of the 30 cases that tighten the lower bound. Giving the eight same-office matches unknown status widens the score-minus-influence range from **−7…+37** to **−13…+37**.

[Results](support.json) · [Anonymous linkage ledger](links.csv) · [Revision controls](../revisions/README.md) · [Education archive](../archive/README.md)

Try the comparisons in the product. [Title frequencies](https://claimtrace-audit.limingrui2.chatgpt.site/?test=14.0) · [Flat costs](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0) · [Compare costs](https://claimtrace-audit.limingrui2.chatgpt.site/?test=16.0) · [Search costs](https://claimtrace-audit.limingrui2.chatgpt.site/?test=17.0)

## Where the controls apply

We classify each original record within its agency, before joining a workbook or consulting outcomes. We collapse whitespace and preserve case and punctuation. A title shared by several offices can still recur within one of them. Each row falls into the narrowest applicable category.

| Original federal record | Education pool | Education matches | Matched revision controls | Education cases selected by flat influence alone |
|---|---:|---:|---:|---:|
| Unique title | 10 | 9 | 495 | 1 |
| Repeated title, unique title and office pair | 38 | 38 | 2 | 23 |
| Repeated title and office pair | 8 | 8 | 0 | 6 |
| Total | 56 | 55 | 497 | 30 |

For the final category we searched all 3,586 public records for further controls. Of 13 such rows outside Education, two HHS rows lack benefits, two Justice rows share the same key and ID, and five Treasury rows share a key. The other four have distinct nonempty benefits within the group and unique agency IDs. We withheld the IDs, matched on title, office and benefits, required one match in each direction, then compared IDs.

| Agency document | Federal data records | Agency rows | Reserved IDs confirmed |
|---|---|---|---:|
| [PBGC CSV](https://www.pbgc.gov/sites/default/files/documents/pbgc-individual-reported-ai-use-cases.csv) | 2703, 2704 | 15, 16 | 2/2 |
| [SBA workbook](https://www.sba.gov/document/support-sba-ai-use-case-inventory/) | 2720, 2721 | 29, 30 | 2/2 |

These four rows represent two pairs in original-source copies. They test whether the join distinguishes records under the same title and office. They provide little evidence about later rewrites. PBGC has no high-impact column. All 426 federal blanks retain their original status.

## What depends on those links?

The two Education copies describe the same inventory. All 77 entries in each copy have negative declarations. Swapping two rows within that inventory would leave the sign unchanged. The uncertainty here is whether an original record belongs to that inventory at all. We progressively restrict which archival matches count as negative, allowing every other pending case either binary outcome.

| Education matches treated as negative | Cases | Flat | Compare | Search |
|---|---:|---:|---:|---:|
| All matches | 55 | −7…+37 | −36…+32 | −43…+24 |
| Exclude same-office repeats | 47 | −13…+37 | −36…+32 | −43…+24 |
| Unique titles only | 9 | −36…+37 | −36…+32 | −43…+24 |
| None | 0 | −37…+37 | −38…+32 | −44…+24 |

For each fixed queue pair, shared records cancel. Assigning positive declarations to every unrestricted influence-only row and zero elsewhere attains the lower endpoint. Reversing the roles attains the upper endpoint. Every range includes zero. The clocks use assumed review times.

## What about the remaining Education record?

[Check a rewritten description with and without row order](order_check/). A title and office unique in both files suggest one additional match. Treating it as negative narrows the Compare range from −36…+32 to −35…+32. With title and office held fixed as the match key, eight adjacent swaps produced unique alignments that conflicted with the earlier links. The extra match stays separate from the original analysis.

## Reproduce

From this directory, use Python 3.11 or newer.

```sh
python -B support.py
python -B test_support.py
```

The standard-library check verifies the frozen inputs and recomputes the table from the 101-row ledger, the revision panel and the original queues. The ledger covers every repeated title plus all Education rows. Federal records count from one after the header. Office and triple groups give the first federal record sharing the title and office, then also the benefits. A zero triple denotes absent benefits. A nonzero source row refers to the February 9 Education capture or the control document above. Worksheet rows and logical CSV records include headers in the numbering.

With Requests installed, run `python -B support.py --refresh` to rebuild the ledger in memory from the [OMB source](https://github.com/ombegov/2025-Federal-Agency-AI-Use-Case-Inventory/tree/06c7ebeef5b376524211042bd9673b2a7fefd3e3), [archived workbooks](https://github.com/madialder/2025-federal-AI-use-case-inventory-log/tree/3d6767c54da02a05f8b705becf0a84ea01105e83) and agency files. Changed inputs fail the hash check. The [revision replay](../revisions/README.md) separately verifies the 497 control links. Neither script changes the federal data.
