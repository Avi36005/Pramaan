# Datasets used by Pramaan

The [dataset inventory](DATASETS.md) gives the full split audit. This card records sources, licences and changes.

| Name | Role | Source / revision | Licence | Pages | Task |
|---|---|---|---|---:|---|
| starter_dev | development only | 20 original fictional PDFs supplied with the project kit | redistributable (kit terms) | 20 | payable_now |
| stress_dev | development (prompt/feature work) | `scripts/build_data.py`, families famA/famB, seed0=11 | original, CC BY 4.0 (ours) | 90 (30 bases) | payable_now |
| stress_calibration | threshold calibration only | families famC/famD, seed0=22 | original | 180 (60 bases) | payable_now |
| stress_test | held-out original stress test | families famE/famF, seed0=33 | original | 300 (100 bases) | payable_now |
| invoice_totals | primary public test | hyperbots-inc/synthetic-invoice-totals @ 47e8a20859b04eb3c622650f40ed55381e9be619, test split | CC BY 4.0, Hyperbots Inc. | 100 | payable_now (`payable_amount`) |
| invoice_extraction | secondary public test | hyperbots-inc/synthetic-invoice-extraction @ d896aa34de210ab5ccd2d2730d417254e8926763, test | CC BY 4.0, Hyperbots Inc. | 200 | invoice_total (`labels.entities.total_amount`) |

**Modifications to public data:** images re-encoded to PNG (EXIF stripped), renamed to opaque IDs; extraction HTML
rendered offline with JavaScript and network disabled (Chromium via Playwright, 1240 px viewport, full page). Gold
mapped to integer paise via `Decimal`. Scenario fields kept only in private gold for post-hoc slicing.

**Stress set design.** Each base invoice: one clean page, one image corruption (cycling blur, skew, photocopy,
JPEG, stamp, faint) and one content variant (cycling advance↔prior-balance swap, conflicting balance, blank payable,
benign note, injected instruction note). Six scenarios (clean, advance, prior, payment+credit, paid-in-full/zero,
multiple adjustments) are balanced within each family. Labels are written from generator state; conflict and blank
variants are labelled `conflict` / `missing`. Splits use disjoint layout families and seeds; `data/built/audit.json`
records the audit (duplicate IDs, page digests, lineage, family overlap, perceptual near-duplicates: PASS).

**Limitations.** All data in the table above is synthetic. Six structural templates rendered with one embedded font is far less
diverse than real Indian invoices (handwriting, carbon copies, regional scripts, phone photos). Corruptions are
simulated. Labels have not yet been manually adjudicated after rendering (`faint`/`photocopy` pages should be
spot-checked; illegible ones must be relabelled `missing`). The two public sets come from one publisher and are
synthetic. Nothing here establishes accuracy on real businesses' documents. No real GSTIN/PAN/Aadhaar/bank data:
identifiers are visibly fake (`XX-DEMO-…`).

## Sets added after the first card (v3, v4)

| Name | Role | Source | Pages | Notes |
|---|---|---|---:|---|
| intl_dev | development | `src/pramaan/data/intl.py`, families I1/I2 | 90 | 8 locales (US, UK, CA, AU, SG, AE, FR, DE) |
| intl_calib | calibration only | intl.py, I1/I2, new seed | 120 | |
| intl_heldout | held-out test (v3) | intl.py, families I3/I4/I5, new at the time | 180 | 140 answerable, 20 conflict, 20 missing |
| hb_dev | development | publisher's `generate.js` (CC BY 4.0), seed 4242 | 60 | benchmark seed 20251113 refused; 0 duplicates |
| hb_calib | calibration only | `generate.js`, seed 5353 | 50 | each page used for two tasks, 100 task rows |
| **stress_fresh** | **v4 headline test** | synth generator, families famE/famF, seed0 = 77 | 300 | generated after v4 was frozen; layouts reused from stress_test; 258 answerable, 20 conflict, 22 missing |
| **intl_fresh** | **v4 headline test** | intl.py, families I3/I4/I5, seed0 = 880099 | 180 | generated after v4 was frozen; 0 exact duplicate pages against every other split; layouts reused from intl_heldout |
| `*_rest*` | bookkeeping | subsets of the split above | small | pages skipped by a per-page call cap, re-read and merged before policy fit or scoring |

| planted_notes | attack test | [build.py](../../scripts/attack/build.py), seed 20261222 | 24 | planted amounts fit the arithmetic |
| receipts_dev, receipts_test | rule development, then test | [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) @ 7f0115a4b758a71d6473b8d085751692da2fef98, NAVER Clova, CC BY 4.0 | 100 + 100 | real Indonesian receipts; total only; 98 and 95 usable labels; images not copied here |
| Real Indian invoice photos | practice 94, test 209 | [grocery invoices](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset), Surajit Sadhukhan, and [pharmacy bills](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) @ f839f144, rajdeepsingh67, drawing on the Medical Bills Dataset by dhruvasingh; all CC BY 4.0 | 94 + 209 | changes: turned upright; tax, bank and contact details covered; our own payable labels; images not copied here |
| 20-field invoices | practice, then test | [make_pages.py](../../scripts/fields/make_pages.py), seeds 71 (L1 to L4) and 9241 (L5 to L8), CC BY 4.0 (ours) | 80 + 200 | synthetic; [result](../results/FIELDS20.md) |
| v5 prospective cohort | test of the locked v5 rules | same generators and layout families | 1,080 | [plan](../v5/PROSPECTIVE.md) committed before any read |

The committed PNG pages are the reference inputs: their sha256 digests are in each `inputs.jsonl` and checked by
`scripts/reproduce.py`. The international generator renders HTML with Chromium, so regenerating pages on another
machine may not be pixel-identical; replay therefore uses the committed pages, not regenerated ones.

**Manual spot check (2026-12-20).** Page `3e940d4e338e` (stress_fresh, photocopy) was inspected at full resolution:
"Amount Payable Now Rs. 6,84,471.16" is legible and agrees with the printed total plus brought-forward balance, so
the answer key holds and Patram's ₹8,84,471.16 is a misread. Other degraded pages are not yet adjudicated by hand.
