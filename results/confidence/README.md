# Is Patram's own confidence enough?

**No, not on these pages.** Patram gives a probability to every token it writes. We kept only its most confident answers, as many as Pramaan accepted, and counted the wrong ones.

| Same number accepted | Patram's confidence, lowest token | Patram's confidence, average | **Pramaan** |
|---|---:|---:|---:|
| 348 amounts, from 480 pages | 28 wrong | 24 wrong | **1 wrong** |
| 3,054 GST fields, from 200 invoices | 29 wrong | 23 wrong | **2 wrong** |

Without any check, plain Patram accepts 424 amounts with 66 wrong, and 3,329 fields with 95 wrong.

## With a cut-off chosen on practice pages

In real use nobody knows the best cut-off for new pages. So we chose the loosest one with at most 1% wrong on practice pages, then used it unchanged on the test pages.

| | Accepted | Wrong | Share wrong |
|---|---:|---:|---:|
| Amounts, lowest token | 103 | 6 | 5.8% |
| Amounts, average | 140 | 5 | 3.6% |
| **Amounts, Pramaan v4** | **348** | **1** | **0.3%** |
| Fields, lowest token | 3,040 | 28 | 0.9% |
| Fields, average | 3,076 | 24 | 0.8% |
| **Fields, Pramaan** | **3,054** | **2** | **0.07%** |

For fields, the cut-off held the 1% it was set for. For amounts it did not.

## Keep in mind

- Confidence needs one reading per page. Pramaan uses several, so it needs more time.
- The pages, the answers and Pramaan's results were already known when we planned this. Only the confidence values are new. The [plan](PLAN.md) was published before Patram read any page for this test.
- All pages are synthetic. We tested two simple scores with one cut-off each. A trained confidence model might do better.
- The first table is generous to confidence, because its cut-off is placed with knowledge of the test pages.
- We read the pages again to get the probabilities. The text was the same on 479 of 480 amount pages and on all 200 field pages.
- Run on 25 December 2026 on one Colab L4: 1,060 pages, 2.1 hours of model time.

## Check it without a GPU

```sh
python scripts/confidence/score.py
```

It rebuilds every number here from the stored readings and compares them with [`score.json`](score.json).
