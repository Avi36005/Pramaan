# Pramaan · What’s actually due?

**Team Kryptonite · BharatGen Patram Innovision · Track 3**

Pramaan extracts the amount payable **after** advances, credits, payments and previous balances. Patram 1.5 reads the page. The verifier checks the printed evidence and decides whether to publish one amount, send the case to a person, or abstain. It never approves an invoice or moves money.

[Install](docs/INSTALL.md) · [Recorded results](docs/RESULTS.md) · [Paired comparisons](docs/TRACK3.md) · [Two-page report](docs/WRITEUP.pdf) · [Release audit](docs/RELEASE_AUDIT.md)

![Pramaan landing page and four-layer architecture walkthrough](docs/screenshots/workspace/home_1440.png)

## Reproduce the numbers

From the repository root with Python 3.12, install once and run the offline evaluation.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-cpu.lock -e .
python scripts/reproduce.py
```

The last command needs no GPU, account or network. It verifies the research manifest and result checksums, re-fits the risk threshold from calibration data, replays authentic recorded Patram outputs for the 480 headline pages and requires byte-identical decisions. The scorer then joins the answer keys and checks 12 frozen result sets. See the [clean-copy report](docs/CLEAN_REPLAY.md). Replaying reads cannot prove that another GPU will produce identical outputs.

## What the verifier changed

| Pages | System | Accept | Wrong | Accuracy among accepts | Review | Abstain | Silent error |
|---|---|---:|---:|---:|---:|---:|---:|
| Indian stress · 300 | Direct Patram | 279 | 37 | 86.74% | 6 | 15 | 12.33% |
| | v3 on shared reads | 255 | 6 | 97.65% | 24 | 21 | 2.00% |
| | **v4** | **236** | **0** | **100%** | **43** | **21** | **0%** |
| International · 180 | Direct Patram | 145 | 29 | 80.00% | 24 | 11 | 16.11% |
| | v3 on shared reads | 111 | 1 | 99.10% | 49 | 20 | 0.56% |
| | **v4** | **112** | **1** | **99.11%** | **48** | **20** | **0.56%** |

Wrong accepts count within accepts. Silent error divides them by all pages. On stress pages, all six v3 errors moved to review, along with 13 correct answers. Coverage fell from 85.0% to 78.7%. On the international set the remaining error was a paid-in-full invoice where v4 accepted **−€42,102.00** instead of €0.00. The rows added up even though the model misread them. The frozen policy has no negative-payable guard.

These are synthetic pages from 160 base invoices, three variants each. Content is new and the layouts reuse earlier test families. A wrong accept affected 0/100 stress bases (95% Wilson interval 0–3.70%) and 1/60 international bases (0.29–8.86%). Numeric agreement is scored separately from currency fidelity. Six international v4 accepts lacked an identified currency. [Lineage, confidence intervals and label inspection](docs/RESEARCH.md) explain the limits.

The [stress](docs/track3/stress_fresh/tradeoff.svg) and [international](docs/track3/intl_fresh/tradeoff.svg) charts show actual accuracy against review load. The [transition matrices](docs/TRACK3.md) include structured Patram and arithmetic-only comparisons, calls and latency. Total reported historical GPU spend across v1–v4 was USD 7.67.

## Try the recorded demo

```sh
python scripts/build_dashboard_data.py
npm --prefix dashboard ci
npm --prefix dashboard run build
python scripts/pack_demo.py Pramaan.html
```

Open **Pramaan.html** directly. Choose **Try an invoice** and enter a number, request review or abstain. Reveal the direct answer, arithmetic and final decision. Your choice stays separate from the recorded results. Try Case 2 for the photocopy error or Case 5 for the paid-in-full failure. The review queue contains all 91 recorded review decisions.

![Comparison with the recorded decision on a disputed photocopy](docs/screenshots/workspace/reveal_1440.png)

## How it works

```mermaid
flowchart LR
    P[Single page pixels] --> M[Patram 1.5]
    M --> B[Direct baseline]
    M --> S[Structured rows]
    S --> V[Check totals and settlements]
    V -->|Uncertain| R[Audit or targeted reread]
    R -->|Still unchecked| A[Recompute summary]
    V --> D[Apply routing rules]
    R --> D
    A --> D
    B --> D
    D --> Y[Accept]
    D --> H[Send for review]
    D --> N[Abstain]
```

The verifier uses integer minor units. It checks the invoice total against subtotal, taxes, shipping and discounts. It then checks the payable against invoice total plus previous balance minus advances, payments and credits. A2 can confirm or block an answer. It cannot supply a replacement value. A threshold of 0.55 was fitted on calibration data. The risk score is a ranking, not a probability.

Only Patram reads pixels during inference. There is no external OCR or PDF text extraction. Predictions in `decisions_V3.jsonl` include the page ID, task, status, reason codes, evidence and amount. An `accept` carries an integer, including zero. A `review` or `abstain` carries null. Review candidates are evidence only. The final-stage identifier V3 is shared across versioned experiments.

## Fresh Patram inference

Use the [separate GPU setup](docs/INSTALL.md) on a compatible NVIDIA machine with authorised [BharatGen weights](https://huggingface.co/bharatgenai/Patram1.5-7B), revision `02bef1fe7f87ee19288aacca852a7314567e3d96`. Then run either command.

```sh
python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh
python scripts/run_on_folder.py path/to/synthetic-pages --backend cuda
```

For a new case, put exactly one independently created, single-page fictional invoice in an empty directory. Use no private or sensitive records. The folder runner requires no labels. For browser uploads use `python scripts/serve_dashboard.py` after building. These paths use local CUDA without Modal credentials. Recorded runs used an NVIDIA L4 inside Modal. Local CUDA execution remains unverified. Missing CUDA stops the CLI with exit 3.

## Evidence and reuse

- [Dataset card](docs/DATASET_CARD.md), [independent data review](docs/DATA_RESEARCH.md) and [optional paired field protocol](docs/FIELD_TEST.md).
- [Version history and earlier public benchmarks](docs/RESULTS.md). Payable and invoice total are separate tasks. Parser changes informed by benchmark failures make later totals reruns exploratory.
- [Reproduction](scripts/reproduce.py), [scoring](src/pramaan/score.py), [verification](src/pramaan/verify.py), [routing](src/pramaan/policy.py) and [recorded results](results/).
- [Video storyboard](docs/VIDEO_SCRIPT.md) and [technical write-up](docs/WRITEUP.pdf).

Code is [Apache-2.0](LICENSE). Original synthetic data and results are CC BY 4.0. Hyperbots Inc. published the [Invoice Totals](https://huggingface.co/datasets/hyperbots-inc/synthetic-invoice-totals) and [Invoice Extraction](https://huggingface.co/datasets/hyperbots-inc/synthetic-invoice-extraction) benchmarks under CC BY 4.0. The dataset card records revisions and transformations. Public benchmark page images and model weights are excluded. Claude Code and Codex supported software development.

### Explore the recorded decisions

Play the four-stage walkthrough on the landing page, then compare the ten measured operating points and switch between the two transition matrices. [Risk estimates](docs/RISK.md) include source-level uncertainty, review rates and model time. [Build the offline demo](docs/INSTALL.md) to use these charts without a server.

### V5 candidate

[Review the exploratory replay and its limitations](docs/v5/README.md). The dashboard's candidate section links all changed decisions to the original evidence. Frozen v4 remains the reference. No new GPU results are claimed.
