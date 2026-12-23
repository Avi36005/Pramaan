# Run Pramaan for free on Kaggle

Kaggle's free **GPU T4 x2** machine can hold Patram 1.5 when the model is split over its two GPUs.

1. Open [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B), accept its terms and create a **read** token.
2. On Kaggle, choose **Create > New Notebook > File > Import Notebook** and give it [`notebooks/kaggle_free_gpu.ipynb`](../../notebooks/kaggle_free_gpu.ipynb).
3. In settings choose **GPU T4 x2** and **Internet: On**. Kaggle asks for a verified phone number.
4. In **Add-ons > Secrets**, save the token as `HF_TOKEN`.
5. Optional: add your own invoices with **Add Input > Upload**. Otherwise three sample pages are read.
6. Choose **Run All**.

You get the amount payable, 20 more fields and a report showing the page beside each decision. Use invented or public documents only.

**What differs from the published results.** They used one NVIDIA L4 in bfloat16. T4 cards have no native bfloat16, so this route uses float16 on two cards. The weights, prompts and rules are the same, but an answer can occasionally differ.

**Status.** Not yet run on Kaggle itself.

On your own machine, one command does the same: `python scripts/try_it.py path/to/invoices`. It uses one 24 GB GPU, or two 16 GB GPUs.
