# Real receipts · CORD-v2

Real photographed and scanned Indonesian receipts, not synthetic pages. This tests a neighbouring task, the printed **total**, because no openly licensed set of real invoices with payable-amount labels was suitable ([review](DATA_RESEARCH.md)).

## Plan, committed before the test answers were opened

- **Data.** [CORD-v2](https://huggingface.co/datasets/naver-clova-ix/cord-v2) by NAVER Clova, CC BY 4.0, revision `7f0115a4b758a71d6473b8d085751692da2fef98`. Rules were developed on the 100 validation receipts only. The test uses all 100 test receipts, once.
- **Reads.** The same Patram revision and the same `invoice_total` prompts as the invoice system. No prompt was changed for receipts.
- **Rules.** [rules.py](../scripts/receipts/rules.py), SHA-256 `2e7c6d563b55919bad6450ca331e5e100869a7be1730ccb039d82f4521305436`. Rupiah parsing is new, since the invoice parser treats `20.000` as ambiguous. Accept needs two reads to agree **and** a printed relation that proves the amount: cash minus change, amount paid, subtotal plus tax, or items adding up. Anything else goes to review.
- **Sealed key.** SHA-256 `e5ab0dd7c8d11b6c66bdedb296489f17db7afc888977979f230ce54f2a785c59`. Test inputs `5b253633e9fa2bd16b4b24bb5c6060d8d41b641556f9dde9117413b3426dfc34`.
- **Baseline.** Plain Patram: the direct answer, parsed by the same rupiah parser, always accepted.
- **Scoring.** Exact rupiah match with `total_price`. Receipts without a usable label are listed and left out of the rates. Every wrong accept is published. CORD is public, so we cannot rule out that Patram saw it in training.

## Development result (rules were tuned on these)

98 labelled receipts. Plain Patram accepted 97 with 1 wrong. The receipt rules accepted 84 with 0 wrong and sent 14 for review. This is not a test result.
