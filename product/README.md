# Federal AI oversight

[**Live Demo**](https://claimtrace-audit.limingrui2.chatgpt.site/) · [Desktop](screens/desktop.png) · [Mobile](screens/mobile.png) · [Verification workflow](../.github/workflows/product.yml)

### Which follow-ups reduce uncertainty?

1. Start from the 2025 inventory of **3,586** eligible cases across 41 agencies. The high-impact field is unresolved for **426** cases. The comparison asks how different two review policies could be as those declarations become known.
2. Set **50 verifications**, a **five-check ceiling** and **50% exploration**. Only **35** checks fit across nine agencies. With the ceiling removed, all 50 fit across three agencies. The remaining interval width falls from **5.32022** to **5.10494**. Download the order to trace each selection.
3. In **Verification order**, choose 100 oversight slots and 50% exploration. With ten checks, targeting the most informative declarations leaves a width of **5.670**, versus **6.624** on average under random ordering. At 426 checks both widths reach zero.
4. Enter the [audit workspace](https://claimtrace-audit.limingrui2.chatgpt.site/#workspace) or the [Treasury comparison](https://claimtrace-audit.limingrui2.chatgpt.site/#treasury) and export a bundle. Run `npm run verify:bundle -- path/to/bundle.json` in the repository to verify the exported evidence locally.

Each unresolved label contributes the absolute gap between its inclusion probabilities under the two policies. Resolving it removes that much uncertainty regardless of its eventual value. These are policy comparisons on public records. The modeled ceilings describe hypothetical review capacity.

## Cost of an agency ceiling

Hold the budget and exploration share fixed. Each row gives checks assigned, agencies reached and residual uncertainty. The comparison shows when relaxing a ceiling changes who gets reviewed even after the queue fills. The reference is the same uncapped policy. All 36 choices are derived from the versioned queue records.

## From evidence to the screen

```mermaid
flowchart TD
    A["Federal inventory with unresolved labels"] --> B["Policy inclusion probabilities"]
    B --> C["Absolute probability gaps"]
    C --> D["Agency caps and ranked queue"]
    C --> E["Targeted and uniform follow-up"]
    D --> F["Interactive study and CSV"]
    E --> F
    G["Versioned public cases"] --> H["Audit workspace and bundle verifier"]
```

[Sampling and allocation code](../tools/federal_inventory/) · [Study data](../public/research/federal-oversight/) · [Inventory controls](../app/federal.tsx)

The numerical check rebuilds 72 comparisons, 36 capacity scenarios and 1,374 ordered selections. An independent allocation check takes the highest weights within each agency and merges the allowed lists. The browser verifies slot counts, series values, ten case entries, Treasury history and two exported bundles with the repository CLI.

The hosted application and `npm run build:public` use read-only mode. The regular local workflow keeps its writable workspace. The existing tests cover both modes. When Vite serves a CSV archive with HTTP gzip encoding, the browser check verifies the decoded CSV and the manifest separately authenticates the stored archive.

## Reproduce the public build

Run from the repository root with Python 3.12, Node.js 22, Bash and Google Chrome. The research checks use the committed public data and run offline.

```sh
python3 -B product/rebuild.py
python3 -B product/manifest.py
npm ci --prefix product --ignore-scripts
npm ci
npm run build:public
bash product/check.sh
```

The browser runs at 320, 390, 768, 1024 and 1440 pixels. The mobile and desktop runs exercise every decision control in the main study. Screenshots and the JSON report stay under `product/.artifacts/`.

Compare an existing release with the current checkout using `PRODUCT_URL=https://claimtrace-audit.limingrui2.chatgpt.site node product/browser.mjs`. The test fetches each public file and compares its bytes against the local copy. The [release manifest](https://claimtrace-audit.limingrui2.chatgpt.site/studies/release.json) identifies the study revision and gives SHA-256 digests for the runtime inputs and public data. The manifest excludes itself.

After an intentional study refresh, run `python3 product/rebuild.py --write`, review the changes, refresh digests with `python3 product/manifest.py --record` and repeat the checks. The default commands leave published inputs untouched.

<details>
<summary>Desktop and phone previews</summary>

[![Verification budgets, agency ceilings and the resulting review queue](screens/desktop.png)](https://claimtrace-audit.limingrui2.chatgpt.site/)

<img src="screens/mobile.png" alt="Federal AI oversight on a phone" width="310">

</details>

## What should a review queue optimize?

With 50 checks, the influence rule leaves the narrowest interval in the agency stress test. The original score uncovers more high-impact declarations. The two goals lead to different queues.

[Open the comparison](https://claimtrace-audit.limingrui2.chatgpt.site/?study=uncertainty) · [Data and method](validation/README.md) · [Recomputed results](validation/results.json)

## Does the best review queue change with the budget?

With 25 checks, the protected queue found 3.70 high-impact declarations on average versus 3.01 by score. With 50, score led 6.57 to 6.01. Randomizing score ties preserved the reversal.

Each of 7,070 tests hides eight whole agencies with 425 known declarations, matching the size of the missing agency block. Outside rates use 2,733 records from other agencies. The protected queue first checks large changes in selection probability, then follows those rates. Width measures remaining uncertainty in the expected difference between two policies.

The sets overlap. These trials cannot establish what the eight missing agencies would declare. Agency classifications alone cannot establish harm.

[Compare the results](https://claimtrace-audit.limingrui2.chatgpt.site/?replica=0.0) · [Reproduce the check](validation/replication/README.md) · [Aggregate results](validation/replication/results.json)

## What changes when reviews have the same time budget?

When matched records take twice as long, score finds 8.25 high-impact declarations per shift versus 4.00 for influence. Influence leaves less uncertainty in policy comparisons (10.34 versus 13.34 expected cases).

We split 3,158 known cases into four groups of eight agencies with no overlap. Each queue optimizes a 480-minute budget. Flat gives every check 10 minutes. Compare doubles the time for linked records. Search doubles it for unmatched ones. Both variable schedules give ambiguous links 24 minutes.

Minutes are assumptions. We froze six selections for 426 unresolved records. No later row-level labels were verified, so the pending groups have no score.

The [archive analysis](validation/extension/source_audit/archive/README.md) tests 55 provisional Education negatives separately. Both queues could still lead across all three cost schedules. The federal rows stay unchanged.

[Three agencies revised their declarations](validation/extension/source_audit/revisions/README.md). Among 665 unique matches, three DHS cases changed status. The lead for score survives those changes under a fixed queue order. [Varying the tie order](https://claimtrace-audit.limingrui2.chatgpt.site/?test=13.0) can reverse it in every cost schedule. This comparison uses 674 originally labeled cases.

[How well do the 497 controls cover Education?](https://claimtrace-audit.limingrui2.chatgpt.site/?test=14.0) Only two controls share a title with another record in their agency. None also share an office. We checked [four such records](validation/extension/source_audit/support/README.md) from SBA and PBGC using their reserved IDs. See how the range changes under [Flat](https://claimtrace-audit.limingrui2.chatgpt.site/?test=15.0), [Compare](https://claimtrace-audit.limingrui2.chatgpt.site/?test=16.0) and [Search](https://claimtrace-audit.limingrui2.chatgpt.site/?test=17.0) costs.

[Explore all 18 comparisons](https://claimtrace-audit.limingrui2.chatgpt.site/?test=0.0) · [Run the federal experiment](validation/extension/README.md) · [Replay recorded review times](validation/extension/timed/README.md) · [Inspect the federal results](validation/extension/results.json)

Run `python3 product/validation/extension/views.py --check` from the repository root with Python 3.11+ to compare every chart with the checked results. Omit `--check` to rebuild the views.
