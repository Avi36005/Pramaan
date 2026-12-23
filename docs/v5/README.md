# Pramaan v5 candidate · 21 December 2026

This is exploratory reuse of the archived Patram 1.5 reads. Both evaluation populations had already been inspected. The paid-in-full failure was known. The workspace, original results and production policy still use v4. V5 is a separate evaluation command and landing-page comparison.

| Population | Pages | Accept v4 → v5 | Wrong amounts | Review | Abstain | Coverage v5 | Correct / answerable |
|---|---:|---:|---:|---:|---:|---:|---:|
| Indian calibration |180|139 → 149|1 → 0|30 → 20|11|82.78%|149/156|
| International calibration |120|82 → 89|1 → 0|30 → 23|8|74.17%|89/100|
| Indian replay |300|236 → 244|0 → 0|43 → 35|21|81.33%|244/258|
| International replay |180|112 → 131|1 → 0|48 → 29|20|72.78%|131/140|

All 28 newly accepted amounts were correct on replay. Eight pages from four Indian invoices passed exact arithmetic. Twenty pages from ten international invoices had agreement between direct and structured reads and a unique audit target beside a prior balance. The latter relies on correlated readings from the same model, without independent arithmetic confirmation. Negative balances are held for review, including legitimate credits. An explicitly blank payable blocks acceptance even if a total is present. The known paid-in-full mistake went to review. No replacement zero was inferred.

The scorer compares integer minor amounts and tracks currency separately. Six international accepts lacked an SGD code, leaving 125/131 with matching currency. All 244 Indian accepts matched currency. No payment action is supported. Do not treat zero observed amount errors as a guarantee.

The all-page coverage ceilings at zero wrong accepts are 258/300 and 140/180. Conflict pages alone require 20 reviews in each set under the expected routing. Review rates actually observed were 11.67% and 16.11%. The point estimates describe those sets only. Variants of the same invoice are dependent.

## Reproduce

Use the [CPU setup](../guides/INSTALL.md) and a new destination for each run. From the repository root run

```sh
python scripts/v5/evaluate_candidate.py calibration runs/v5-cal
python scripts/v5/evaluate_candidate.py replay runs/v5-replay
python scripts/v5/export_preview.py runs/v5-replay
python -m pytest -q tests scripts/track3
```

The runner reconstructs v4 from recorded reads, checks historical evaluation decisions for equality, writes v5 decisions, then scores. Across 780 pages the two runs used 2,657 stored calls. Both were repeated with a gold-file access guard during prediction and comparison of all four candidate decision files. The first replay used initial.sha256. The release copy uses locked.sha256 after style cleanup and adding a preflight to the CUDA path. All four decision files remained byte-identical.

## Prospective result

**Partial: 769 of 1,080 pages.** Only the spending limit stopped the run. Pages were read in the published order with no gaps and no processing failures. The answer keys stayed closed until reading ended. 311 pages remain unread.

| Pages read | System | Accept | Wrong | Review | Abstain | Coverage | Silent error (95%) | Invoices with a wrong accept |
|---|---|---:|---:|---:|---:|---:|---|---|
| Indian · 385 of 540 | Plain Patram | 358 | 47 | 14 | 13 | 93.0% | 12.2% (9.3%–15.9%) | 45 of 177 |
| | v4 | 303 | 0 | 61 | 21 | 78.7% | 0.0% (0.0%–1.0%) | 0 of 177 (up to 2.1%) |
| | v5 | 315 | 1 | 49 | 21 | 81.8% | 0.3% (0.0%–1.5%) | 1 of 177 (up to 3.1%) |
| International · 384 of 540 | Plain Patram | 298 | 54 | 78 | 8 | 77.6% | 14.1% (10.9%–17.9%) | 52 of 174 |
| | v4 | 250 | 1 | 111 | 23 | 65.1% | 0.3% (0.0%–1.5%) | 1 of 174 (up to 3.2%) |
| | v5 | 288 | 1 | 73 | 23 | 75.0% | 0.3% (0.0%–1.5%) | 1 of 174 (up to 3.2%) |

**Primary question: does v5 raise coverage over v4 without adding wrong accepts? No.** It released 49 more correct answers and added one wrong one.

- **v5’s new error**, `a595d06bdf64`, is a photocopy. The amount due is ₹14,16,910.04. Patram read ₹14,18,910.04 in all four reads and made the same 6-to-8 mistake in the invoice total. The total plus the old balance therefore matched. The tax sum did not, so v4 withheld the page. v5’s prior-balance rule overrode that warning.
- **The error v4 and v5 share**, `i151cc30dad6`, prints two different amounts due. Patram listed both but labelled one as a subtotal. The rest added up, so both versions accepted it instead of asking for review.

The rules were not changed after this result. The content is new, but the layout families were used before, and three pages of one invoice are related. As in the main test, our parser holds back some French-format answers from plain Patram. `python scripts/v5/check_prospective.py` recounts the table from [saved reads, decisions and keys](../../results/v5_prospective/).

## Separate prospective study

A new cohort contains 540 Indian and 540 international synthetic pages, three related pages per invoice. The generators and layout families have been used before. Patram read 769 of the 1,080 pages on 22 December 2026 under a [plan published first](PROSPECTIVE.md), and the [result](#prospective-result) is below. Independent physical capture is pending. Score each population separately using all pages, with wrong accepts, review and abstention as separate counts. Report currency, paired changes and source-level uncertainty. Do not tune the policy on this cohort.

The blind-pages.zip and scoring-only.zip archives extract into var/v5-cohort from the project root. Keep the key local and separate from uploaded model inputs. Alternatively, scripts/v5/prepare.py generates both on a machine with Playwright and Chromium. Fonts and renderer versions can change pixel hashes. Use the original archives for the locked run. The local evaluation runner expects both archives extracted for integrity checks and scoring. Only the image inputs and prompts reach the model.

```sh
python scripts/v5/preflight.py
python scripts/v5/evaluate_candidate.py cuda runs/v5-prospective
```

Use the separate [GPU setup](../guides/INSTALL.md#fresh-inference) for the second command. The command has no hosted backend or live fallback, and it needs a complete run. The completed run read its pages through Modal instead. A local attempt returned exit 3 before inference because PyTorch was unavailable.

The blank [physical capture register](captures.csv) expands the [field protocol](../guides/FIELD_TEST.md) to 54 independently authored fictional invoices, each with a digital original and a phone photo. No captures have been collected. Synthetic corruption does not count as physical capture.

## Quick check for reviewers

After the CPU installation, run `python scripts/v5/check_snapshot.py` from the repository root. It applies the dashboard's changed pages to the recorded v4 rows and scores both sets against the answer keys. Expect eight changes on Indian stress and 21 on international. One of the international changes sends a wrong amount to review. This checks the displayed metrics. Use the full replay above to verify how the policy produced the changes.
