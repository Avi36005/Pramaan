# Pramaan · What’s actually due?

**Team Kryptonite · Track 3 · Zero silent errors**

### Short description

Pramaan checks the amount payable on a single invoice after advances, credits, payments and previous balances. It shows exactly when a recorded Patram 1.5 answer was accepted, withheld for human review or left unanswered.

### Technical description

Patram reads pixels using a direct question and a structured summary prompt. Deterministic checks compare amounts in integer minor units. A targeted reread or a whole-page audit can resolve uncertainty. When the arithmetic is still unchecked after the audit, v4 asks for the complete summary and recomputes it. A conflict blocks acceptance. Only eligible answers reach the threshold selected on separate calibration data.

On 300 synthetic Indian stress pages, direct Patram made 37 wrong accepts. Pramaan v4 accepted 236 with zero wrong, sent 43 for review and abstained on 21. All six errors from the previous version went to review, together with 13 correct answers. On 180 international pages, v4 accepted 112 with one wrong, reviewed 48 and abstained on 20. The remaining failure was a negative payable on a paid-in-full invoice. The 480 pages represent 160 source invoices and reuse earlier test layout families. We report exact numeric accuracy separately from currency fidelity.

### Technology and evidence

BharatGen Patram1.5-7B, PyTorch, Transformers, Python, React, TypeScript, FastAPI and SQLite. Recorded inference ran on a single NVIDIA L4 via Modal. Claude Code and Codex assisted development. No other model reads documents during inference. No deployment is required for replay.

Run `python scripts/reproduce.py` after installing the CPU requirements. For a separate local GPU run use `python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh` with authorised weights. Local GPU execution remains unverified. Earlier Hyperbots Inc. synthetic benchmarks are reported separately by task and version.

### Review links for the owner

- Repository destination · [Avi36005/Patram-Innovision](https://github.com/Avi36005/Patram-Innovision), private per owner. No push or anonymous access check.
- Demo · local standalone Pramaan.html, no hosted URL.
- Video · [storyboard and narration](VIDEO_SCRIPT.md), recording pending.
- Technical note · [two-page PDF](WRITEUP.pdf).

Keep private and local references out of the final submission form until the owner supplies public destinations.
