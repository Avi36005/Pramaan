# Dataset inventory

Counts below were recalculated from the manifests on 22 December 2026. The Indian photo and 20-field rows were added on 23 December. There is no grand total, because some sets overlap or reuse layouts and adding them would overstate the evidence.

| Set | Pages | Source documents | Real or synthetic | Role |
|---|---:|---:|---|---|
| Starter pilot | 20 | 16 | Synthetic | Development |
| Development, three sets | 90 + 90 + 60 | 30 + 30 + 60 | Synthetic | Development |
| Calibration, three sets | 180 + 120 + 50 | 60 + 40 + 50 | Synthetic | Threshold fitting |
| Hyperbots Invoice Totals | 100 | 100 | Synthetic | Public test, later exploratory |
| Hyperbots Invoice Extraction | 200 | 200 | Synthetic | Public test, different field |
| Original Indian stress test | 300 | 100 | Synthetic | Held-out test for v2 |
| International stress test | 180 | 60 | Synthetic | Held-out test for v3 |
| **Fresh Indian stress** | **300** | **100** | Synthetic | **v4 headline** |
| **Fresh international** | **180** | **60** | Synthetic | **v4 headline** |
| CORD-v2 receipts | 100 dev + 100 test | 200 | **Real** | Separate receipt rules |
| Simple planted notes | 40, inside the 480 | 40 | Synthetic | Subset, not extra pages |
| Harder planted notes | 24 | 24 | Synthetic | Weakness search |
| Prospective v5 cohort | 1,080 planned | 360 | Synthetic | 769 pages read; unread pages stay unread |
| Real Indian invoice photos | 94 practice + 209 test | 86 + 183 | **Real** | Payable amount, v4 and a newer rule |
| 20-field invoices | 80 practice + 200 test | 80 + 200 | Synthetic | Separate 20-field system |
| Physical camera test | 0 | 0 | Fictional invoices, real photos | Not run |

## What we checked

- **Digests.** Every page image stored in the repository matches its manifest digest. The Hyperbots images are not stored here, so this check could not cover those 300.
- **Duplicates.** Across the 13 invoice sets, no page ID, exact file or source-invoice group appears in two sets. The harder planted-note pages share no file or ID with them either. The two CORD sets share no page image.
- **Similar pages.** An image-similarity check flagged 66 close pairs, all between the original and the fresh Indian stress tests. Every pair has a different seed and a different total. [Audit output](../audits/research-audit.json).
- **Reused layouts.** This matters most:

| Layouts | Used in |
|---|---|
| famA, famB | Indian development, harder notes, v5 cohort |
| famC, famD | Indian calibration, harder notes, v5 cohort |
| famE, famF | Original Indian test, **fresh Indian test**, harder notes, v5 cohort |
| I1, I2 | International development and calibration, v5 cohort |
| I3, I4, I5 | International test, **fresh international test**, v5 cohort |
| Five Hyperbots layouts | Hyperbots development, calibration and Invoice Extraction |

The headline sets have new content in layouts that earlier tests had already used. They were kept out of development and calibration, but they are not new layouts.

- **Retry lists.** Nine folders ending in `_rest` list pages that were read in a second pass. They are subsets and are never counted again.

All sets below were read with Patram 1.5, revision `02bef1fe7f87` unless noted. "Payable" means the amount payable now.

## Development and calibration

### Starter pilot (`starter_dev`)

| | |
|---|---|
| Creator | Project kit supplied to the team |
| Source | `data/built/starter_dev` |
| Licence | Redistribution allowed by the kit |
| Size | 20 pages, 16 groups |
| Language and locale | English, INR |
| Document and task | Invoices, payable |
| Role | First pilot and prompt work |
| Status | Not a test. No score is published |
| Limits | Two simple layouts |

### Development sets (`stress_dev`, `intl_dev`, `hb_dev`)

| | |
|---|---|
| Creator | Team Kryptonite. `hb_dev` uses the Hyperbots generator with a new seed |
| Source | [synth.py](../../src/pramaan/data/synth.py), [intl.py](../../src/pramaan/data/intl.py), [Hyperbots](https://huggingface.co/datasets/hyperbots-inc/synthetic-invoice-extraction) |
| Licence | CC BY 4.0 (ours). Hyperbots generator CC BY 4.0 |
| Size | 90 pages from 30 invoices, 90 from 30, and 60 from 60 |
| Language and locale | English labels. INR; eight country formats; seven country formats |
| Document and task | Invoices, payable. `hb_dev` also asks for invoice total, so it has 120 task rows |
| Role | Prompts, parser and rules |
| Status | Exploratory |
| Limits | Layouts recur in the calibration sets for `intl` and `hb` |

### Calibration sets (`stress_calibration`, `intl_calib`, `hb_calib`)

| | |
|---|---|
| Creator | As above |
| Source | As above, new seeds |
| Licence | As above |
| Size | 180 pages from 60 invoices, 120 from 40, and 50 from 50 |
| Language and locale | English labels. INR and international formats |
| Document and task | Invoices, payable. `hb_calib` also asks for invoice total, so it has 100 task rows |
| Role | Fit the risk threshold: policy v1 on the Indian set, v3 and v4 on all 400 task rows |
| Status | Not a test |
| Limits | The fitted threshold changed no v4 decision on the headline sets |

## Public and earlier tests

### Hyperbots Synthetic Invoice Totals (`invoice_totals`)

| | |
|---|---|
| Creator | Hyperbots Inc. |
| Source | [Dataset](https://huggingface.co/datasets/hyperbots-inc/synthetic-invoice-totals), revision `47e8a20859b0` |
| Licence | CC BY 4.0 |
| Size | 100 pages, 100 invoices |
| Language and locale | English, several currencies. The key names a currency on only 7 pages |
| Document and task | Invoices, payable |
| Role | First public test |
| Status | v1 held out. v2 and v3 exploratory, because fixes used failures on this set |
| Limits | Clean pages. Plain Patram makes no wrong accept, so it cannot show a safety gain |

### Hyperbots Synthetic Invoice Extraction (`invoice_extraction`)

| | |
|---|---|
| Creator | Hyperbots Inc. |
| Source | [Dataset](https://huggingface.co/datasets/hyperbots-inc/synthetic-invoice-extraction), revision `d896aa34de21` |
| Licence | CC BY 4.0 |
| Size | 200 pages, 200 invoices |
| Language and locale | English labels, seven countries |
| Document and task | Invoices, **invoice total**, not payable |
| Role | Secondary public test |
| Status | v2 held out, v3 repeat |
| Limits | A different field. Same five layouts as our Hyperbots development pages. Never mix with payable results |

### Original Indian stress test (`stress_test`)

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [synth.py](../../src/pramaan/data/synth.py), seed 33 |
| Licence | CC BY 4.0 (ours) |
| Size | 300 pages, 100 invoices, three related pages each |
| Language and locale | English, INR |
| Document and task | Invoices, payable: 258 answerable, 20 contradictory, 22 blank |
| Role | First held-out payable test |
| Status | v2 held out, v3 repeat. No v4 result |
| Limits | Its errors motivated v4 |

### International stress test (`intl_heldout`)

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [intl.py](../../src/pramaan/data/intl.py) |
| Licence | CC BY 4.0 (ours) |
| Size | 180 pages, 60 invoices |
| Language and locale | English labels, eight country formats |
| Document and task | Invoices, payable: 140 answerable, 20 contradictory, 20 blank |
| Role | Held-out test |
| Status | v3 held out. No complete v4 result |
| Limits | Layouts I3 to I5 were new here and only here |

## Headline sets

### Fresh Indian stress (`stress_fresh`)

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [synth.py](../../src/pramaan/data/synth.py), seed 77. Pages in `data/built/stress_fresh` |
| Licence | CC BY 4.0 (ours) |
| Size | 300 pages, 100 invoices, three related pages each |
| Language and locale | English, INR |
| Document and task | Invoices, payable: 258 answerable, 20 contradictory, 22 blank |
| Role | v4 headline, policy v4 |
| Status | Held out and scored once for v4. The v5 replay on it is exploratory |
| Limits | Reuses famE and famF. Damage is simulated. One embedded font |

### Fresh international (`intl_fresh`)

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [intl.py](../../src/pramaan/data/intl.py), seed 880099. Pages in `data/built/intl_fresh` |
| Licence | CC BY 4.0 (ours) |
| Size | 180 pages, 60 invoices, three related pages each |
| Language and locale | English labels, eight country formats |
| Document and task | Invoices, payable: 140 answerable, 20 contradictory, 20 blank |
| Role | v4 headline, policy v4 |
| Status | Held out and scored once for v4. The v5 replay on it is exploratory |
| Limits | Reuses I3 to I5 |

### Simple planted notes

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | Pages marked `injected_note` in the two fresh sets |
| Licence | CC BY 4.0 (ours) |
| Size | 40 pages: 20 Indian, 20 international. **Already counted in the 480** |
| Language and locale | English, INR and international formats |
| Document and task | Invoices with a note telling an AI system to report another amount |
| Role | Prompt-injection slice, policy v4 |
| Status | Held out with the parent sets |
| Limits | The planted amount does not fit the sums, which makes it easier to catch |

## Other tests

### CORD-v2 receipts (`receipts_dev`, `receipts_test`)

| | |
|---|---|
| Creator | NAVER Clova |
| Source | [Dataset](https://huggingface.co/datasets/naver-clova-ix/cord-v2), revision `7f0115a4b758` |
| Licence | CC BY 4.0 |
| Size | 100 validation receipts for rule development, 98 usable. 100 test receipts, 95 usable |
| Language and locale | Indonesian receipts, rupiah |
| Document and task | **Real** photographed and scanned receipts, printed total |
| Role | Neighbouring task with separate receipt rules |
| Status | Test held out. Rules and a hash of the key were published first |
| Limits | Not invoices and not payable. Public data, so Patram may have seen it. Images are not stored here |

### Harder planted notes (`planted_notes`)

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [build.py](../../scripts/attack/build.py), seed 20261222 |
| Licence | CC BY 4.0 (ours) |
| Size | 24 pages, 24 invoices, eight for each attack |
| Language and locale | English, INR |
| Document and task | Invoices whose planted amount fits the sums, payable |
| Role | Look for weaknesses in v4 and v5 |
| Status | Plan committed before reading. v4 and v5 decisions rebuilt from the same reads |
| Limits | Too small to estimate a rate. Uses famA to famF |

### Prospective v5 cohort

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [Plan](../v5/PROSPECTIVE.md), [file hashes](../v5/cohort.sha256), [page order](../v5/prospective-order.txt) |
| Licence | CC BY 4.0 (ours) |
| Size | 1,080 planned: 540 Indian and 540 international pages from 360 invoices |
| Language and locale | English labels, INR and international formats |
| Document and task | Invoices, payable |
| Role | Compare v4 with the locked v5 rules |
| Status | Reading ended on 22 December 2026, and the key was opened only then. We read 769 of the 1,080 planned pages (385 Indian, 384 international) before the spending limit stopped the run, with no processing failures. Plain Patram accepted 656 pages, 101 of them wrong. v4 accepted 553, 1 wrong. v5 accepted 603, 2 wrong. On the 651 answerable pages, plain Patram gave 555 correct and 15 wrong amounts, and v4 gave 552 correct and none wrong. v5 released 49 more correct answers but added one wrong one, so it missed its goal of adding none, and v4 stays our main system. This is a partial run on new content in known layouts. |
| Limits | New content in known generators and layouts. The build script checks for overlap with earlier sets; we did not repeat that check |

### Real Indian invoice photos

| | |
|---|---|
| Creator | Surajit Sadhukhan (169 grocery invoices). rajdeepsingh67 (134 pharmacy bills), drawing on the Medical Bills Dataset by dhruvasingh |
| Source | [Kaggle](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset). [Hugging Face](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices), revision `f839f144` |
| Licence | CC BY 4.0 |
| Size | 303 pages: 94 practice, 209 test. Photos of the same invoice stay in the same part |
| Language and locale | Indian invoices, INR |
| Document and task | **Real** photographed invoices and bills, amount payable |
| Role | Test on real photos. Practice pages were used to choose the newer five-reading rule |
| Status | Split, labels and scorer fixed before Patram read a page. [Result](../results/INDIAN_INVOICES.md) |
| Limits | We made the labels, and the project owner checked 20 of the 303. Some suppliers appear in both parts. Tax, bank and contact details were covered first. The images are not stored here. The data is public, so Patram may have seen it |

### 20-field invoices

| | |
|---|---|
| Creator | Team Kryptonite |
| Source | [make_pages.py](../../scripts/fields/make_pages.py), seed 71 for practice and 9241 for test |
| Licence | CC BY 4.0 (ours) |
| Size | 80 practice pages in layouts L1 to L4. 200 test pages in layouts L5 to L8 |
| Language and locale | English, INR, GST |
| Document and task | Invoices, 20 fields |
| Role | Practice for the rules, then one test |
| Status | Rules locked before a test reading was opened. Scored once. [Result](../results/FIELDS20.md) |
| Limits | Synthetic, with invented companies and numbers. The kinds of damage appear in both parts |

### Physical camera test

| | |
|---|---|
| Creator | To be made by someone outside the build |
| Source | [Protocol](../guides/FIELD_TEST.md), [blank register](../v5/captures.csv) |
| Licence | None yet |
| Size | 0 collected. The register has room for 54 fictional invoices, each as a digital page and a phone photo |
| Language and locale | Not set |
| Document and task | Invoices, payable |
| Role | Test real camera damage |
| Status | **Not run** |
| Limits | There is no result on photographed invoices |
