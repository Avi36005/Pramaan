# Pramaan · Three reads agreed. All three were wrong.

**Team Kryptonite · Track 3 · Zero silent errors**

### Short description

Pramaan checks one field on an invoice: the amount payable now, after advances, credits, payments and old balances. Patram 1.5 reads the page. Pramaan checks the printed arithmetic, then accepts the amount, sends it for review or abstains.

### Technical description

Patram reads pixels with a direct question and a structured summary prompt. Fixed rules compare the amounts in integer paise or cents. An uncertain answer gets a whole-page audit or a cropped reread. If the arithmetic is still unchecked, v4 asks for the complete summary and recomputes it. A conflict blocks acceptance.

On 480 synthetic pages from 160 source invoices, plain Patram accepted 424 amounts and 66 were wrong. Pramaan v4 accepted 348 and 1 was wrong. It sent 91 for review and abstained on 41, so coverage fell from 88.3% to 72.5%. The content was new, but the layout families had appeared in earlier tests.

- **Page mix.** 82 of the 480 pages are blank or contradictory on purpose and cause 52 of plain Patram’s 66 wrong accepts. On the other 398, wrong accepts fell from 14 to 1.
- **Planned new test.** The spending limit stopped it at 769 of 1,080 pages. Plain Patram accepted 101 wrong amounts, v4 accepted 1 and v5 accepted 2, so v4 stays the main system.
- **Known failure.** v4 accepted −€42,102 on a paid-in-full invoice whose answer is €0.
- **Planted notes.** On 40 simple ones, Pramaan accepted 35 correct amounts and no incorrect amounts. On 24 harder ones whose sums also agree, v4 accepted 4 wrong amounts. Plain Patram accepted 10.
- **Real receipts.** On 95 labelled Indonesian receipts, separate receipt rules accepted 69 with none wrong. Plain Patram accepted 92 with 4 wrong. The difference is not statistically significant (p = 0.125).

### Technology and evidence

BharatGen Patram1.5-7B, PyTorch, Transformers, Python, React, TypeScript, FastAPI and SQLite. Recorded inference ran on one NVIDIA L4 through Modal. No other model reads documents. Claude Code and Codex assisted development.

Run `python scripts/reproduce.py` after installing the CPU requirements; it needs no GPU or account. With a GPU and access to the weights, run `python scripts/run_on_folder.py path/to/pages --backend cuda` on your own files. That command was checked on an L4 on 22 December 2026 ([record](../results/gpu_folder_check/)). The full 480-page `evaluate.py` run has not been repeated on local CUDA.

### Links

- Repository · [Avi36005/Pramaan](https://github.com/Avi36005/Pramaan)
- Demo · [pramaan-track3-avi36005.web.app](https://pramaan-track3-avi36005.web.app), recorded results only. [Mirror](https://avi36005.github.io/Pramaan/).
- Report · [two-page PDF](WRITEUP.pdf).
- Video · coming. [Storyboard and narration](VIDEO_SCRIPT.md).
