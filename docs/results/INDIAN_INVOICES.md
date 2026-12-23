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

These practice numbers can look better than a fair test, because the rule was picked from about 20 on these same photos. The fair test is below.

## Test result for the five-reading rule

The rule was locked, then scored once on the 209 test photos.

| 209 test photos | Accepted | Wrong | Right when accepted (95%) | Review | No answer |
|---|---:|---:|---|---:|---:|
| Plain Patram 1.5 | 164 | 14 | 91.5% (86.2 to 94.8) | 1 | 44 |
| Pramaan v4 | 48 | 2 | 95.8% (86.0 to 98.8) | 144 | 17 |
| **Pramaan, five readings** | **162** | **1** | **99.4% (96.6 to 99.9)** | 28 | 19 |

**Almost the same coverage, 13 fewer wrong amounts.** It made no mistake that plain Patram did not also make (exact p = 0.0002). Accepting fewer pages cannot explain this: a random 162 of plain Patram's 164 would still hold about 14 wrong amounts.

| Part | Plain Patram, wrong of accepted | Five readings, wrong of accepted |
|---|---:|---:|
| Grocery, 110 photos | 5 of 72 | 0 of 73 |
| Pharmacy, 99 photos | 9 of 92 | 1 of 89 |
| Each invoice counted once, 183 | 12 of 147 | 1 of 144 |

## How it was kept fair

- The [plan](../../results/indian/PLAN.md), answers, split and scoring code were fixed by hash before Patram read any photo.
- Photos of the same invoice stay in the same part. The 209 test photos show 183 invoices. Suppliers do repeat across the two parts.
- v4 is the published system, unchanged.
- We already knew the test totals of plain Patram and v4 when we chose the five-reading rule. We had not looked at any single test page's result.
- 28 test photos show no final amount, such as page 1 of 2. Accepting any amount there counts as wrong.

## Limits

- **Answers.** Claude labelled the photos by a [written rule](../../results/indian/LABEL_RULE.md), before any reading. The project owner has checked 78 of the 303, as described below. The other 225 have had no second check that we count.
- **Range.** Two sources, grocery and pharmacy only. They do not represent all Indian invoices.
- **More time.** The rule needs three more Patram reads. They took 49.7 seconds per photo on average on an L4, on top of the first two.
- **A second try on the same photos.** The five-reading rule was made after we knew v4’s totals here. A new set of real photos would be a stronger test.
- **One field.** Only the amount payable is scored here. The [20-field test](FIELDS20.md) uses synthetic invoices.
- **Public data.** We cannot rule out that Patram saw these images in training.

## A person's check of the answers

On 23 December, after scoring, the project owner read 58 test photos with the answer key hidden and typed the final amount. They were 48 difficult photos (every one not already checked where the five-reading rule withheld an amount, or where any of the three systems was wrong) and 10 random others. This adds to 20 checked earlier, 13 of them test photos.

**55 of 58 matched the key**, including all 10 random ones. We kept the key as it was and list the three differences:

| Photo | Our key | Owner | What the page shows |
|---|---:|---:|---|
| `g088` | ₹2,709.00 | ₹2,709.01 | Net amount 2,709.01, then a rounded, overprinted 2,709.00. The words say 2,709 |
| `g098` | ₹15,507.00 | ₹15,507.09 | A pen mark crosses the last digit. The words say 15,507 only |
| `p080` | ₹603.00 | No amount | The total is outside the picture. The words say 603 |

| Wrong amounts accepted | With our key | With the owner's answers |
|---|---:|---:|
| Plain Patram 1.5 | 14 of 164 | 13 of 164 |
| Pramaan v4 | 2 of 48 | 1 of 48 |
| **Pramaan, five readings** | **1 of 162** | **1 of 162** |

One limit: a few minutes earlier the owner had clicked quickly through these photos with the key visible, marking all of them right. That pass was too fast to count as a check, so we do not use it, but it means the second reading was not fully blind. [Answers](../../results/indian/owner_check.json) · [Script](../../scripts/indian/check_blind.py)

## Data and privacy

| Source | Photos | Licence |
|---|---:|---|
| [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset), Surajit Sadhukhan | 169 | CC BY 4.0 |
| [indian-pharmacy-invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices), rajdeepsingh67, from the Medical Bills Dataset by dhruvasingh | 134 | CC BY 4.0 |

We turned the photos upright and covered tax numbers, bank details, phone numbers, e-mail addresses and QR codes before they left our computer. A second check on 23 December 2026 found that this first pass had missed details on 12 of the 303 photos: phone numbers, one e-mail address, one GST number, one 12-digit ID number and one patient's first name. Those photos had already been read on our private cloud GPU. All of them come from the public datasets above, and we have since covered these details in our own copies. We do not republish the images. The repository holds amounts, decisions and file names only, without names or addresses.

## Check it

```sh
python scripts/indian/score.py results/indian/test.jsonl          # no GPU
python scripts/indian/score.py results/indian/practice.jsonl
python scripts/indian/check_blind.py                             # the owner's check
```
