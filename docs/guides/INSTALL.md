# Local installation

Use Python 3.12. Start at the repository root. Installation needs the pinned distributions from a package index or a local wheelhouse. Replay runs offline once installed.

## CPU reproduction

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-cpu.lock -e .
python -m pip check
python scripts/reproduce.py
```

The report lives under `runs/reproduce-*/`. The command checks the frozen manifest, archived results and input files, re-fits the threshold, regenerates decisions using the saved reads and scores all 12 comparisons. It never loads weights. Only the two optional Hyperbots benchmark image sets can be absent. To audit grouped statistics run `python scripts/research_audit.py` and compare its JSON with [the saved results](../audits/research-audit.json). Run `python -m pytest -q` for the suite. Tests that need the private project kit, a built dashboard or a machine without PyTorch skip when that is missing.

## Fresh inference

Use a separate Python environment on Linux with a compatible NVIDIA driver, one 24 GB CUDA GPU and space for model weights. The CPU lock pins Hub 2.8.0. [Transformers 4.57.6](https://github.com/huggingface/transformers/blob/v4.57.6/setup.py#L106) requires Hub below 1.0. The GPU requirements therefore stand alone. The exact package versions from the checked run are in [pip-freeze.txt](../../results/gpu_folder_check/pip-freeze.txt). The folder command was checked on 22 December 2026 in a clean Linux container with an L4 ([record](../../results/gpu_folder_check/)). The upload server answered one page correctly in a second L4 check from a fresh clone ([console output](../../results/gpu_folder_check/clean_clone/console.txt)). Other GPUs are unverified, and the full 480-page run has not been repeated this way.

```sh
python3.12 -m venv .venv-gpu
. .venv-gpu/bin/activate
python -m pip install -r requirements-gpu.txt -e .
python -m pip check
python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh
```

### Access to Patram 1.5

1. Sign in to Hugging Face, open [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and accept its terms once.
2. Create a token that can read gated models you have access to.
3. On your own machine run `hf auth login`, or set `HF_TOKEN`. In Colab, save it as the secret `HF_TOKEN`. Never paste it into a file or notebook cell.
4. Allow about 16 GB for the weights on the first run.

The reader executes custom model code. Review revision `02bef1fe7f87ee19288aacca852a7314567e3d96` and use a local snapshot of that revision via `PRAMAAN_PATRAM_PATH` or authenticate to the Hub yourself. For offline GPU use, set that path and `HF_HUB_OFFLINE=1`. Fresh work uses local CUDA and writes separate, timestamped runs. It requires no Modal credentials. Exit code 3 means no CUDA reader is available and nothing was read.

### Your own files

```sh
python scripts/run_on_folder.py path/to/pages --backend cuda
```

The path can be a folder or one file. Add `--model-path DIR` for a local snapshot, `--task invoice_total` to read the invoice total instead of the amount due, or `--out DIR` to choose where results go. Use invented or public documents, never a private financial one.

| File | What happens |
|---|---|
| PDF, one page | Rendered to pixels at 150 dpi; embedded text is ignored |
| PDF or TIFF, 2 to 20 pages | Each page is read and decided separately |
| PDF or TIFF over 20 pages | Skipped: “21 pages; the limit is 20” |
| JPEG, PNG, WebP | Read as is; photos with a rotation tag are turned upright |
| HEIC or HEIF | Converted. If `pillow-heif` is missing, the file is skipped with an install hint |
| Over 25 MB | Skipped with the reason |
| Damaged or password-protected | Kept, recorded as an error and sent for review |
| Word, text or anything else | Skipped: “not a supported file type” |

## Interface

Install Node.js 20 or 22 and npm. Build from the repository root in the CPU environment.

```sh
python scripts/build_dashboard_data.py
npm --prefix dashboard ci
npm --prefix dashboard run build
npm --prefix dashboard run preview
```

Open http://127.0.0.1:4173. For local uploads start `python scripts/serve_dashboard.py` in the configured GPU environment after building, then open http://127.0.0.1:8765. The server stores page pixels and decisions locally in `var/dashboard-v4.sqlite`. The original review desk with separate reviewer annotations remains available via the web build and `python -m pramaan.app.api --policy policies/policy-v4.json`. The original API defaults to v1 when its policy flag is omitted.

## Standalone and browser checks

After the dashboard build run `python scripts/pack_demo.py Pramaan.html`. Open the generated file without a server. This version embeds the images, fonts, score charts and model responses. Local CUDA uploads require the loopback server described above.

The optional development check uses Playwright 1.66.1 with Chromium. In a development environment install Playwright and its Chromium browser, then run `python scripts/check_dashboard.py`. The check routes GET requests directly to the local FastAPI application with TestClient. It blocks external requests and writes screenshots under `var/dashboard-check`. On the restricted test machine we used `--single-process`.

## Landing page figures

The dashboard includes prebuilt offline figures. To regenerate them after the comparison reports are available, use a separate Python environment with Plotly 7.2.0, Seaborn 0.13.2, pandas 3.1.2 and Matplotlib. Run the commands below before rebuilding the dashboard.

```sh
python scripts/track3/figures.py
python scripts/track3/risk.py > docs/results/RISK.md
```

[Grouped risk estimates](../results/RISK.md) use paired resampling of source invoices. The graph compares recorded methods on each set. Marker shapes distinguish the sets. Select a legend entry to isolate overlapping points. The model time excludes human review.
