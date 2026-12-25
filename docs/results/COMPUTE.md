# Compute record: GPU, time, cost and versions

Add up the log yourself: `python scripts/audit/compute.py`. It uses only the published files. [Every job](../../results/compute/runs.json).

## In short

| Item | Value |
|---|---|
| Model | [bharatgenai/Patram1.5-7B](https://huggingface.co/bharatgenai/Patram1.5-7B) at revision 02bef1fe7f87, bf16, greedy decoding, at most 768 new tokens |
| GPU | One NVIDIA L4 with 24 GB, on Modal. One container at a time, no retries |
| Peak GPU memory | 16.8 GB |
| Jobs | 51, including failed and partial ones |
| Job time | 15.6 h, including container start and model loading |
| Patram calls stored here | 8,276, taking 12.1 h of model time. Development reads are not all published, so the real number of calls is higher |
| Counted cost | $22.37, under a cap of $23 |

We did not train or fine-tune a model. The GPU only ran Patram 1.5 inference.

## Time and cost by phase

| Work | Jobs | Job time | Counted cost |
|---|---:|---:|---:|
| Pilot: does Patram load and answer | 3 | 0.1 h | $0.55 |
| v1: first pipeline, calibration and first tests | 6 | 2.5 h | $3.60 |
| v2: parser fixes, rerun | 3 | 1.0 h | $1.38 |
| v3: image-quality risk, targeted reread | 10 | 1.8 h | $2.93 |
| v4: summary read, 480 new pages | 17 | 4.2 h | $5.46 |
| v5: planned test, 769 new pages | 6 | 4.7 h | $6.77 |
| Clean-machine check of the upload command | 2 | 0.2 h | $0.27 |
| Real receipts, CORD-v2 | 2 | 0.8 h | $1.16 |
| Harder planted notes | 2 | 0.2 h | $0.25 |
| **Total** | **51** | **15.6 h** | **$22.37** |

**The counted cost is not the bill.** It comes from our spending guard, which rounds up so that the cap cannot be passed by accident. Modal had billed $7.67 for the pilot and v1 to v4, against $13.92 counted. The 22 December jobs were not on the bill when we checked that evening. We estimate $8.45 for them.

## Colab, 23 and 25 December

The newer tests ran on one NVIDIA L4 in the project owner's Colab Pro account, with the same Patram revision. They are **not** in the Modal totals above. We have not stated a cost.

| Work | Pages | Patram calls | Model time |
|---|---:|---:|---:|
| 20 fields, practice | 80 | 240 | 1.3 h |
| 20 fields, test | 200 | 600 | 3.1 h |
| [Real Indian invoice photos](INDIAN_INVOICES.md) | 303 | Not totalled here | Not totalled here |
| [Patram's own confidence](../../results/confidence/README.md), 25 December | 1,060 | 1,060 | 2.1 h |

Model time adds the stored `elapsed_s` of every call in `results/fields20/` and `results/confidence/`. It leaves out setup, model loading and idle time. These calls allowed up to 1,024 new tokens.

## What each version did

| Version | Change | Tested on | Plain Patram, wrong of accepted | Pramaan, wrong of accepted | Verdict |
|---|---|---|---:|---:|---|
| v1 | Direct and structured reads, arithmetic, an audit read, a risk threshold | 100 public invoice totals | 0 of 91 | 0 of 15 | Too strict. The parser rejected several currencies |
| v2 | Parser fixes for currencies and decimal commas | 300 Indian stress pages | 30 of 282 | 1 of 252 | First held-out result. Its one error led to v4 |
| v3 | Image-quality risk, a targeted reread | The same 300 pages | 30 of 282 | 2 of 254 | Worse than v2. We kept the result |
| **v4** | A summary read when the amount is still unchecked | 480 new pages | 66 of 424 | **1 of 348** | Frozen before these pages were made. This is Pramaan |
| v5 | Rules that release more pages | 769 of 1,080 planned pages | 101 of 656 | 2 of 603 | Accepts more, with one more error than v4 (1 of 553). Not adopted |

The rows use different pages, so compare the two systems inside a row, not one version with another. All sets and caveats: [results](RESULTS.md) and [the planned v5 test](../v5/README.md).

## What ran where

| Part | Where | GPU |
|---|---|---|
| Patram 1.5 reads, v1 to v5 | Modal, NVIDIA L4 | Yes |
| Patram 1.5 reads, 20 fields and Indian photos | Colab, NVIDIA L4 | Yes |
| Arithmetic, routing, scoring, replay | A laptop CPU | No |
| Website | Static files on Google Cloud, through Firebase Hosting | No |
| Reading a new invoice | [Your own GPU or Colab](../../README.md#try-your-own-invoice). The public site only replays recorded reads | Yes |
