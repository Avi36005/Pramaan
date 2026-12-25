# Results, every version, every caveat

The v1 to v4 numbers below are recomputed by `python scripts/reproduce.py` from the frozen files in `results/`.
A = accepted, W = wrong among accepted, R = sent for review, U = abstained (no answer), N = pages.
"Wrong" includes any value accepted on a page whose correct action is review (conflict) or abstain (missing).
Silent error = W / N. Intervals are Wilson 95%. Paired tests are exact McNemar on wrong-accepted pages.

Stages: **B0** plain Patram (one direct question) · **B1** structured rows, Patram's payable row trusted ·
**V1** + deterministic arithmetic · **V2** + audit read (v3) and summary-block recompute (v4) · **V3** + frozen risk
threshold.

## Timeline

| Version | Change | Fitted on | Evaluated on |
|---|---|---|---|
| v1 | B0/B1/V1/V2/V3 pipeline; policy-v1 (t = 0.35) | stress_calibration | invoice_totals (pre-registered) |
| v2 | parser: S$/CA$/A$/AED, decimal comma for EUR/CHF; due label outranks role tag | same policy re-fitted, identical | stress_test, invoice_extraction, invoice_totals (post-hoc) |
| v3 | image-quality risk feature, adaptive crop, audit ignores date/terms rows; policy-v3 (t = 0.55) | pooled: intl_calib, hb_calib, stress_calibration | intl_heldout (new), reruns of the others |
| v4 | A2 summary-block recompute when the payable is arithmetically unchecked; policy-v4 (t = 0.55) | same pooled calibration splits | **stress_fresh, intl_fresh (new pages, reused layouts)** |

Every policy was frozen before the test labels it was scored against were opened. The v4 fix was motivated by
v2/v3 stress_test failures (diagnosed from raw outputs) and is therefore evaluated only on newly generated pages.

## v4 headline: new pages, scored once

The pages were generated after v4 was frozen. Their layout families (famE/famF and I3–I5) also appeared in earlier tests,
so this measures new content in known layouts. Each source invoice gives three related pages.

### stress_fresh (N = 300: 258 answerable, 20 conflict, 22 missing)

| Stage | A | W | R | U | Accepted accuracy | Silent error |
|---|---:|---:|---:|---:|---|---|
| B0 | 279 | 37 | 6 | 15 | 86.7% (82.3–90.2) | 12.3% (9.1–16.5) |
| B1 | 275 | 24 | 4 | 21 | 91.3% (87.3–94.1) | 8.0% (5.4–11.6) |
| V1 | 268 | 19 | 11 | 21 | 92.9% (89.2–95.4) | 6.3% (4.1–9.7) |
| V2 | 236 | 0 | 43 | 21 | 100% (98.4–100) | 0.0% (0.0–1.3) |
| **V3** | **236** | **0** | **43** | **21** | **100% (98.4–100)** | **0.0% (0.0–1.3)** |

Same stored reads through v3 code: V3 A 255, W 6, R 24, U 21 (2.0%, 0.9–4.3).
v3 code → v4: wrong only in v3 6, only in v4 0, **p = 0.031**. B0 → v4: 37 vs 0, p < 0.001.
The six v3 errors: four photocopy prior-balance misreads (`3e940d4e338e`, `a982cc48d42a`, `dd5054050e01`,
`eca4de539bea`), one blur off-by-one-paisa (`122b941fbbe2`), one skewed page where the structured and audit reads both gave Balance Due as "Rs. (6,800.00)" while the answer is ₹6,82,810.88 (`79e104ac8fca`; a negative-payable rule would also block this).

Cost of the fix: coverage 85.0% → 78.7%. Fifteen answerable pages that B0 got right were not accepted by v4; on 13
of them v4's own value was right and the A2 summary read disagreed (`SUMMARY_MATH_CONFLICT` false alarms).

### intl_fresh (N = 180: 140 answerable, 20 conflict, 20 missing; 8 locales, layouts I3–I5)

| Stage | A | W | R | U | Accepted accuracy | Silent error |
|---|---:|---:|---:|---:|---|---|
| B0 | 145 | 29 | 24 | 11 | 80.0% (72.8–85.7) | 16.1% (11.5–22.2) |
| B1 | 153 | 19 | 7 | 20 | 87.6% (81.4–91.9) | 10.6% (6.9–15.9) |
| V1 | 150 | 17 | 10 | 20 | 88.7% (82.6–92.8) | 9.4% (6.0–14.6) |
| V2 | 112 | 1 | 48 | 20 | 99.1% (95.1–99.8) | 0.6% (0.1–3.1) |
| **V3** | **112** | **1** | **48** | **20** | **99.1% (95.1–99.8)** | **0.6% (0.1–3.1)** |

v3 code on the same reads: A 111, W 1, R 49, U 20. The summary read ran on 90 of these 180 pages and changed no decision.
The one wrong accept, `id39f9340d35`: a paid-in-full invoice (answer €0.00). The structured read returned rows that
add up to −€42,102.00 and v4 accepted it (`EXPLICIT_BALANCE`, `MATH_MATCH`, risk 0.25). Patram's direct answer text
was "0,00 €". Not fixed: a "never auto-accept a negative payable" rule is the next change and is not in any number
here. 25 answerable pages B0 got right were not accepted; 22 are audit-read disagreements (`AUDIT_CONFLICT`).

## Earlier frozen results (not rerun under v4)

The stress_test rerun under v4 was blocked by the launcher's spend guard; the intl_heldout and invoice_totals reruns
hit the per-page call cap. Their v3 (and v2) results stand as frozen.

| Version | Set | N | B0 A / W | V3 A | V3 W | V3 R | V3 U | Note |
|---|---|---:|---|---:|---:|---:|---:|---|
| v3 | intl_heldout | 180 | 130 / 24 | 107 | 1 | 55 | 18 | layouts new at the time; 1 conflict page accepted |
| v3 | stress_test | 300 | 282 / 30 | 254 | 2 | 26 | 20 | worse than v2 (looser pooled threshold); negative finding |
| v2 | stress_test | 300 | 282 / 30 | 252 | 1 | 28 | 20 | first held-out result; the error motivated v4 |
| v3 | invoice_extraction (invoice total) | 200 | 200 / 0 | 193 | 0 | 7 | 0 | 7 reviews are arithmetic false alarms |
| v2 | invoice_extraction | 200 | 200 / 0 | 193 | 0 | 7 | 0 | |
| v1 | invoice_totals | 100 | 91 / 0 | 15 | 0 | 56 | 29 | **pre-registered**: parser rejected several currencies |
| v2 | invoice_totals | 100 | 91 / 0 | 36 | 0 | 64 | 0 | post-hoc parser fixes |
| v3 | invoice_totals | 100 | 91 / 0 | 100 | 0 | 0 | 0 | **exploratory**, fixes informed by this set |

Both Hyperbots sets are clean synthetic pages on which plain Patram makes no wrong accepts, so they measure how many
correct answers Pramaan keeps, not its safety gain.

## Later tests on 22 December 2026

| Test | Pages | Plain Patram A / W | Pramaan A / W | Read this first |
|---|---:|---|---|---|
| [Planted notes that fit the sums](PLANTED_NOTES.md) | 24 | 18 / 10 | v4: 13 / 4 | v4 can be fooled; all four are one attack type |
| [Real receipts, CORD-v2](RECEIPTS.md) | 95 labelled of 100 | 92 / 4 | receipt rules: 69 / 0 | separate rules, a different field, p = 0.125 |

## Tests on 23 December 2026

### 20 GST fields

A second system beside v4. On 200 unseen synthetic invoices, scored once:

| System | Fields accepted | Wrong | Accuracy when accepted |
|---|---:|---:|---:|
| Plain Patram | 3,329 | 95 | 97.15% |
| Pramaan, 20 fields | 3,054 | 2 | 99.94% |

These numbers count fields, not pages. [Method, ablations and limits](FIELDS20.md).

### Real Indian invoice photos

209 test photos of grocery invoices and pharmacy bills, amount payable, scored once:

| System | A | W | R | U | Accepted accuracy |
|---|---:|---:|---:|---:|---|
| Plain Patram | 164 | 14 | 1 | 44 | 91.5% (86.2–94.8) |
| Pramaan v4 | 48 | 2 | 144 | 17 | 95.8% (86.0–98.8) |
| Pramaan, five readings | 162 | 1 | 28 | 19 | 99.4% (96.6–99.9) |

v4 made fewer mistakes mainly because it accepted far fewer pages: 23% against 78%. That is too few to be useful on real photos. We then chose a newer rule, which compares five readings, on 94 other photos and locked it. On this test it accepted almost as many photos as plain Patram, with 13 fewer wrong amounts (exact p = 0.0002).

[Method, labels and limits](INDIAN_INVOICES.md).

## Test on 25 December 2026: Patram's own confidence

Could a cut-off on Patram's token probabilities replace the checks? Not on these pages.

| Same number accepted | Patram's confidence, lowest token | Patram's confidence, average | **Pramaan** |
|---|---:|---:|---:|
| 348 amounts, from 480 pages | 28 wrong | 24 wrong | **1 wrong** |
| 3,054 GST fields, from 200 invoices | 29 wrong | 23 wrong | **2 wrong** |

[Plan, second comparison and limits](../../results/confidence/README.md).

## The v5 candidate

The v5 candidate is reported in [its own document](../v5/README.md). Its replay on the pages above is not an independent test.
See the [evaluation audit](../audits/EVALUATION_AUDIT.md) for an independent recount.

## Negative and null results

- Risk routing (V2 → V3) removes no significant number of wrong accepts on any set (paired p = 1.0). In v4 it changed no page. In v1 and v2 it cut correct accepts on invoice_totals from 40 to 15 and from 84 to 36.
- v3's pooled threshold made stress_test worse than v2 (2 wrong vs 1).
- Every safety gain cost automation: v4 −6.3 points on stress_fresh; international coverage stays near 62%.
- Repeated reads by one model on the same pixels are correlated: the v3 audit read confirmed photocopy misreads.
  v4 reduces this with a differently shaped read, not an independent model.

## Compute

Jobs, hours, cost and the history of each version: [compute record](COMPUTE.md).

| Item | Value |
|---|---|
| GPU | NVIDIA L4 via Modal, one container, no retries |
| Model | bharatgenai/Patram1.5-7B @ 02bef1fe7f87, bf16, greedy, max 768 new tokens |
| Peak GPU memory | 16.8 GB |
| Latency | median 3.7 s per call (calibration run) |
| Mean model time per page, plain Patram → v4 | Indian 3.3 → 25.0 s; international 2.0 → 12.8 s |
| Mean calls per page, v4 | Indian 3.59; international 3.27 |
