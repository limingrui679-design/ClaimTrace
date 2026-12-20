# ClaimTrace

Follow a published claim from the source data to a decision, then rerun it when the source changes. ClaimTrace compares versioned CSVs, records the assumptions and exports an AuditBundle for independent reproduction.

[**Live Demo**](https://claimtrace-audit.limingrui2.chatgpt.site/) · [Architecture and checks](product/) · [Mobile view](product/screens/mobile.png) · [Explore federal inventory checks](https://limingrui679-design.github.io/ClaimTrace/) · [Run locally](HANDBOOK.md#quick-start)

**Federal AI oversight.** Try a five-check agency limit. See why only 35 of 50 checks can be assigned, then inspect the underlying records.

[![Verification budgets, agency ceilings and the resulting review queue](product/screens/desktop.png)](https://claimtrace-audit.limingrui2.chatgpt.site/)

![Targeted versus uniform follow-up for unresolved federal AI use-case declarations](showcase/comparison.png)

## Can one review queue fit three cost schedules?

[Choose a plan and download its records](https://limingrui679-design.github.io/ClaimTrace/shift.html). A 48-record queue designed for an eight-hour shift could take 968 minutes under a different cost assumption. One fixed queue fits all three schedules with **40 checks**. Requiring a proportional share of ambiguous links leaves room for **35 checks, including four ambiguous records**. [Compare label yields and tied choices on 32 agencies](comparisons/SHIFT.md).

[What if two records tie for the last slot?](https://limingrui679-design.github.io/ClaimTrace/lottery.html) Across four shifts, the score queue finds 30 high-impact declarations and the influence queue finds 13 with a fixed tie order. But in the first group the queues tie at one each. Under a common random order, Influence leads in 43.98% of orderings and Score in 20.94%. [Reproduce the paired comparison and later agency checks](comparisons/LOTTERY.md).

## Which revisions would a review queue catch?

[Compare four rules in the inventory replay](https://limingrui679-design.github.io/ClaimTrace/revisions.html). Across six agencies, the first and last archived files share 1,446 matched cases. Comparing by row would raise 310 alerts, including 306 false alarms. Matching on case ID, title and office reveals six high-impact status changes.

With 147 reviews, combining prior status and field edits catches **4.40 of six changes** on average. Checking edits first catches fewer changes overall (2.26), but always finds the only new high-impact case in this comparison. [How the replay works](comparisons/REVISION_REPLAY.md) · [Download the comparison](showcase/revision-review.csv)

## Where does one more verification matter most?

The federal inventory study compares two ways to assign limited oversight slots across 3,586 published use cases. There are 426 unresolved high-impact declarations. A declaration creates the most uncertainty where the two policies differ most in the probability of selecting that record.

With 100 review slots and 50% reserved for exploration, the initial range for the difference in expected high-impact cases spans 6.78 cases. Resolving 50 declarations in priority order leaves a 5.10-case range, versus 5.99 on average for 50 uniform checks. Both values describe a modelled verification decision on the public inventory. The study enumerates options across three review budgets and three exploration rates.

[72 verification scenarios](comparisons/verification-priority.csv) · [Ranking and comparison code](tools/federal_inventory/verification_priority.py) · [Federal inventory protocol](docs/federal-oversight-protocol.md) · [Oversight policy explorer](https://limingrui679-design.github.io/ClaimTrace/previous/)

## Can the agencies actually fill the verification queue?

With 50 checks and 50% exploration, a five-check agency limit fills 35 slots across nine agencies. The modelled uncertainty width falls from 6.78305 to 5.32022 expected cases. Removing that cap fills all 50 and leaves a width of 5.10494. [Inspect the comparison](https://limingrui679-design.github.io/ClaimTrace/#decision-audit) · [Reproduce](tools/federal_inventory/agency_capacity.py)

## Which review queue finds more declarations?

**[What if the review stops early?](comparisons/RELEASE_ORDER.md)** We compared 5,040 possible agency sequences. With one possible missing response, asking GSA and Commerce first limits the remaining uncertainty to 63 discoveries after two requests. Starting with Commerce and Education leaves up to 67.

**[Which agency should we check first?](product/validation/extension/source_audit/joint/)** Of 426 missing declarations, 173 can change the discovery gap under at least one review schedule. With one complete agency release, GSA reduces the widest range most. With two, Commerce and Education together do better than any pair including GSA.

**[Do archived labels change the decision?](https://claimtrace-audit.limingrui2.chatgpt.site/?test=9.0)** Two copies of Education’s inventory agree on 55 provisional negatives. Accepting them shrinks the equal-time range for additional discoveries by score from −37…+37 to −7…+37. Either queue could still win. [Allow matching errors](https://claimtrace-audit.limingrui2.chatgpt.site/?test=10.0) · [Read the linkage checks](product/validation/extension/source_audit/archive/README.md)

**[What if titles repeat?](https://claimtrace-audit.limingrui2.chatgpt.site/?test=14.0)** Titles repeat for 46 of 55 Education matches and only two of 497 matches in three other agencies’ revised inventories. Leaving the eight same-office repeats unresolved moves the lower bound from −7 to −13. [Change the matching rule](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0) · [Check four records against hidden IDs](product/validation/extension/source_audit/support/README.md)

**[One hour with a second reader](https://claimtrace-audit.limingrui2.chatgpt.site/?test=6.0)** · A separate fact-checking study uses 598 timed judgments on 60 statements. Ranking by initial votes produced 10.61 confirmed flags per simulated hour versus 7.60 for influence. Influence reached 3.98 percentage points more of the weight in the policy comparison. [Replay both clocks](product/validation/extension/timed/README.md)

**[Agency records](product/validation/extension/source_audit/agencies/README.md)** · We matched 203 of 426 pending declarations to eight agencies’ own materials. None provided a new case-level determination under the 2025 definition.

**[Can a tie change which rule wins?](https://claimtrace-audit.limingrui2.chatgpt.site/?test=4.0)** For 3,158 labeled records across 32 agencies, we counted every queue that matched both the optimal objective and the number of checks. When finding an unmatched case takes twice as long, score finds more high-impact declarations in 70.22% of independently paired optimal selections. Influence leads in 20.21% and 9.57% are level. [Inspect the calculation and pending cases](product/validation/extension/).

## Reproduce

```sh
python tools/federal_inventory/verification_priority.py
python -m unittest discover -s tools/federal_inventory
```

[CDC revision case](public/cases/cdc-places-depression/README.md) · [Case catalog](docs/CASE_CATALOG.md) · [Installation and product handbook](HANDBOOK.md) · [Development documentation](docs/README.md)
