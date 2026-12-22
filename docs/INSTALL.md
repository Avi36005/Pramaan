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

The report lives under `runs/reproduce-*/`. The command checks the frozen manifest, archived results and input files, re-fits the threshold, regenerates decisions using the saved reads and scores all 12 comparisons. It never loads weights. Only the two optional Hyperbots benchmark image sets can be absent. To audit grouped statistics run `python scripts/research_audit.py` and compare its JSON with [the saved results](research-audit.json). Run `python -m pytest -q` for the suite. Two tests use a separate project kit and skip in an independent clone.

## Fresh inference

Use a separate Python environment on Linux with a compatible NVIDIA driver, one 24 GB CUDA GPU and space for model weights. The CPU lock pins Hub 2.8.0. [Transformers 4.57.6](https://github.com/huggingface/transformers/blob/v4.57.6/setup.py#L106) requires Hub below 1.0. The GPU requirements therefore stand alone. The exact package versions from the checked run are in [pip-freeze.txt](../results/gpu_folder_check/pip-freeze.txt). The folder command was checked on 22 December 2026 in a clean Linux container with an L4 ([record](../results/gpu_folder_check/)). Other GPUs and the upload server remain unverified.

```sh
python3.12 -m venv .venv-gpu
. .venv-gpu/bin/activate
python -m pip install -r requirements-gpu.txt -e .
python -m pip check
python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh
```

First obtain authorised access to [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B). The reader executes custom model code. Review revision `02bef1fe7f87ee19288aacca852a7314567e3d96` and use a local snapshot of that revision via `PRAMAAN_PATRAM_PATH` or authenticate to the Hub yourself. For offline GPU use, set that path and `HF_HUB_OFFLINE=1`. Fresh work uses local CUDA and writes separate, timestamped runs. It requires no Modal credentials. Exit 3 indicates no available reader. Never pass a private financial document. For new synthetic examples use `python scripts/run_on_folder.py path/to/synthetic-pages --backend cuda`.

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
python scripts/track3/risk.py > docs/RISK.md
```

[Grouped risk estimates](RISK.md) use paired resampling of source invoices. The graph compares recorded methods on each set. Marker shapes distinguish the sets. Select a legend entry to isolate overlapping points. The model time excludes human review.
