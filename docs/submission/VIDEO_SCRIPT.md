# Pramaan · demo video

Length: 2 minutes 19 seconds, 4K, 60 frames a second. The demo part shows the [live site](https://pramaan-track3-avi36005.web.app) driven by a script in a real browser. The site shows recorded Patram output, not a live model run. The narration is an AI voice (Kokoro). The script is by Team Kryptonite.

| Time | Picture | Narration |
|---|---|---|
| 0:00–0:12 | Illustrated clerk, then the smudged test invoice. The scan runs, the AI answers ₹8,84,471, the page zooms to ₹6,84,471. | It’s month end. One last invoice to pay. It’s a smudged photocopy. So she asks AI to read it. The answer looks perfect. But it is ₹2,00,000 too high. And nobody warns her. |
| 0:12–0:17 | Three amounts pass an “Accept” gate. The wrong one passes too. | That is a silent error. A wrong value that slips through. Track 3 asks us to stop it. |
| 0:17–0:23 | Team card: names and college. | We are Avinash Gehi and Hardik Hinduja. Team Kryptonite, from VESIT Mumbai. |
| 0:23–0:37 | Page, Patram 1.5, our checks, three outcomes. | Meet Pramaan. Don’t trust the amount. Make the invoice prove it. Patram 1.5 reads the page. Our rules check the sums, tax numbers and words. Then Pramaan accepts it, asks a person, or gives no answer. |
| 0:37–0:49 | Synthetic invoices, receipts, five blurred real photos, the model and the GPUs. Kaggle is marked “built, not run yet”. | We used invoices we made, real receipts, and real Indian invoice photos. Patram ran on NVIDIA L4 GPUs, on Modal and Google Colab. The rules were locked before we scored. |
| 0:49–1:18 | Bars for four tests, then a table of all eight rows, then the coverage cost. | On 480 pages, Patram alone accepted 66 wrong amounts. Pramaan accepted one. On 769 new pages, 101 became one. Across 20 GST fields, 95 wrong values became two. On 209 real Indian photos, 14 became one. Here is every test, side by side. The cost? More pages go to a person. |
| 1:18–2:02 | The live site in a browser window: address typed, home page, photocopy slider, then every dashboard page. | Now, the live app. Open the link, and meet Pramaan. Drag across, and watch the six turn into an eight. Inside, you can play against the AI. Evaluation compares every stage, on the same pages. In 20 GST fields, a hidden note asks for ₹3,683. Patram obeys. Pramaan stops it. Open any invoice, and see the reasons behind the decision. Doubtful pages wait in the review queue, with reasons. Failure analysis shows what went wrong, and why. Impact estimates the workload for your team. And one command checks our scores, with no GPU. |
| 2:02–2:13 | Four cards with known failures and limits. | We show our failures too. Pramaan once accepted minus €42,102 on a paid invoice. Four clever notes fooled it. And it is slower than Patram alone. |
| 2:13–2:18 | Logo, tagline, links, AI voice credit. | Don’t trust the amount. Make the invoice prove it. |

“Became one” counts wrong values that were accepted with no warning. The opening person is an illustration. The invoice and its misreading come from our synthetic test. The four result cards use different tests, so compare the two systems inside a card, not one card with another. Every number is in the [results](../results/RESULTS.md).

Photo credits: Surajit Sadhukhan, [Indian Grocery Tax Invoice Image Dataset](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset), CC BY 4.0, shown blurred.
