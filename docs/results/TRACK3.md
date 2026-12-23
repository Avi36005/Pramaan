# What changed on the same pages?

Both comparisons use actual frozen decisions at their natural operating points. V1 adds arithmetic to B1. The v3 rows use v3 code and policy on shared reads. Each V3 decision file is the final stage of its own version. [Download the stress chart](../track3/stress_fresh/tradeoff.svg) or [the international chart](../track3/intl_fresh/tradeoff.svg). Each dot shows accepted accuracy versus human review. There is no fit, interpolation or test-set policy selection.

| Set | Method | Accept | Wrong | Accuracy | Review | Abstain | Calls | Mean s/page | Median s/page |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stress · 300 | B0 | 279 | 37 | 86.74% | 6 | 15 | 300 | 3.32 | 2.63 |
| | B1 | 275 | 24 | 91.27% | 4 | 21 | 300 | 6.21 | 5.09 |
| | V1 | 268 | 19 | 92.91% | 11 | 21 | 300 | 6.21 | 5.09 |
| | v3 | 255 | 6 | 97.65% | 24 | 21 | 850 | 12.90 | 11.66 |
| | v4 | 236 | 0 | 100% | 43 | 21 | 1,076 | 25.00 | 26.79 |
| International · 180 | B0 | 145 | 29 | 80.00% | 24 | 11 | 180 | 1.96 | 0.99 |
| | B1 | 153 | 19 | 87.58% | 7 | 20 | 180 | 4.21 | 2.96 |
| | V1 | 150 | 17 | 88.67% | 10 | 20 | 180 | 4.21 | 2.96 |
| | v3 | 111 | 1 | 99.10% | 49 | 20 | 498 | 8.24 | 6.55 |
| | v4 | 112 | 1 | 99.11% | 48 | 20 | 588 | 12.82 | 12.94 |

**Withholding explains the v3-to-v4 stress improvement.** All six errors moved to review along with 13 correct answers. Coverage fell from 85.0% to 78.7%. No v3 error was automatically corrected. Against B0, v4 corrected three errors, reviewed 27 and abstained on seven. It lost 15 correct accepts and gained nine (three corrections plus six previous reviews). Internationally v4 gained one correct accept over v3, keeping the same wrong one. Compared with B0 there, v4 gained 20 correct accepts and lost 25. It corrected one B0 error, withheld 28 others and introduced a new wrong accept from a B0 review. That is the paid-in-full case. These comparisons do not establish an advantage at equal review load or equal compute.

## Paired matrices

Read each row as the old state and the four cells as v4 outcomes. Counts use identical IDs. More detail is available by [stress page](../track3/stress_fresh/transitions.jsonl) and [international page](../track3/intl_fresh/transitions.jsonl), plus complete B1 and V1 matrices in the [stress](../track3/stress_fresh/report.json) and [international](../track3/intl_fresh/report.json) reports. Their optional uniform subsampling field is a mathematical expectation only. No random system was run.

| Set | From | Old state | Correct | Wrong | Review | Abstain |
|---|---|---|---:|---:|---:|---:|
| Stress | B0 | Correct | 227 | 0 | 15 | 0 |
| | B0 | Wrong | 3 | 0 | 27 | 7 |
| | B0 | Review | 6 | 0 | 0 | 0 |
| | B0 | Abstain | 0 | 0 | 1 | 14 |
| | v3 | Correct | 236 | 0 | 13 | 0 |
| | v3 | Wrong | 0 | 0 | 6 | 0 |
| | v3 | Review | 0 | 0 | 24 | 0 |
| | v3 | Abstain | 0 | 0 | 0 | 21 |
| International | B0 | Correct | 91 | 0 | 24 | 1 |
| | B0 | Wrong | 1 | 0 | 22 | 6 |
| | B0 | Review | 19 | 1 | 2 | 2 |
| | B0 | Abstain | 0 | 0 | 0 | 11 |
| | v3 | Correct | 110 | 0 | 0 | 0 |
| | v3 | Wrong | 0 | 1 | 0 | 0 |
| | v3 | Review | 1 | 0 | 48 | 0 |
| | v3 | Abstain | 0 | 0 | 0 | 20 |

## Provenance and measurement

The local release audit compared all reads in four passes per set against the final raw files as multisets. Stress passes completed 252, 38, 8 and 2 pages with 899, 143, 28 and 6 calls. International passes completed 164, 14, 1 and 1 pages with 537, 45, 4 and 2 calls. Skipped pages had no reads on the skipped pass. Every recorded call appears once in v4. There were no repeated page/prompt keys or recorded technical-error reviews. Infrastructure time outside the logged calls is unknown.

Call times sum stored elapsed seconds per page, including slow initial calls. B0 uses direct reads, B1 and V1 share the structured read, v3 and v4 include all calls used by their policies. The rows overlap and must never be summed as separate spend. The historical calibration latency is a different measurement. The [stress](../track3/stress_fresh/calls.json) and [international](../track3/intl_fresh/calls.json) summaries also audit currency. Numeric scoring accepts an exact integer amount only on answerable pages. Six international v4 accepts lacked currency, and no explicit v4 unit differed from the key. Currency fidelity is a separate limitation.

The frozen config's prompt registry omits A2. Each of the 316 A2 reads retains its hash and all match the versioned prompt. The exporter checks these directly and requires v3's complete raw sequence to equal v4's after removing A2. Neither the omission nor its independent verification changes the archive. See [grouped uncertainty](../audits/RESEARCH.md) and [public tests by task](RESULTS.md).

## Recreate

From the repository root, choose an unused output directory.

```sh
python scripts/reproduce.py
(cd scripts/track3 && python -B -m unittest -v)
python -B scripts/track3/export.py runs/track3
```

The exporter checks manifest and policy hashes, page digests, IDs, tasks, prompt hashes, versions and status contracts. It invokes the supplied comparison CLI separately for each set, then checks the matrices and scores against the Python scorer. Exports are in `runs/track3/export` and reports in `runs/track3/reports`. A second invocation needs a new destination.
