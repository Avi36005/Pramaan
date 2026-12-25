# Pramaan by Team Kryptonite · Don’t trust the amount. Make the invoice prove it.

**Track 3 · Zero silent errors**

### Short description

Pramaan stops wrong invoice values from passing silently. Patram 1.5 reads the page. Pramaan checks what the invoice itself can prove, then accepts each value, sends it to a person or gives no answer. The main system checks the amount payable now, after advances, credits and old balances. A second system checks 20 GST fields.

### Technical description

Patram reads pixels with a direct question and a structured summary prompt. Fixed rules compare the amounts in integer paise or cents. An uncertain answer gets a whole-page audit or a cropped reread. If the arithmetic is still unchecked, v4 asks for the complete summary and recomputes it. A conflict blocks acceptance.

On 480 synthetic pages from 160 source invoices, plain Patram accepted 424 amounts and 66 were wrong. Pramaan v4 accepted 348 and 1 was wrong. It sent 91 for review and abstained on 41, so coverage fell from 88.3% to 72.5%. The content was new, but the layout families had appeared in earlier tests.

- **Page mix.** 82 of the 480 pages are blank or contradictory on purpose and cause 52 of plain Patram’s 66 wrong accepts. On the other 398, wrong accepts fell from 14 to 1.
- **Planned new test.** The spending limit stopped it at 769 of 1,080 pages. Plain Patram accepted 101 wrong amounts, v4 accepted 1 and v5 accepted 2, so v4 stays the main system.
- **Known failure.** v4 accepted −€42,102 on a paid-in-full invoice whose answer is €0.
- **Planted notes.** On 40 simple ones, Pramaan accepted 35 correct amounts and no incorrect amounts. On 24 harder ones whose sums also agree, v4 accepted 4 wrong amounts. Plain Patram accepted 10.
- **Real receipts.** On 95 labelled Indonesian receipts, separate receipt rules accepted 69 with none wrong. Plain Patram accepted 92 with 4 wrong. The difference is not statistically significant (p = 0.125).
- **Twenty fields.** A second system checks 20 GST invoice fields. On 200 unseen synthetic invoices, plain Patram accepted 95 wrong values of 3,329. Pramaan accepted 2 of 3,054.
- **Real Indian photos.** On 209 photographed invoices, plain Patram accepted 164 amounts and 14 were wrong. Our five-reading rule, locked before scoring, accepted 162 and 1 was wrong. The older v4 accepted only 48, with 2 wrong.

### Technology and evidence

BharatGen Patram1.5-7B, PyTorch, Transformers, Python, React, TypeScript, FastAPI and SQLite. Recorded inference ran on NVIDIA L4 GPUs, through Modal and Colab. No other model reads documents. Claude Code and Codex assisted development.

Run `python scripts/reproduce.py` after installing the CPU requirements; it needs no GPU or account. With a GPU and access to the weights, run `python scripts/run_on_folder.py path/to/pages --backend cuda` on your own files. That command was checked on an L4 on 22 December 2026 ([record](../../results/gpu_folder_check/)). The Colab notebook ran from start to finish on a Colab L4 on 23 December, with made-up invoices ([record](../../results/colab_notebook_check/README.md)). The full 480-page `evaluate.py` run has not been repeated on local CUDA.

### Links

- Repository · [Avi36005/Pramaan](https://github.com/Avi36005/Pramaan)
- Demo · [pramaan-track3-avi36005.web.app](https://pramaan-track3-avi36005.web.app), recorded results only.
- For judges · [two-minute guide](../guides/JUDGES.md).
- Report · [two-page PDF](../WRITEUP.pdf).
- Video · <https://youtu.be/Sf0nhsYxiW8>. [Script and narration](VIDEO_SCRIPT.md).
