# Pramaan
## What’s actually due?

An invoice total can be correct and still be the wrong amount to enter. An advance reduces what a buyer owes. A previous balance increases it. Pramaan checks one printed payable amount and decides whether it can be extracted automatically.

**On 300 synthetic Indian stress pages, v4 accepted 236 amounts with zero wrong accepts. On 180 international pages it accepted 112, including one wrong amount.** Both results use recorded Patram 1.5 inference.

### When three reads agree on the wrong number

On photocopy `3e940d4e338e`, Patram’s direct, structured and audit reads all reported ₹8,84,471.16. The earlier system accepted it. The printed rows tell a different story.

| Invoice total | Previous balance | Printed amount due |
|:---|:---|:---|
| ₹6,79,871.16 | + ₹4,600.00 | **₹6,84,471.16** |

A fourth prompt asked for the entire summary. It recovered the printed amount but classified the previous balance as an advance. Both the disagreement and the failed equation are reasons to withhold. The reviewer sees the candidates. Pramaan publishes no amount on this page.

### From pixels to one field

<!-- architecture -->

**1 · Render.** Single-page images or PDFs become pixels. Only official BharatGen Patram 1.5 reads them. The pipeline uses no external OCR, PDF text, labels or gold regions.

**2 · Read.** A direct question provides the B0 baseline. A structured prompt returns labelled rows. A strict parser rejects ambiguous numbers and converts supported two-decimal amounts to integers.

**3 · Check.** Reconcile subtotal, taxes, shipping and discounts against the total, then add previous balances and subtract advances, payments and credits. A mismatch can trigger a cropped reread. If a payable alone cannot be checked, the audit and v4 summary can confirm or block it.

**4 · Route.** Only eligible values reach the frozen 0.55 threshold, fitted on 400 calibration task rows. Accept publishes one field. Review withholds conflicting or risky results. Abstain reports no usable answer. No invoice is approved.

### Recorded experiment

BharatGen Patram1.5-7B at revision `02bef1fe7f87ee19288aacca852a7314567e3d96` ran with greedy decoding on an NVIDIA L4 through Modal. Claude Code and Codex supported development. The offline interface replays saved evidence. Local CUDA execution remains unverified.

<!-- break -->

# What changed on the same pages?

The headline sets contain 160 new base invoices with three variants each. Their layout families also appeared in previous tests. The v3 comparison reuses only reads its own policy requested. Wrong is a subset of accepted. Accuracy measures exact numeric matches among accepts.

| Pages | System | Accept | Wrong | Accuracy | Review | Abstain |
|:---|:---|---:|---:|---:|---:|---:|
| Indian · 300 | Direct B0 | 279 | 37 | 86.74% | 6 | 15 |
| | Structured B1 | 275 | 24 | 91.27% | 4 | 21 |
| | B1 + math | 268 | 19 | 92.91% | 11 | 21 |
| | v3 | 255 | 6 | 97.65% | 24 | 21 |
| | **v4** | **236** | **0** | **100%** | **43** | **21** |
| Global · 180 | Direct B0 | 145 | 29 | 80.00% | 24 | 11 |
| | Structured B1 | 153 | 19 | 87.58% | 7 | 20 |
| | B1 + math | 150 | 17 | 88.67% | 10 | 20 |
| | v3 | 111 | 1 | 99.10% | 49 | 20 |
| | **v4** | **112** | **1** | **99.11%** | **48** | **20** |

<!-- chart -->

### Fewer silent errors cost more review

On stress pages, v4 corrected three of B0’s 37 errors, reviewed 27 and abstained on seven. Versus v3, all six errors went to review along with 13 correct answers. Coverage fell from 85.0% to 78.7%. The final risk threshold changed neither headline result. Recorded v4 mean model time was 25.00 s per stress page and 12.82 s internationally, across 1,076 and 588 calls.

**Uncertainty.** Six distinct stress bases improved and none worsened (paired exact p = 0.03125, exploratory). The v4 share of bases with any error was 0/100 (Wilson 95% interval 0–3.70%) and 1/60 internationally (0.29–8.86%). Shared layouts further limit generalisation.

### The failure and next test

On a paid-in-full page, v4 accepted −€42,102.00 instead of €0.00. The misread rows added up. Six international accepts also lacked a currency. A future version should block negatives and evaluate independent fictional forms photographed after printing. Original scores remain frozen.

**Earlier public evidence.** On 100 Hyperbots payable pages, v1 accepted 15 with zero wrong, 56 reviews and 29 abstentions. On 200 Hyperbots invoice-total pages, v3 accepted 193 with zero wrong and seven reviews. Neither set supplied a completed v4 result.

**Reproduce** with `python scripts/reproduce.py`. All pages are synthetic. Earlier Hyperbots Inc. tests (CC BY 4.0) cover payable and invoice total separately. See docs/RESULTS.md for those historical results and docs/TRACK3.md for transitions.
