# Real receipts · CORD-v2

Real photographed and scanned Indonesian receipts, not synthetic pages. This tests a neighbouring task, the printed **total**, because no openly licensed set of real invoices with payable-amount labels was suitable when we planned it ([review](../data/DATA_RESEARCH.md)).

> **Update, 23 December 2026.** We have since found two openly licensed sets of real Indian invoices, labelled them ourselves and tested on them. [Real Indian invoices](INDIAN_INVOICES.md).

## Plan, committed before the test answers were opened

- **Data.** [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER Clova, CC BY 4.0, revision `7f0115a4b758a71d6473b8d085751692da2fef98`. Rules were developed on the 100 validation receipts only. The test uses all 100 test receipts, once.
- **Reads.** The same Patram revision and the same `invoice_total` prompts as the invoice system. No prompt was changed for receipts.
- **Rules.** [rules.py](../../scripts/receipts/rules.py), SHA-256 `2e7c6d563b55919bad6450ca331e5e100869a7be1730ccb039d82f4521305436`. Rupiah parsing is new, since the invoice parser treats `20.000` as ambiguous. Accept needs two reads to agree **and** a printed relation that proves the amount: cash minus change, amount paid, subtotal plus tax, or items adding up. Anything else goes to review.
- **Sealed key.** SHA-256 `e5ab0dd7c8d11b6c66bdedb296489f17db7afc888977979f230ce54f2a785c59`. Test inputs `5b253633e9fa2bd16b4b24bb5c6060d8d41b641556f9dde9117413b3426dfc34`.
- **Baseline.** Plain Patram: the direct answer, parsed by the same rupiah parser, always accepted.
- **Scoring.** Exact rupiah match with `total_price`. Receipts without a usable label are listed and left out of the rates. Every wrong accept is published. CORD is public, so we cannot rule out that Patram saw it in training.

## Development result (rules were tuned on these)

98 labelled receipts. Plain Patram accepted 97 with 1 wrong. The receipt rules accepted 84 with 0 wrong and sent 14 for review. This is not a test result.

## Held-out test result, 22 December 2026

All 100 test receipts were read with no read errors and scored once with the frozen rules. Five have no usable total label, so the rates use 95.

| 95 labelled test receipts | Accepted | Wrong accepts | Accuracy when accepted | Sent for review |
|---|---:|---:|---:|---:|
| Plain Patram | 92 (96.8%) | 4 | 95.7% (95% CI 89.3 to 98.3) | 3 not parsed |
| **Pramaan receipt rules** | **69 (72.6%)** | **0** | **100%** (95% CI 94.7 to 100) | 26 |

All four plain Patram errors were sent for review:

| Receipt | Patram said | Label | What the wrong number was |
|---|---:|---:|---|
| `r0f6a25eb66f` | 40,500 | 60,500 | a number not printed on the receipt |
| `r2421927a282` | 62,000 | 61,799 | cash handed over |
| `r2c73d02e152` | 200,200 | 198,000 | cash handed over |
| `rd7bb9ae6973` | 334,011 | 334,000 | total before rounding |

**How to read this.** Zero wrong in 69 accepts does not mean the true rate is zero: over 95 receipts, the 95% interval for wrong accepts reaches 3.9%. Four errors against none is too few to call significant (exact McNemar p = 0.125). The cost is 26 receipts for a person to check, and 19 of those had a correct Patram answer. Acceptance also fell from 85.7% on the development receipts to 72.6% here.

**Receipts without a usable label.** Two of the five were accepted: `r885a3bc80bd` at 20,000 and `r50fb8ed728f` at 3,112,800. We looked at both images after scoring and the amounts appear right, but they are not counted.

**Limits.** This covers one field on Indonesian retail receipts. It is not evidence about real Indian invoices, and these rules are separate from the invoice system behind the main result.

## Repeat the scoring

```sh
python scripts/receipts/evaluate.py results/receipts_test/reads.jsonl results/receipts_test/gold.jsonl /tmp/receipts-check
```

This needs no GPU. Receipt images are not copied here; get them from the dataset. The reads and labels in `results/receipts_dev` and `results/receipts_test` derive from CORD-v2 by NAVER Clova (CC BY 4.0). Labels were reduced to the total field and receipts given new ids.
