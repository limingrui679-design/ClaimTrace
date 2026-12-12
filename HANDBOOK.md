<p align="center">
  <img src="public/og.png" alt="ClaimTrace — versioned evidence and decision audit" width="100%">
</p>

<h1 align="center">ClaimTrace</h1>

<p align="center">
  <strong>See which conclusions and decisions change when the underlying data is revised.</strong>
</p>

<p align="center">
  <a href="https://github.com/limingrui679-design/ClaimTrace/actions/workflows/claimtrace-ci.yml"><img src="https://github.com/limingrui679-design/ClaimTrace/actions/workflows/claimtrace-ci.yml/badge.svg" alt="ClaimTrace CI"></a>
  <a href="https://github.com/limingrui679-design/ClaimTrace/actions/workflows/codeql.yml"><img src="https://github.com/limingrui679-design/ClaimTrace/actions/workflows/codeql.yml/badge.svg" alt="CodeQL"></a>
  <a href="https://github.com/limingrui679-design/ClaimTrace/releases/latest"><img src="https://img.shields.io/github/v/release/limingrui679-design/ClaimTrace?color=0b8f79" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/limingrui679-design/ClaimTrace?color=3074a7" alt="MIT License"></a>
  <a href="package.json"><img src="https://img.shields.io/badge/TypeScript-5.9-3178c6?logo=typescript&logoColor=white" alt="TypeScript 5.9"></a>
</p>

<p align="center">
  <a href="https://claimtrace-audit.limingrui2.chatgpt.site"><strong>Live read-only demo</strong></a>
  · <a href="#end-to-end-workflow">Workflow</a>
  · <a href="#quick-start">Quick start</a>
  · <a href="docs/README.md">Documentation</a>
  · <a href="docs/CASE_CATALOG.md">Case catalog</a>
  · <a href="CONTRIBUTING.md">Contributing</a>
</p>

A team allocates resources using a ranking. When the source updates its numbers, the team needs to know whether the same group still ranks first and whether the allocation rule still selects it. ClaimTrace matches records across CSV versions, reruns the original calculation, and follows the result through to the decision that used it.

The CDC PLACES case lets you follow a revision in county-level estimates of adult depression from the original source tables through the cleaned data, claim and decision. Open the case in the browser to inspect the changed records, or export an AuditBundle so a colleague can repeat the calculation and verify the result. [Explore the CDC case](public/cases/cdc-places-depression/README.md)

<table>
  <tr>
    <td align="center"><strong>10</strong><br>reproducible cases</td>
    <td align="center"><strong>181 / 181</strong><br>automated checks</td>
    <td align="center"><strong>64 / 64</strong><br>benchmark scenarios</td>
    <td align="center"><strong>512</strong><br>property trials</td>
  </tr>
</table>

The public demo opens the ten bundled cases. To compare your own files, run the local workspace using the quick start below.

**Federal AI oversight.** Compare 100 ranked reviews with a mixed design. In the archived 2025 disclosures, reserving 25 random slots gives all 3,586 eligible cases a chance of review while retaining 22.73 of the ranked queue’s 24 expected declared high-impact cases. [Oversight decision and case data](docs/federal-oversight.md)

[Compare federal review budgets](https://limingrui679-design.github.io/ClaimTrace/) · [Independent snapshot reconciliation](comparisons/README.md)

<details>
<summary><strong>Table of contents</strong></summary>

- [Why ClaimTrace](#why-claimtrace)
- [End-to-end workflow](#end-to-end-workflow)
- [See it in action](#see-it-in-action)
- [Quick start](#quick-start)
- [Core capabilities](#core-capabilities)
- [Reproducible case portfolio](#reproducible-case-portfolio)
- [Architecture](#architecture)
- [Verification](#verification)
- [Trust boundary](#trust-boundary)
- [Documentation](#documentation)
- [Contributing](#contributing)

</details>

Open a sum or mean stability claim to see the fewest record updates that could move it outside its tolerance. In the eight-county CDC PLACES case, the complete refresh stays inside the 2% band. Refreshing two counties alone would cross the lower boundary. The workspace identifies the keys for review and exports the witness with both snapshot hashes. [Method and real-data comparisons](docs/EVALUATION.md#minimum-partial-refresh-witness).

Open the Treasury case to see when the curve crossed its stability band and download the full daily audit. Run `npm run audit:history` to reproduce it. On the nine selected U.S. Treasury maturities, both ends of October 2025 met the existing 10% stability tolerance. The mean crossed the band on 10 of the 22 published October dates. The [daily audit and field definitions](docs/EVALUATION.md#dated-tolerance-history) show when each crossing began, when the curve returned, and which dates remained comparable.

## How much can missing federal declarations change the ranking?

For the federal AI inventory, the same unresolved high-impact status must apply under every review policy. The sensitivity analysis uses the difference between a case’s two selection probabilities to bound the expected yield gap. For a specified number of positive declarations among the unknowns, sorting the probability differences gives attainable endpoints.

Of the 3,586 eligible records, 426 have unknown status. With 100 reviews, allocating 50 to score ranking and 50 to stratified exploration yields 0.28–7.06 fewer expected high-impact cases than pure score ranking across all possible binary assignments to the unknown declarations. The [oversight study](docs/federal-oversight.md) also measures the agency coverage gained by exploration. [Paired sensitivity results](comparisons/unknown-sensitivity.csv) · [Calculation](tools/federal_inventory/unknown_sensitivity.py)

## Why ClaimTrace

Most diff tools answer **what changed in the data**. ClaimTrace continues the chain:

- Is the analytical claim still supported?
- Did the executable action change?
- If the action is unchanged, does refreshed evidence still require a new sign-off?
- Can another reviewer reconstruct the snapshots and rerun the result from the exported package?

| Common failure | ClaimTrace control |
|---|---|
| Row order looks like record change | Versions align by a user-selected primary key. |
| A metric loses its sample and source | Evidence retains keys, physical lines, fields, denominators, and snapshot hashes. |
| A threshold appears authoritative without provenance | Value, unit, source, rationale, confirmer, and confirmation time are rule content. |
| Zero baselines, ties, or missing groups silently pass | Explicit edge states route unsupported comparisons to review. |
| Refreshed evidence inherits stale approval | Stable claim-result and decision identities invalidate old release state. |
| An export trusts its own stored answers | Verification reconstructs snapshots and reruns claims, decisions, lineage, reviews, and summaries. |

## End-to-end workflow

<p align="center">
  <img src="docs/readme/evidence-chain.svg" alt="ClaimTrace pipeline from source data to a verified AuditBundle" width="100%">
</p>

The compact path above is the reviewer-facing workflow. The complete state-transition graph remains available below for implementers and auditors without taking over the default README view.

<details>
<summary><strong>Open the complete claim and decision-state flow</strong></summary>

```mermaid
flowchart TD
    A["1 · Evidence · catalog case or two local CSV versions"] --> B["2 · Snapshots · validate schema, key, encoding, and hashes"]
    B --> C["3 · Keyed diff · added · removed · modified · unchanged"]
    C --> D["4 · Governed claims · formula · cohort · denominator · threshold"]
    D --> E{"5 · Claim status"}
    E -->|"testable"| F["Bind exact claim-result identity"]
    E -->|"unresolved"| G["Bind unresolved result · block release · request review"]
    F --> H["6 · Decision recomputation · outcome · recommendation · feasible set"]
    G --> H
    H --> I{"Decision status"}
    I -->|"action changed"| J["DECISION_CHANGED"]
    I -->|"evidence changed"| K["RESIGN_REQUIRED"]
    I -->|"stable"| L["SUPPORTED"]
    I -->|"unresolved"| R["REVIEW_REQUIRED · release blocked"]
    J --> M["7 · Local review chain · append-only · explicitly unauthenticated"]
    K --> M
    L --> M
    R --> M
    M --> N["8 · Canonical AuditBundle · snapshots · diffs · claims · decisions · reviews"]
    N --> O{"9 · Independent rerun"}
    O -->|"PASS"| P["Verified JSON + HTML · optional previousBundleHash link"]
    O -->|"FAIL"| Q["Reject export · surface failed checks"]
```

</details>

ClaimTrace never treats an unchanged recommendation as inherited approval. `DECISION_CHANGED` means the executable action identity changed; `RESIGN_REQUIRED` means the action stayed the same while its evidence, policy, or bound result identity changed. JSON and HTML are emitted only from independently reverified AuditBundles, while local review names, times, authorization, and signatures remain explicitly unverified.

## See it in action

<p align="center">
  <img src="docs/claimtrace-demo.gif" alt="ClaimTrace real-browser walkthrough" width="100%">
</p>
<p align="center"><em>Real Chromium walkthrough of the compiled read-only reviewer path.</em></p>

The [public demo](https://claimtrace-audit.limingrui2.chatgpt.site) executes all ten committed cases without accepting data uploads or creating sign-off records. Run the repository locally to import CSV versions, define claims, record local review state, and generate verified exports.

## Quick start

Requires Node.js 22.13 or newer.

```bash
git clone https://github.com/limingrui679-design/ClaimTrace.git
cd ClaimTrace
npm ci
npm run dev
```

Open the local URL printed by Vite. For the first guided audit, see [Getting started](docs/GETTING_STARTED.md).

<details>
<summary><strong>CSV and export limits</strong></summary>

The local workspace accepts UTF-8 and BOM-marked UTF-8/UTF-16 CSV files, rejects malformed quote boundaries, and requires the same exact case-sensitive column set across versions. Each imported CSV is limited to 10 MiB before reading. Verified JSON and HTML export embed up to 500 KB of raw data per snapshot; larger files can be analyzed locally, but detached raw-file verification is not implemented.

</details>

## Core capabilities

| Layer | What is governed | Terminal evidence |
|---|---|---|
| Versioned snapshots | Encoding, strict CSV dialect, schema, primary key, raw and normalized SHA-256 | Added, removed, modified, and unchanged keyed records |
| Analytical claims | Formula, filters, denominator, point or reported-interval threshold provenance, evidence scope | `SUPPORTED`, `WEAKENED`, `REVERSED`, `UNTESTABLE`, or `REVIEW_REQUIRED` |
| Decision impact | Action identity, feasible options, recommendation, assumptions, constraints, stability | `DECISION_CHANGED`, `RESIGN_REQUIRED`, or review state |
| Local review | Target result, disposition, note, previous-record hash, explicit assurance fields | Hash-chained but unauthenticated review record |
| Portable export | Snapshots, diffs, claims, decisions, lineage, reviews, summaries, canonical root | Independently verified AuditBundle JSON and matching HTML report |
| Cross-bundle history | Exact predecessor root | Verifiable `previousBundleHash` chain when prior bundles are retained |

See the [evidence model](docs/EVIDENCE_MODEL.md) for the complete object and identity contracts.

## Reproducible case portfolio

<p align="center">
  <img src="docs/readme/case-landscape.svg" alt="Ten reproducible cases with their primary key, executable method, checks, committed result, downstream action, demonstrated capability, and evidence boundary" width="100%">
</p>

| Deterministic stress fixtures | Provenance-bound public data |
|---|---|
| Business operations | World Bank life expectancy |
| Financial risk | USDOT transit operations |
| Population health with verified upstream lineage | U.S. Treasury yield curve |
| Spatial planning | CFPB complaints · CDC PLACES · ONS housing affordability |

Synthetic fixtures isolate controlled failure modes. Public-data cases retain pinned publisher responses, licenses, transformations, hashes, limitations, expected results, and verified bundles. The diagram reports committed regression expectations for these exact snapshots—not generalized accuracy or real-world impact—and makes each case's method, capability, and evidence boundary visible. These cases are descriptive demonstrations, not client projects, representative studies, or causal evaluations.

Open the [case catalog](docs/CASE_CATALOG.md) for primary keys, audit questions, artifact anatomy, and direct links to every case pack.

## Architecture

<p align="center">
  <img src="docs/readme/system-architecture.svg" alt="ClaimTrace local-first system architecture" width="100%">
</p>

| Directory | Responsibility |
|---|---|
| `app/` | React views and browser workflow orchestration |
| `src/core/` | Deterministic snapshots, statistics, claims, decisions, governance, integrity, and evidence export |
| `src/cases/` | Ten executable case specifications and shared runtime |
| `public/cases/` | Generated, self-contained case packs loaded by the browser |
| `benchmarks/` | Independent labels, controlled scenarios, and committed results |
| `tests/` | Unit, integration, property, built-artifact, and Chromium verification |
| `tools/` | Deterministic generators, source refresh, documentation check, benchmark, and release helpers |
| `docs/` | Guides, concepts, case catalog, evaluation, security, and release evidence |

The UI renders canonical core results; it does not own audit truth. Read the [architecture](docs/ARCHITECTURE.md) and [development guide](DEVELOPMENT.md) for module and workflow details.

## Verification

The committed `v0.11.0` verification record includes:

<table>
  <tr>
    <td align="center"><strong>166</strong><br>unit + integration</td>
    <td align="center"><strong>3</strong><br>build + release</td>
    <td align="center"><strong>2</strong><br>Chromium flows</td>
    <td align="center"><strong>10 / 10</strong><br>verified bundles</td>
  </tr>
  <tr>
    <td align="center"><strong>96.83%</strong><br>statements + lines</td>
    <td align="center"><strong>78.98%</strong><br>branches</td>
    <td align="center"><strong>99.39%</strong><br>functions</td>
    <td align="center"><strong>0</strong><br>known npm vulnerabilities</td>
  </tr>
</table>

Run the complete local gate:

```bash
npx playwright install chromium
npm run ci
npm audit --omit=dev
npm audit
```

Verify a committed AuditBundle without opening the browser:

```bash
npm run verify:bundle -- public/cases/cdc-places-depression/evidence-package.json
```

Use `npm run verify:chain -- bundle-1.json bundle-2.json` for a chronological bundle history. The versioned [JSON Schema](schemas/claimtrace-audit-bundle-2.6.0.schema.json) checks the interchange structure; the [CLI verifier](docs/VERIFY_BUNDLES.md) additionally reconstructs snapshots and recomputes claims, decisions, lineage, reviews, summaries, section hashes, and the canonical root.

The gate now includes local documentation-reference validation in addition to linting, type checking, deterministic generation, benchmarks, build checks, browser flows, and coverage. See [Evaluation](docs/EVALUATION.md) and [Release verification](docs/RELEASE_VERIFICATION.md) for the exact evidence and interpretation limits.

## Trust boundary

| Demonstrated by committed artifacts | Not demonstrated |
|---|---|
| Tamper-evident internal consistency | Authenticated reviewer identity |
| Deterministic claim and decision recomputation | Trusted timestamps or digital signatures |
| Local review-state propagation | Durable multi-user authorization or revocation |
| Public-data cleaning lineage | Publisher truth, institutional adoption, or domain validity |
| Reproducible prototype evaluation | Production deployment or real-user impact |

Review records explicitly declare `LOCAL_UNVERIFIED`, `LOCAL_CLOCK_UNVERIFIED`, `SELF_ASSERTED`, and `NONE` for identity, time, authorization, and cryptographic signature. Read [Security](docs/SECURITY.md), [Limitations](docs/LIMITATIONS.md), and the proposal-only [Roadmap](docs/ROADMAP.md) before extending these claims.

## Documentation

| Need | Entry point |
|---|---|
| Run a first audit | [Getting started](docs/GETTING_STARTED.md) |
| Browse all cases | [Case catalog](docs/CASE_CATALOG.md) |
| Understand objects and identities | [Evidence model](docs/EVIDENCE_MODEL.md) |
| Verify JSON bundles and linked histories | [Bundle verification](docs/VERIFY_BUNDLES.md) · [JSON Schema](schemas/claimtrace-audit-bundle-2.6.0.schema.json) |
| Inspect modules and data flow | [Architecture](docs/ARCHITECTURE.md) |
| Reproduce quality evidence | [Evaluation](docs/EVALUATION.md) · [Release verification](docs/RELEASE_VERIFICATION.md) |
| Review security and non-goals | [Security](docs/SECURITY.md) · [Limitations](docs/LIMITATIONS.md) |
| Develop or contribute | [Development](DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) |
| Navigate everything | [Documentation hub](docs/README.md) |

## Contributing

Focused bug reports, evidence-model proposals, accessibility improvements, documentation fixes, and bounded reproducible cases are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md), follow the [Code of Conduct](CODE_OF_CONDUCT.md), and run `npm run ci` before opening a pull request. Security issues should follow the private-reporting guidance in [docs/SECURITY.md](docs/SECURITY.md).

## Citation

Software citation metadata is available in [CITATION.cff](CITATION.cff).

## License

[MIT](LICENSE) © 2026 Mingrui Li

### Why an average changed

For a stability claim about a mean, the evidence view and its downloadable breakdown separate the change among matched records from the contributions of records leaving or entering the numeric sample. For example, A=10 and B=30 changing to A=14 and C=46 moves the mean from 20 to 30: −10 on exit, +4 within A, and +16 on entry. The calculation first removes departing records, then updates matched records, then adds arrivals. The three terms sum to the observed change and describe that sequence. Filters and missing numeric values determine sample membership. With no overlap the total change remains visible and the attribution is unavailable.
