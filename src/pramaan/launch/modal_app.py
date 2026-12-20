"""Modal app definition. OPTIONAL GPU execution option only; never imported by tests or CPU code.

Only ever executed by `pramaan.launch.modal_launch` in an isolated child process after the Gate
has passed and reserved cost. Do not run `modal run`/`modal deploy` on this file by hand.
STATUS: UNTESTED (no live run approved). Confirm option names against the pinned modal SDK.
"""
import os

import modal

APP_NAME = "pramaan-patram-pilot"
VOLUME_NAME = "pramaan-weights-v1"
SECRET_NAME = "pramaan-hf-read."  # exact name as created in the Modal dashboard (trailing dot)
REVISION = os.environ.get("PRAMAAN_MODEL_REVISION", "02bef1fe7f87ee19288aacca852a7314567e3d96")
WEIGHTS = f"/weights/{REVISION}"
TIMEOUT = int(os.environ.get("PRAMAAN_TIMEOUT_S", "900"))

app = modal.App(APP_NAME)
vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)  # allowlisted, owner-approved 2026-12-19

cpu_image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub==0.36.0")
gpu_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.10.0", "torchvision", "transformers==4.57.6", "accelerate", "einops",
                 "pillow", "pydantic", "pymupdf")
    .add_local_python_source("pramaan")  # package code only: no gold labels, no working tree
    .add_local_dir(os.path.join(os.path.dirname(__file__), "..", "..", "..", "prompts"), "/prompts")  # PROMPT_DIR resolves to /prompts in the container
)


@app.function(image=cpu_image, volumes={"/weights": vol}, secrets=[modal.Secret.from_name(SECRET_NAME)],
              timeout=3600, retries=0, max_containers=1, min_containers=0, buffer_containers=0)
def download_weights() -> dict:
    """CPU-only, gated download of the reviewed snapshot into the private Volume."""
    from huggingface_hub import snapshot_download
    done = os.path.join(WEIGHTS, "model.safetensors.index.json")
    if not os.path.exists(done):
        snapshot_download("bharatgenai/Patram1.5-7B", revision=REVISION, local_dir=WEIGHTS,
                          token=os.environ["HF_TOKEN"])
        vol.commit()
    ex = {}
    for f in ("examples/inference_hf.py", "examples/hf_examples.py", "chat_template.jinja", "config.json"):
        fp = os.path.join(WEIGHTS, f)
        if os.path.exists(fp):
            ex[f] = open(fp).read()[:20000]
    return {"path": WEIGHTS, "revision": REVISION, "examples": ex}


@app.function(image=gpu_image, gpu="L4", volumes={"/weights": vol}, timeout=TIMEOUT, retries=0,
              max_containers=1, min_containers=0, buffer_containers=0, scaledown_window=60,
              startup_timeout=600)
def read_pages(items: list[dict], deadline_unix: float, max_calls: int, stop_after_first_invalid: bool) -> str:
    """items: [{id, png(bytes), task}] only pixels + opaque ids. Enforces a worker-side deadline,
    call cap and first-page stop. No token is present in this container."""
    import time

    from pramaan.pipeline import run_page
    from pramaan.readers.patram import PatramReader
    from pramaan.render import Page, sha256

    reader = PatramReader(model_path=WEIGHTS, revision=REVISION, kind="patram-modal")
    stored = [r for it in items for r in it.get("stored", [])]
    if stored:  # reuse identical stored reads; the model is loaded only if a read is missing
        from pramaan.readers.cached import CachedReader
        reader = CachedReader(stored, reader)
    t0 = time.time()
    results, calls = [], 0
    for n, it in enumerate(items):
        if time.time() > deadline_unix or calls + 3 > max_calls:
            results.append({"id": it["id"], "skipped": "deadline_or_call_cap"})
            continue
        import io

        from PIL import Image
        img = Image.open(io.BytesIO(it["png"]))
        page = Page(it["png"], img.width, img.height, "", it.get("pixel_sha256") or sha256(img.convert("RGB").tobytes()))  # same key as local runs
        res = run_page(reader, it["id"], it["task"], page, policy=None)
        calls += len(res.reads)
        results.append({"id": it["id"], "reads": [r.model_dump() for r in res.reads],
                        "decisions": {k: d.model_dump() for k, d in res.decisions.items()}})
        if n == 0 and stop_after_first_invalid and any(r.error for r in res.reads):
            break
    import json

    import torch
    # Plain JSON text only: the local client has no torch, so no torch objects may cross the wire.
    return json.dumps({"results": results, "calls": calls, "fresh_calls": getattr(reader, "fresh", calls),
                       "reused_reads": getattr(reader, "reused", 0), "wall_s": time.time() - t0,
                       "gpu": str(torch.cuda.get_device_name(0)),
                       "peak_reserved_mib": int(torch.cuda.max_memory_reserved() // 2**20)}, default=str)
