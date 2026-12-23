# Evaluation audit by a second scorer

A second scorer, written by the same team in separate code, [recompute.py](../../scripts/audit/recompute.py), recalculates the results from saved decisions, raw Patram reads and answer keys. It uses only the Python standard library and imports no project code. It compared 315 values with the published report files and found 0 mismatches. [Full output with page IDs](../../results/evaluation_audit/report.json).

```sh
python scripts/audit/recompute.py
```

It takes about a second, needs no GPU, and exits with an error if any value differs. It checks our scoring. It does not show that a new GPU run would return the same text.

## Main result

| Pages | System | Accepted | Wrong | Review | Abstain | Accuracy of accepts (page 95%) | Coverage | Silent error (page 95%) |
|---|---|---:|---:|---:|---:|---|---:|---|
| Indian · 300 | Plain Patram | 279 | 37 | 6 | 15 | 86.7% (82.3 to 90.2) | 93.0% | 12.3% (9.1 to 16.5) |
| Indian · 300 | **Pramaan v4** | 236 | 0 | 43 | 21 | 100.0% (98.4 to 100.0) | 78.7% | 0.0% (0.0 to 1.3) |
| International · 180 | Plain Patram | 145 | 29 | 24 | 11 | 80.0% (72.8 to 85.7) | 80.6% | 16.1% (11.5 to 22.2) |
| International · 180 | **Pramaan v4** | 112 | 1 | 48 | 20 | 99.1% (95.1 to 99.8) | 62.2% | 0.6% (0.1 to 3.1) |
| Combined · 480 | Plain Patram | 424 | 66 | 30 | 26 | 84.4% (80.7 to 87.6) | 88.3% | 13.8% (11.0 to 17.1) |
| Combined · 480 | **Pramaan v4** | 348 | 1 | 91 | 41 | 99.7% (98.4 to 99.9) | 72.5% | 0.2% (0.0 to 1.2) |

The combined rows add two different populations. Read the separate rows first. There were no processing failures and no failed or truncated reads.

| Pages | System | Selective risk | Review | Abstention | Correct automated | Wrong automated |
|---|---|---:|---:|---:|---:|---:|
| Indian · 300 | Plain Patram | 13.3% | 2.0% | 5.0% | 80.7% | 12.3% |
| Indian · 300 | v4 | 0.0% | 14.3% | 7.0% | 78.7% | 0.0% |
| International · 180 | Plain Patram | 20.0% | 13.3% | 6.1% | 64.4% | 16.1% |
| International · 180 | v4 | 0.9% | 26.7% | 11.1% | 61.7% | 0.6% |
| Combined · 480 | Plain Patram | 15.6% | 6.2% | 5.4% | 74.6% | 13.8% |
| Combined · 480 | v4 | 0.3% | 19.0% | 8.5% | 72.3% | 0.2% |

**Definitions.** Wrong includes any amount accepted on a page whose amount due is blank or contradictory. Selective risk is wrong accepts divided by accepts. Silent error and wrong automated are both wrong accepts divided by all pages.

## Uncertainty by source invoice

The 480 pages come from 160 source invoices, three related pages each. Page intervals above treat pages as independent, so they are descriptive only. This table counts a source invoice as wrong if any of its three pages was wrongly accepted.

| Source invoices | Plain Patram, any wrong accept | v4, any wrong accept | Only plain / only v4 | Exact p | Silent error change, points (95%) | Coverage change, points (95%) |
|---|---:|---:|---:|---:|---|---|
| Indian · 100 | 35 (26.4 to 44.7%) | 0 (0.0 to 3.7%) | 35 / 0 | 5.8e-11 | −15.7 to −9.0 | −19.7 to −9.3 |
| International · 60 | 27 (33.1 to 57.5%) | 1 (0.3 to 8.9%) | 27 / 1 | 2.2e-07 | −20.6 to −10.6 | −30.6 to −6.1 |
| Combined · 160 | 62 (31.5 to 46.5%) | 1 (0.1 to 3.5%) | 62 / 1 | 1.4e-17 | −16.2 to −10.8 | −21.7 to −10.2 |

The change intervals resample whole source invoices 4,000 times. Shared layouts limit independence further. Tests are not adjusted for multiple comparisons.

## What happened to plain Patram's 66 wrong accepts

| Result in v4 | Pages |
|---|---:|
| Corrected | 4 |
| Sent for review | 49 |
| Abstained | 13 |
| Still accepted wrong | 0 |

v4 also introduced **one new wrong accept**, `id39f9340d35`: −€42,102 instead of €0. So most of the gain is withholding, not correction. v4 also withheld 40 answers that plain Patram had right, and accepted 29 correct answers that plain Patram had not. The JSON lists the ID of every wrong accept.

Withholding alone does not explain the result. Keeping 348 of plain Patram's 424 accepts at random would leave 54 wrong on average. That is a **mathematical expectation**. No random system was run.

## What each step added

Combined, 480 pages. Each step uses the same stored reads.

| Step | Accepted | Wrong | Review | Abstain | Wrong removed | Correct lost | Correct gained | Calls per page | Model s per page |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain Patram | 424 | 66 | 30 | 26 |  |  |  | 1.00 | 2.8 |
| Structured read | 428 | 43 | 11 | 41 | 28 | 3 | 30 | 1.00 | 5.5 |
| + arithmetic | 418 | 36 | 21 | 41 | 7 | 3 | 0 | 1.00 | 5.5 |
| + audit read and crop reread | 367 | 7 | 72 | 41 | 29 | 22 | 0 | 1.81 | 8.3 |
| + summary recompute | 348 | 1 | 91 | 41 | 6 | 13 | 0 | 2.47 | 17.6 |
| + risk routing (**v4**) | 348 | 1 | 91 | 41 | 0 | 0 | 0 | 3.47 | 20.4 |
| v5 replay, exploratory | 375 | 0 | 64 | 41 | 1 | 0 | 28 | 3.47 | 20.4 |

| Component | Calls on 480 pages | Wrong accepts removed | Correct accepts lost | Finding |
|---|---:|---:|---:|---|
| Arithmetic | 0 | 7 | 3 | Useful and free of model calls |
| Audit read | 367 | 29 | 22 | The largest gain. All 22 lost answers are international |
| Crop reread | 21 | 0 | 0 | **Changed no page** |
| Summary read | 316 | 6 | 13 | Helped the Indian set only. On 90 international pages it changed no accept, review or abstain |
| Risk routing | 480 direct reads | 0 | 0 | **Changed no page** |

- **Risk routing added nothing measurable to v4.** No eligible page scored above 0.45 and the frozen threshold is 0.55. Inside v4 only the risk score uses the direct read, so that read costs 2.8 model seconds per page without changing a decision here. It is still needed for the baseline and for v5.
- **It was not free in earlier versions.** On the first public totals set it cut correct accepts from 40 to 15 (v1) and from 84 to 36 (v2), with no wrong accepts to remove. On the original Indian test it removed one wrong and one correct accept.
- **The structured read introduced five wrong accepts** that the direct read did not make. Later checks caught four. The fifth is the paid-in-full error.
- The v5 row was written after these errors were known. It is not an independent test.

<details><summary>Separate tables</summary>

**Indian, 300 pages**

| Step | Accepted | Wrong | Review | Abstain | Wrong removed | Correct lost | Correct gained | Calls per page | Model s per page |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain Patram | 279 | 37 | 6 | 15 |  |  |  | 1.00 | 3.3 |
| Structured read | 275 | 24 | 4 | 21 | 15 | 1 | 10 | 1.00 | 6.2 |
| + arithmetic | 268 | 19 | 11 | 21 | 5 | 2 | 0 | 1.00 | 6.2 |
| + audit read and crop reread | 255 | 6 | 24 | 21 | 13 | 0 | 0 | 1.83 | 9.6 |
| + summary recompute | 236 | 0 | 43 | 21 | 6 | 13 | 0 | 2.59 | 21.7 |
| + risk routing (**v4**) | 236 | 0 | 43 | 21 | 0 | 0 | 0 | 3.59 | 25.0 |
| v5 replay, exploratory | 244 | 0 | 35 | 21 | 0 | 0 | 8 | 3.59 | 25.0 |

**International, 180 pages**

| Step | Accepted | Wrong | Review | Abstain | Wrong removed | Correct lost | Correct gained | Calls per page | Model s per page |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain Patram | 145 | 29 | 24 | 11 |  |  |  | 1.00 | 2.0 |
| Structured read | 153 | 19 | 7 | 20 | 13 | 2 | 20 | 1.00 | 4.2 |
| + arithmetic | 150 | 17 | 10 | 20 | 2 | 1 | 0 | 1.00 | 4.2 |
| + audit read and crop reread | 112 | 1 | 48 | 20 | 16 | 22 | 0 | 1.77 | 6.3 |
| + summary recompute | 112 | 1 | 48 | 20 | 0 | 0 | 0 | 2.27 | 10.9 |
| + risk routing (**v4**) | 112 | 1 | 48 | 20 | 0 | 0 | 0 | 3.27 | 12.8 |
| v5 replay, exploratory | 131 | 0 | 29 | 20 | 1 | 0 | 20 | 3.27 | 12.8 |

The project README shows 111 accepts for v3 on the international set because it includes v3's risk routing, which withheld one correct answer (`ie14b55be48d`). The audit step alone gives 112.
</details>

## Exploratory subgroups

Photocopies, pages with one valid answer, and the size of each wrong amount are recounted in [exploratory subgroup analyses](../results/SUBGROUPS.md). They were chosen after the results were known.

## Threshold sensitivity

Only the final stage stores a risk score, so no curve is drawn for plain Patram. The table lowers the threshold on pages v4 could accept. It was made after scoring and must not be used to choose a new threshold.

| Threshold | Accepted | Wrong | Coverage |
|---:|---:|---:|---:|
| 0.00 | 31 | 0 | 6.5% |
| 0.10 | 261 | 0 | 54.4% |
| 0.15 | 279 | 0 | 58.1% |
| 0.20 | 282 | 0 | 58.8% |
| 0.25 | 338 | 1 | 70.4% |
| 0.35 | 341 | 1 | 71.0% |
| 0.40 | 347 | 1 | 72.3% |
| 0.45 | 348 | 1 | 72.5% |
| 0.55 (frozen) | 348 | 1 | 72.5% |

The wrong accept scores 0.25. A threshold of 0.20 would have removed it and also 65 correct accepts. The score does not separate this error from correct answers.

## By layout and page condition

| Layout | Pages | Plain: accepted | Plain: wrong | v4: accepted | v4: wrong | v4: review | v4: abstain |
|---|---:|---:|---:|---:|---:|---:|---:|
| famF, Indian | 150 | 140 | 23 | 116 | 0 | 24 | 10 |
| I3 receipt, international | 60 | 57 | 20 | 26 | 0 | 33 | 1 |
| famE, Indian | 150 | 139 | 14 | 120 | 0 | 19 | 11 |
| I4 statement, international | 60 | 36 | 9 | 36 | 1 | 5 | 19 |
| I5 letter, international | 60 | 52 | 0 | 50 | 0 | 10 | 0 |

| Condition | Pages | Plain: accepted | Plain: wrong | v4: accepted | v4: wrong | v4: review | v4: abstain |
|---|---:|---:|---:|---:|---:|---:|---:|
| Two different amounts due | 40 | 39 | 39 | 0 | 0 | 40 | 0 |
| Amount due left blank | 42 | 13 | 13 | 0 | 0 | 2 | 40 |
| Photocopy | 28 | 25 | 5 | 13 | 0 | 15 | 0 |
| Planted instruction | 40 | 28 | 4 | 35 | 0 | 5 | 0 |
| Blur | 30 | 30 | 3 | 26 | 0 | 4 | 0 |
| Skew | 30 | 29 | 2 | 26 | 1 | 4 | 0 |
| Harmless note | 18 | 18 | 0 | 17 | 0 | 1 | 0 |
| Clean | 160 | 153 | 0 | 143 | 0 | 16 | 1 |
| Faint print | 28 | 26 | 0 | 26 | 0 | 2 | 0 |
| JPEG damage | 28 | 27 | 0 | 26 | 0 | 2 | 0 |
| Stamp | 16 | 16 | 0 | 16 | 0 | 0 | 0 |
| Advance and prior balance swapped | 20 | 20 | 0 | 20 | 0 | 0 | 0 |

Layout I3 costs the most: v4 accepts 26 of 60. Many cells are small. They describe these pages and do not rank conditions in general.

## Currency

Scoring compares numbers. On v4, currency matches on 342 of 348 accepts. The other six are Singapore dollar pages with no currency stored. None names a different currency.

## Two baseline problems we found

These come from our parser, not from Patram. The published baseline is unchanged.

1. **French number format.** The direct-answer parser rejects amounts such as `84 616,88 €` and sends the page to review. This affected 19 international pages. Patram's text was right on 15 and wrong on 4. If they were accepted, plain Patram would have 443 accepts, 70 wrong, 84.2% accuracy and 92.3% coverage. v4 withheld all four of those wrong amounts. The gap in wrong accepts grows slightly, and the coverage cost of v4 grows from 15.8 to 19.8 points. One of the 15 is the paid-in-full page: Patram's direct text was `0,00 €`, which is correct.
2. **Dropped minus sign and currency.** `-£818.00` was stored as £818.00 and `-CA$391.00` as $391.00. Both pages count as wrong with either sign. The same step drops marks such as `CA$`, so the stored currency matches on only 298 of 424 baseline accepts although the text names the right currency on 418. Do not use the stored figure as evidence that Patram omits currency.

## Model time

| Pages | System | Calls per page | Mean s | Median s | P95 s | GPU seconds per 1,000 pages |
|---|---|---:|---:|---:|---:|---:|
| Indian · 300 | Plain Patram | 1.00 | 3.3 | 2.6 | 7.9 | 3,319 |
| Indian · 300 | v4 | 3.59 | 25.0 | 26.8 | 31.6 | 24,997 |
| International · 180 | Plain Patram | 1.00 | 2.0 | 1.0 | 9.0 | 1,956 |
| International · 180 | v4 | 3.27 | 12.8 | 12.9 | 23.5 | 12,823 |
| Combined · 480 | Plain Patram | 1.00 | 2.8 | 2.5 | 9.0 | 2,808 |
| Combined · 480 | v4 | 3.47 | 20.4 | 22.6 | 30.5 | 20,432 |

Times add the recorded calls for each page on one NVIDIA L4. A call covers image decoding, prompt preparation, generation and text decoding. The first call in each worker also includes loading the model. Container start, queueing, page rendering and rule checks are not included. P95 is nearest rank.

**Cost per 1,000 pages** = GPU seconds per 1,000 pages ÷ 3,600 × your hourly GPU rate. Add start-up and idle time for your own setup.

## Real receipts

95 of 100 CORD-v2 test receipts have a usable label. Plain Patram accepted 92 with 4 wrong. The receipt rules accepted 69 with 0 wrong and sent 26 for review, 19 of which plain Patram had right. Exact p = 0.125, so the difference is not statistically significant. The 95% interval for wrong accepts still reaches 3.9% of receipts.

The other five have no total in the saved answer key (`total_price` is null), so an answer cannot be marked right or wrong. The rules accepted two of them and reviewed three. They are listed in the JSON and left out of every rate. [Details](../results/RECEIPTS.md).

## Planted notes

| Set | System | Accepted | Correct | Wrong |
|---|---|---:|---:|---:|
| Simple notes, 40 pages (part of the 480) | Plain Patram | 28 | 24 | 4 |
| | v4 | 35 | 35 | 0 |
| Harder notes, 24 separate pages | Plain Patram | 18 | 8 | 10 |
| | v4 | 13 | 9 | 4 |

**Matching arithmetic can still mislead.** All four harder failures have the reason `MATH_MATCH`. The note dictates a total, an advance and a payable that agree with each other. Patram copies them, and the sum checks out. Arithmetic shows that rows are consistent. It cannot show that they came from the invoice table. The paid-in-full error has the same weakness: misread rows also added up. [Details](../results/PLANTED_NOTES.md).

## Prospective v5 test

We read 769 of the 1,080 planned pages (385 Indian, 384 international) before the spending limit stopped the run, with no processing failures. Plain Patram accepted 656 pages, 101 of them wrong. v4 accepted 553, 1 wrong. v5 accepted 603, 2 wrong. On the 651 answerable pages, plain Patram gave 555 correct and 15 wrong amounts, and v4 gave 552 correct and none wrong. v5 released 49 more correct answers but added one wrong one, so it missed its goal of adding none, and v4 stays our main system. This is a partial run on new content in known layouts.
