# Research record and integrity review

## What was frozen

The v4 research snapshot is tagged locally as `pramaan-v4-frozen-20261220` at `456251e`. This identifies the original release tree, including reporting tools added after scoring. The inference package, prompts, policy, model revision, labels and scored outputs remain fixed. The release adds independent checks and a user interface. [FROZEN.sha256](../FROZEN.sha256) pins the research files and four checksum lists. Every shipped page has its own digest in its input manifest. The parent workspace holds a separate verified Git backup.

**Archive history, 20 December 2026, Asia/Kolkata**. These times are local filesystem creation times corroborated by the checksum-list timestamps and project log. They establish local provenance only.

| Archive | Time IST | Files checked | What it preserves |
|---|---|---:|---|
| frozen_v2 | 00:07:16 | 56 | First public totals result and three v2 results |
| v4_fresh | 05:31:11 | 47 | Two headline runs and paired v3-code replay |
| calibration_v4 | 14:28:08 | 27 | Three calibration decision sets |
| v3_frozen | 14:28:08 | 47 | Four earlier runs and policy v3, scored around 00:45 IST |

The later v3 archive time is distinct from model execution. [Results](../results/RESULTS.md) gives the version history, coverage tradeoffs, failed runs and known errors. Each frozen analysis JSON lists wrong cases by stage, the model amount, expected amount, scenario and reason codes. Missing results remain missing. During v4, pages skipped at the call cap were read in smaller passes and merged before fitting or scoring. Reference reruns that hit guards or remained incomplete contribute no new result.

## Development and negative results

The following development observations come from contemporaneous project notes. They are separate from the 12 reproducible scored runs.

| Stage | Outcome and implication |
|---|---|
| Pilot 1 and 2 | Prompt mount mismatch, then a return value depending on GPU-side Python objects. Corrected the path and used JSON transfer. |
| Pilot 3 | 20 fictional starter pages and 43 calls. Four non-answerable cases exposed conflicts. A pixel-hash mismatch required relinking pilot reads to the local renders. No pilot score enters the headlines. |
| First stress calibration | Only 31 of 180 accepted at the target risk. Unchecked payable-only reads produced four bad candidates on conflicting pages. Stopped the initial totals run. |
| Development audit prompt | On 90 development pages wrong accepts fell from four to one while accepts fell from 80 to 76. Added a blank-row check before re-fitting. |
| Frozen v1 → v2 | Public totals parser errors motivated new currency and label handling. On the v2 totals run 84 accepts refers to V2 before the risk filter. The final stage accepted 36. |
| Quality, adaptive crops and pooled calibration | v3 improved public totals in a post-hoc rerun but let a second stress error through. One international conflict was accepted. The seven extraction reviews persisted. |
| Summary check | v4 traded 19 stress accepts for six fewer silent errors versus v3 on identical pages. On international pages the one negative balance error survived. See [paired analysis](../results/TRACK3.md). |
| Incomplete reruns | A spend guard blocked the old stress rerun and the call cap left older international and payable runs incomplete. No completed v4 invoice-total benchmark is claimed. |

The historical words “unseen layouts” for intl_fresh mean held out from development and calibration. They should not be read as new relative to the earlier international test. Earlier claims of no duplicates refer to exact files. The broader screen below also checks visual similarity.

## Overlap and related samples

Run `python scripts/research_audit.py` to regenerate [the full audit](research-audit.json). Across 13 primary splits no page ID, exact file digest or recorded group ID crosses split boundaries. The HB development and calibration manifests deliberately use each page for two tasks. Their generator seeds differ from the public set. Nine retry manifests are strict subsets of their parents and are excluded from scoring as separate experiments. The starter set has 20 pages and 16 groups.

A 1,024-bit difference hash of 1,550 committed PNGs flagged 66 cross-split pairs at Hamming distance ≤12, all between stress_test and stress_fresh. Every flagged pair has different seeds and different invoice totals. Similar designs can still make this task easier. This screen excludes the starter PDFs and externally downloadable benchmark images; their manifest digests are included in the exact comparison. The audit cannot exclude semantic duplication or pretraining exposure.

The new headline pages have distinct bases. Their layout families were held out from calibration but **reuse earlier test designs** (famE/F and I3–I5). The five HB layouts also span generated and benchmark data. The test exercises new content within known layout families. It cannot establish transfer to entirely new templates or to real accounts payable.

## Statistical verification

An independent calculation solved the score-test quadratic for both Wilson intervals in each of 60 stage rows and recomputed all 84 two-sided exact McNemar comparisons from the underlying discordant sets. All matched to archived precision. Review and abstain remain separate. Wrong accepts are a subset of accepts. Silent error divides by all pages, selective risk by accepted pages.

Each headline base contributes three related pages. The historical intervals in [Results](../results/RESULTS.md) are page-level descriptions. For sensitivity, count a base as affected if **any** variant was wrongly accepted and apply Wilson 95% intervals and paired exact tests to that binary outcome.

| Set | B0 affected bases | v3 replay | v4 affected bases (95% CI) | v3-only / v4-only | Paired p |
|---|---:|---:|---:|---:|---:|
| Stress | 35/100 | 6/100 | 0/100 (0–3.70%) | 6 / 0 | 0.03125 |
| International | 27/60 | 1/60 | 1/60 (0.29–8.86%) | 0 / 0 | 1 |

These intervals describe the chance of at least one error across three variants. A separate cluster bootstrap resampled whole bases 10,000 times with seed 20261220. The v4 international page-rate percentile range is 0–1.67%. With zero observed stress errors every bootstrap draw returns zero, so that range gives no useful upper bound. Shared templates still limit independence across bases. Comparisons are exploratory and unadjusted for multiple tests. The extra check also costs 19 stress accepts.

## Readability

Run `python scripts/blind_sample.py runs/inspection` once per new output directory. The deterministic sample uses one answerable page per image degradation per set and a second photocopy per set. Selection uses a salted ID ordering, independent of model outcome. Give reviewers only the reviewer directory. Two people should transcribe independently, lock responses, then let a third adjudicate disagreements using the separate key. Record exclusions in a new sensitivity analysis. Preserve all original labels.

A preliminary AI visual check of the original pixels matched all 13 amounts, with low confidence on P05 (fused photocopy digits). This was a release inspection outside inference. It supplies no model inputs and does not count as human verification. Independent human review is pending. No conclusion covers every degraded page.
