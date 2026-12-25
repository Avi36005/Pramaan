# Colab notebook check

On 23 December 2026 we ran [`try_your_invoice.ipynb`](../../notebooks/try_your_invoice.ipynb) on Google Colab with one NVIDIA L4. All pages were made up.

| Run | Input | Result |
|---|---|---|
| Full notebook | Three sample pages | All five steps finished in 5 min 29 s, including the model download |
| Upload | A two-page PDF, a sideways JPEG and a Word file | 3 pages read, Word file skipped |
| Full notebook again, from a fresh GitHub copy (`ab1c839`) | Three sample pages | Same Patram text and same decisions as the first run |

**Uploaded pages against their answer key**

| Page | Amount payable | Decision | 20 fields accepted | Wrong |
|---|---:|---|---:|---:|
| `sideways-photo.jpg` | ₹8,77,271.00 | Accepted, correct | 14 | 0 |
| `two-page.pdf`, page 1 | ₹9,93,377.00 | Sent for review | 13 | 0 |
| `two-page.pdf`, page 2 | ₹5,37,176.00 | Accepted, correct | 18 | 0 |

**A planted mistake.** On `2-wrong-total.png` the taxes do not add up to the printed total. The amount payable check accepts ₹14,17,270.00, which is the amount printed. The 20-field check sends five values for review, and the report says so in a note.

## Limits

- We ran it through the Colab command line. A script stood in for two windows a person normally uses: Colab Secrets and the file upload. We have not clicked those by hand.
- This shows that the notebook works. Six pages are too few to measure accuracy. The three uploaded pages come from our [200-page synthetic test](../fields20/), so they are not new evidence. For accuracy see [the results](../../docs/results/RESULTS.md).
- The report layout changed on 25 December: it now opens with one verdict for the amount. We replayed these recorded answers through the new version without a GPU. It accepts all six amounts, and all six are right. The upload run itself used `01131ea`.

[`samples/`](samples/) holds the last run and [`uploads/`](uploads/) the upload run: console text, raw Patram output, decisions and the report. [`pip-freeze.txt`](pip-freeze.txt) lists the package versions.
