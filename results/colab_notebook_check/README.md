# Colab notebook check

On 23 and 25 December 2026 we ran [`try_your_invoice.ipynb`](../../notebooks/try_your_invoice.ipynb) on Google Colab with one NVIDIA L4. All pages were made up.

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

## 25 December, with the new report

The current notebook (`fb352c9`) ran from start to finish on a Colab L4. All three sample amounts were accepted and correct. Then we gave the same reading step five difficult files, all made up:

| File | Result |
|---|---|
| See-through PNG and 16-bit scan of one invoice | Joined as one page. ₹2,73,408.00 accepted, correct |
| Phone-style photo | ₹5,13,350.00 accepted, correct |
| One-pixel image | Sent to a person |
| Damaged PDF | Sent to a person |

Earlier, a one-pixel image stopped the whole batch, a see-through page turned black, and a 16-bit scan lost its light greys. We fixed all three before this run.

## Limits


- We ran it through the Colab command line. A script stood in for two windows a person normally uses: Colab Secrets and the file upload. We have not clicked those by hand.
- This shows that the notebook works. These few pages are too few to measure accuracy. The three uploaded pages come from our [200-page synthetic test](../fields20/), so they are not new evidence. For accuracy see [the results](../../docs/results/RESULTS.md).
- The report layout changed on 25 December: it now opens with one verdict for the amount. We replayed these recorded answers through the new version without a GPU. It accepts all six amounts, and all six are right. The 23 December upload run itself used `01131ea`.

[`samples/`](samples/) holds the last run of 23 December, [`uploads/`](uploads/) the upload run and [`awkward/`](awkward/) the difficult files of 25 December: console text, raw Patram output, decisions and the report. [`pip-freeze.txt`](pip-freeze.txt) lists the package versions.
