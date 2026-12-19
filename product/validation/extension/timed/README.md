# Which checks should a second reader tackle first?

In a one-hour replay, sorting by initial votes produced **10.61 confirmed flags** on average. Sorting by influence produced **7.60** and covered **3.98 percentage points more of the weight in a comparison between two policies**. The choice depends on whether the next hour is for finding suspect claims or examining decisions on which the policies disagree.

[Compare queues](https://claimtrace-audit.limingrui2.chatgpt.site/?test=6.0) · [Inspect results](results.json) · [Verify the arithmetic](check60.py)

| Priority | Finished | Confirmed flags | False alarms | Policy weight reached |
|---|---:|---:|---:|---:|
| Most low votes | 18.38 | 10.61 | 0.66 | 52.38% |
| Largest selection gap | 17.40 | 7.60 | 1.07 | 56.35% |
| Most divided votes | 16.07 | 5.24 | 1.38 | 22.30% |
| Shuffled | 16.39 | 4.69 | 1.55 | 27.54% |

The first queue found more confirmed flags in 1,667 of 2,000 paired draws. The second found more in 50 and they tied in 283. At a fixed 15 reviews, the corresponding means were 9.44 and 7.15. At 30 and 120 minutes the same ordering held. Repeated draws reuse the same 60 statements. Counts describe sensitivity to assignment within this panel.

## A real clock and a simulated order

[Roitero et al., CIKM 2020](https://doi.org/10.1145/3340531.3412048) recorded ten judgments on each of 60 PolitiFact statements about COVID-19. There are 100 readers in ten disjoint panels. The six expert categories each have ten statements. We classify ratings 0 through 2 as low and 3 through 5 as higher. A flag is a low rating from a held-out reader. It counts as a hit when the expert also rated the statement low. The count of low expert labels reached regardless of the response appears separately as `reached`.

1. Select four people in each panel to screen all six of its statements. Count their low votes. Use a fresh shared permutation to break queue ties. Screeners never supply timed responses in the same draw.
2. Randomly order the six other readers once per panel. For each statement take the first with eligible timing. Reuse their actual response and elapsed time for all queues. None of the queues can see this time, the held-out response, the expert label, the source ID or the panel's category mix.
3. Charge the full recorded duration for each finished review and stop at the first check that would cross the limit. Prescreening is shared and outside the budget. The replay assumes recorded times and responses stay fixed when order changes. Logged page time may include interruptions.
4. Of 600 judgments, 598 have elapsed times. The median is 170.48 seconds and 27 exceed ten minutes. Keep these long records. A second run allows only the 502 single-access reviews whose endpoint and cumulative clocks agree within 11 ms. This leaves at least seven per statement before the role split. At one hour the first two queues now find 11.08 and 7.99 confirmed flags.

## What influence measures

Compare a top-12 policy with one that takes six leaders and draws six uniformly from the remaining 54. Let p(k) be the probability that an item falls within the first k after uniformly resolving tied votes. The two chances are p(12) and p(6) + (1 − p(6)) × 6/54. Influence is their absolute difference. The percentage shown is the fraction of total influence carried by finished checks. Reviewed items can still be misclassified. The experiment measures exposure to consequential cases, not how much uncertainty the reviewer actually resolved.

The [federal study](../README.md) has different tasks, labels and costs. This experiment tests the queue rule with real timing from another domain. It supplies no agency labor estimates or new federal declarations.

## Reproduce

Use Python 3.11–3.13, standard library only, in this folder.

```sh
python -B test_replay.py
python -B replay.py --check
python -B check60.py
```

The first command runs offline. The others download two pinned inputs into memory and verify both SHA-256 digests. The independent check reconstructs the one-hour results from rank coefficients and cumulative time using exact fractional weights. The signed deltas are influence minus score. A positive false-alarm delta means more errors. The p10 and p90 entries describe the draws, not population confidence intervals.

[Source release and attribution](https://github.com/KevinRoitero/crowdsourcingTruthfulness/tree/4c82057ae8565322eec1d4649175dad440ca4c68/CIKM2020) · [Rights](https://github.com/KevinRoitero/crowdsourcingTruthfulness/blob/4c82057ae8565322eec1d4649175dad440ca4c68/CIKM2020/RIGHTS.md). Authors' own material is covered by [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party content retains its own terms. This repository publishes the new queue analysis and aggregates only. It does not redistribute statements, participant identifiers or individual timings.
