# Pramaan in two minutes

A page for judges, from Team Kryptonite. No GPU or account is needed for the first three steps. Prefer to watch? [The video](https://youtu.be/Sf0nhsYxiW8) takes 2 minutes 20 seconds.

## 1. See the problem (30 seconds)

Open the [live site](https://pramaan-track3-avi36005.web.app) and read the first screen. Patram 1.5 read ₹6,84,471 as ₹8,84,471 three times on one photocopied test invoice. Pramaan ran one more check, found the conflict and sent the page to a person.

## 2. Try to beat it (1 minute)

Choose **Can you beat the AI?** You see the invoice, give your own answer, then compare it with Patram alone and with Pramaan.

| Open | What to look for |
|---|---|
| Case 3 | The photocopy error above |
| Case 1 | A note planted on the invoice to mislead the AI |
| **Case 6** | **Our worst mistake.** The invoice is fully paid, so the answer is €0. Pramaan accepted −€42,102 |

The site replays recorded Patram answers. It does not run the model live.

## 3. Check the numbers (30 seconds)

| Test | Patram alone, wrong of accepted | Pramaan, wrong of accepted |
|---|---:|---:|
| 480 synthetic pages | 66 of 424 | **1 of 348** |
| 209 real Indian invoice photos, five-reading rule | 14 of 164 | **1 of 162** |
| 20 GST fields, 200 synthetic invoices | 95 of 3,329 | **2 of 3,054** |

**Is Patram's own confidence enough?** Not here. Keep its 348 most confident amounts and 24 to 28 are wrong. Pramaan's 348 have 1 wrong. [Details](../../results/confidence/README.md).

**The cost:** on the 480 pages, Pramaan accepted 72.5% without a person. Patram alone accepted 88.3%. Indian pages need more time, from 3.3 to 25 seconds on an L4 GPU. This may differ on larger GPUs.

Every other test, including the ones that went badly, is in [all results](../results/RESULTS.md). To score the recorded answers again without a GPU, [install the CPU packages](INSTALL.md) and run `python scripts/reproduce.py`.

## 4. Try your own invoice (about 6 minutes, needs a GPU)

Open the [Colab notebook](https://colab.research.google.com/github/Avi36005/Pramaan/blob/main/notebooks/try_your_invoice.ipynb), choose an L4 or A100, and choose **Run all**. You need a Hugging Face token with access to Patram 1.5. Please use an invented or public invoice. The report opens with one verdict:

- **Accepted:** the readings agree on the amount.
- **Send to a person:** the readings disagree, or the amount is zero or negative.
- **No answer:** no amount was found.

## Where it still fails

- Four misleading notes that matched the sums got through, out of 24 made to be hard.
- On real photos the main system, v4, accepted only 48 of 209 and 2 were wrong. The five-reading rule was made after we knew that total.
- The real photos are grocery and pharmacy bills only. Claude wrote the answers, and [we checked 78 of 303](../results/INDIAN_INVOICES.md#a-persons-check-of-the-answers).
