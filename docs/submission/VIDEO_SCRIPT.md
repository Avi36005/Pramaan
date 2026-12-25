# Pramaan by Team Kryptonite · demo video

Length: 2 minutes 19 seconds, 4K, 60 frames a second. The demo part shows the [live site](https://pramaan-track3-avi36005.web.app) recorded in a real Chrome window at normal speed. A script makes the clicks, and the pointer is drawn on the page. The site shows recorded Patram output, not a live model run. The narration is an AI voice (Kokoro). The script is by Team Kryptonite.

| Time | Picture | Narration |
|---|---|---|
| 0:00–0:11 | Illustrated clerk, then the unclear test invoice. The scan runs, the AI answers ₹8,84,471, the page zooms to ₹6,84,471. | It’s month end. One last invoice to pay. The photocopy is not clear. So she asks AI to read it. The answer looks perfect. But it is ₹2,00,000 too high. And nobody warns her. |
| 0:11–0:17 | Three amounts pass an “Accept” gate. The wrong one passes too. | That is a silent error. A wrong value that nobody notices. Track 3 asks us to stop it. |
| 0:17–0:23 | Team card: team name, then names and college. | We are Team Kryptonite. Avinash Gehi and Hardik Hinduja, from VESIT Mumbai. |
| 0:23–0:36 | Page, Patram 1.5, our checks, three outcomes, and four guardrails: a person checks conflicts, no guessing, orders on the page are to be ignored, and no payments or approvals. | Meet Pramaan. Don’t trust the amount. Make the invoice prove it. Patram 1.5 reads the page. Our rules check the sums, tax numbers and words. Then Pramaan accepts it, asks a person, or gives no answer. |
| 0:36–0:50 | Synthetic invoices, receipts, five blurred real photos, the model and the GPUs. | We used invoices we made, real receipts, and real Indian invoice photos. On Modal and Google Colab, we used an NVIDIA L4 GPU with 24 GB. The rules were locked before we scored. |
| 0:50–1:21 | Labelled bars for four tests, then a table of all eight, then Patram’s own confidence as the only check, then the cost in pages and time. | On 480 pages, Patram alone accepted 66 wrong amounts. Pramaan accepted one. On 769 new pages, 101 wrong amounts became one. Across 20 GST fields, 95 wrong values became two. On 209 real Indian photos, 14 wrong amounts became one. Trusting Patram’s own confidence instead? At least 24 wrong. The cost? More pages go to a person, and checks take longer. |
| 1:21–2:03 | The live site in a real Chrome window: page load, home page, photocopy slider, then every dashboard page. | Now, the live app. Open the link, and meet Pramaan. Drag across, and watch the six turn into an eight. Inside, you can play against the AI. Evaluation compares every step, on the same pages. In 20 GST fields, a hidden note asks for ₹3,683. Patram follows it. Pramaan stops it. Open any invoice, and see the reasons behind the decision. Pages we are not sure about wait in the review queue. Failure analysis shows what went wrong, and why. Impact gives a rough idea of your team’s work. And one command checks our scores, with no GPU. |
| 2:03–2:15 | Four cards with known failures and limits. | We show our failures too. Pramaan once accepted minus €42,102 on a paid invoice. Four hidden notes tricked it. And our real photos cover only two kinds of bills. |
| 2:15–2:19 | Logo, tagline and links. | Don’t trust the amount. Make the invoice prove it. |

“Became one” counts wrong values that were accepted with no warning. The opening person is an illustration. The invoice and its misreading come from our synthetic test. The four result cards use different tests, so compare the two systems inside a card, not one card with another. Every number is in the [results](../results/RESULTS.md).

Photo credits: Surajit Sadhukhan, [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset), CC BY 4.0, shown blurred.
