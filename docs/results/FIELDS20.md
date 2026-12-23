# 20 GST invoice fields

On 200 unseen synthetic invoices, plain Patram accepted **95** wrong values. Pramaan accepted **2**, while still accepting **91.9%** of the values printed on the pages.

This is a second system beside the frozen payable-amount policy v4, which it does not change.

## Result

| System | Accepted | Share of printed values | Wrong accepted | Accuracy of accepted | Wrong per 1,000 fields (95% interval) |
|---|---:|---:|---:|---:|---:|
| Plain Patram 1.5 | 3,329 | 100.0% | 95 | 97.15% | 23.75 (19.0 to 28.75) |
| **Pramaan, 20 fields** | 3,054 | 91.9% | 2 | 99.94% | 0.5 (0.0 to 1.25) |

All systems use the same recorded Patram reads. 200 pages have 4,000 fields, of which 3,322 are printed. The interval resamples whole pages.

**Both mistakes:** a state name such as `JHARKHAND(20)` was accepted as the PO number on a page that prints none. We left them in the score and did not change the rules afterwards.

## What each part adds

| Removed or added | Accepted | Share of printed values | Wrong accepted | Accuracy of accepted | Wrong per 1,000 fields (95% interval) |
|---|---:|---:|---:|---:|---:|
| No second reads | 3,061 | 92.1% | 6 | 99.80% | 1.5 (0.5 to 2.75) |
| No printed checks | 3,208 | 96.5% | 33 | 98.97% | 8.25 (5.5 to 11.25) |
| Extra page-quality rule | 2,688 | 80.9% | 1 | 99.96% | 0.25 (0.0 to 0.75) |

The page-quality rule was dropped on practice pages, before the test. Here it would have stopped one of the two mistakes and withheld 366 more values.

## How it works

1. Patram 1.5 reads the page three times: the whole page, then an enlarged top and an enlarged bottom.
2. A value needs a matching second read, or proof printed on the page.
3. Plain code checks the GSTIN check digit, taxable value plus tax and round-off, words against figures, advance and old balance, dates, state and IFSC format.
4. Any conflict sends the value to a person. A value that is not printed gets no answer.
5. If only one read of a GSTIN passes the official check digit and the others look like slips of it, that read is used.

## By field

| Field | Printed | Plain wrong | Pramaan accepted | Pramaan wrong |
|---|---:|---:|---:|---:|
| supplier name | 200 | 0 | 197 | 0 |
| supplier gstin | 200 | 22 | 172 | 0 |
| buyer name | 200 | 0 | 197 | 0 |
| buyer gstin | 187 | 25 | 175 | 0 |
| invoice number | 200 | 0 | 199 | 0 |
| invoice date | 200 | 0 | 200 | 0 |
| due date | 191 | 0 | 191 | 0 |
| po number | 192 | 2 | 194 | 2 |
| place of supply | 197 | 0 | 197 | 0 |
| taxable value | 200 | 0 | 176 | 0 |
| cgst | 107 | 0 | 96 | 0 |
| sgst | 107 | 0 | 96 | 0 |
| igst | 93 | 0 | 82 | 0 |
| round off | 195 | 1 | 175 | 0 |
| invoice total | 200 | 0 | 159 | 0 |
| amount in words | 188 | 0 | 165 | 0 |
| advance paid | 40 | 5 | 40 | 0 |
| previous balance | 40 | 0 | 35 | 0 |
| amount payable | 200 | 9 | 160 | 0 |
| bank ifsc | 185 | 31 | 148 | 0 |

## By page condition

| Condition | Printed values | Plain wrong | Pramaan accepted | Pramaan wrong |
|---|---:|---:|---:|---:|
| blur | 419 | 11 | 92.6% | 1 |
| clean | 852 | 19 | 92.7% | 0 |
| faint | 421 | 14 | 91.0% | 0 |
| jpeg | 413 | 20 | 90.1% | 0 |
| phone | 411 | 10 | 93.2% | 0 |
| photocopy | 397 | 11 | 91.7% | 1 |
| skew | 409 | 10 | 91.0% | 0 |

## How the test was kept fair

- Rules were tuned on 80 practice pages with layouts L1 to L4. The 200 test pages use layouts L5 to L8.
- The [plan](../../results/fields20/PLAN.md) lists the prompts, the pages, the answers and the final rules by hash. They were fixed before any test read was opened, and the test was scored once.
- Practice: 39 wrong of 1,343 accepted for plain Patram, 1 of 1,222 for Pramaan.

## Limits

- The invoices are synthetic and made by this project. The kinds of damage also appear in practice.
- Companies, GSTINs and bank codes are invented. The rules cannot tell whether a valid number belongs to the right company.
- Real photographed invoices are harder. There, printed tax lines often do not reconcile and go to a person.
- Do not compare the rates here with the 480-page payable-amount test, which counts pages, or with other teams' own test sets.

## Check it

```sh
python scripts/fields/score.py results/fields20/test/reads.jsonl results/fields20/test/gold.jsonl      # no GPU
python scripts/fields/make_pages.py my_test --split test --n 200 --seed 9241                            # the same pages, byte for byte (needs Chromium)
python scripts/fields/read_pages.py my_test reads.jsonl --model-path /path/to/patram                    # one 24 GB GPU, about a minute a page
```
