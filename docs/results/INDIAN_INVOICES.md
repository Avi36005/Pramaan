# Real Indian invoice photos

We read 303 real photographed Indian invoices with Patram 1.5: 169 grocery invoices and 134 pharmacy bills. Rules were chosen on 94 practice photos. The other 209 are the test.

## Result for the frozen system, v4

| 209 test photos | Accepted | Wrong | Right when accepted (95%) | Review | No answer |
|---|---:|---:|---|---:|---:|
| Plain Patram 1.5 | 164 | 14 | 91.5% (86.2 to 94.8) | 1 | 44 |
| **Pramaan v4** | **48** | **2** | **95.8% (86.0 to 98.8)** | 144 | 17 |

**v4 is too cautious on real photos.** It made 12 fewer mistakes, and none that plain Patram did not also make (exact p = 0.0005). But it accepted only 23% of the photos, against 78% for plain Patram. Accepting fewer pages prevents some mistakes by itself: a random 48 of the 164 would hold about 4 wrong amounts. So this test does not prove that v4 picks the right pages. On 30 photos Patram's structured reply was unusable, so v4 held them back.

## A rule for real photos

Five readings of the amount are compared: the plain question, the structured question, the whole-page read, an enlarged bottom part, and the amount in words. An amount is accepted when at least three agree and the words, if readable, do not disagree. [Code](../../src/pramaan/five_reads.py).

| 94 practice photos | Accepted | Wrong |
|---|---:|---:|
| Plain Patram 1.5 | 69 | 7 |
| Pramaan v4 | 22 | 2 |
| Pramaan, five readings | 67 | 1 |

These practice numbers look better than a fair test would, because the rule was picked from about 20 on these same photos.

<!-- five-reading-result -->
**The test of this rule is still running.** The rule is locked. It will be scored once on the 209 test photos and reported here, good or bad.

## How it was kept fair

- The [plan](../../results/indian/PLAN.md), answers, split and scoring code were fixed by hash before Patram read any photo.
- Photos of the same invoice stay in the same part. The 209 test photos show 183 invoices. Suppliers do repeat across the two parts.
- v4 is the published system, unchanged.
- We already knew the test totals of plain Patram and v4 when we chose the five-reading rule. We had not looked at any single test page's result.
- 28 test photos show no final amount, such as page 1 of 2. Accepting any amount there counts as wrong.

## Limits

- **Answers.** Claude labelled the photos by a [written rule](../../results/indian/LABEL_RULE.md), before any reading. The project owner then checked 20 of the 303 and confirmed all 20. The rest have had no second check.
- **Range.** Two sources, grocery and pharmacy only. They do not represent all Indian invoices.
- **One field.** Only the amount payable is scored here. The [20-field test](FIELDS20.md) uses synthetic invoices.
- **Public data.** We cannot rule out that Patram saw these images in training.

## Data and privacy

| Source | Photos | Licence |
|---|---:|---|
| [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset), Surajit Sadhukhan | 169 | CC BY 4.0 |
| [indian-pharmacy-invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices), rajdeepsingh67, from the Medical Bills Dataset by dhruvasingh | 134 | CC BY 4.0 |

We turned the photos upright and covered tax numbers, bank details, phone numbers, e-mail addresses and QR codes before they left our computer. We later found that part of one supplier's phone number had been missed on one photo. We do not republish the images. The repository holds amounts, decisions and file names only, without names or addresses.

## Check it

```sh
python scripts/indian/score.py results/indian/practice.jsonl      # no GPU
```
