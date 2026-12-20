"""Official Patram 1.5 reader for one CUDA GPU (local machine or inside a Modal container).

STATUS: input format aligned with official examples/inference_hf.py (rev 02bef1fe); GPU run pending. The model repo is gated; its custom code (processing_patram15.py,
modeling_patram15.py, examples/hf_examples.py) must be reviewed at the pinned revision before
trust_remote_code is enabled. The message format below follows the standard transformers
image-text-to-text chat API and MUST be checked against examples/hf_examples.py during the pilot.
torch/transformers are imported lazily so CPU-only installs never need them.
"""
from __future__ import annotations

import io
import os

from ..prompts import Prompt
from ..schemas import RawRead
from . import DECODING, ReaderUnavailable, now

MODEL_ID = "bharatgenai/Patram1.5-7B"
# Resolved immutable revision observed on the Hub 2026-12-19 (repo_info sha). Re-verify before use.
REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"
MAX_CONTEXT = 32768


class PatramReader:
    kind = "patram-cuda"
    publishable = True

    def __init__(self, model_path: str | None = None, revision: str = REVISION,
                 kind: str = "patram-cuda", max_new_tokens: int = DECODING["max_new_tokens"]):
        self.model_path = model_path or os.environ.get("PRAMAAN_PATRAM_PATH") or MODEL_ID
        self.revision = revision
        self.kind = kind
        self.max_new_tokens = max_new_tokens
        self._model = None
        self._proc = None
        self.versions: dict = {}

    def available(self) -> tuple[bool, str]:
        try:
            import torch
        except ImportError:
            return False, "torch not installed (install requirements-gpu.txt on a CUDA machine)"
        import torch
        if not torch.cuda.is_available():
            return False, "no CUDA device: the official Patram reader needs one NVIDIA GPU (>=24 GB)"
        return True, f"CUDA available: {torch.cuda.get_device_name(0)}"

    def _load(self):
        if self._model is not None:
            return
        ok, why = self.available()
        if not ok:
            raise ReaderUnavailable(why)
        import torch
        import transformers
        from transformers import AutoModelForImageTextToText, AutoProcessor

        local = os.path.isdir(self.model_path)
        kw = dict(trust_remote_code=True)
        if not local:
            kw["revision"] = self.revision
        self._proc = AutoProcessor.from_pretrained(self.model_path, **kw)
        self._model = AutoModelForImageTextToText.from_pretrained(
            self.model_path, torch_dtype=torch.bfloat16, device_map="cuda", **kw).eval()
        self.versions = {"torch": str(torch.__version__), "transformers": str(transformers.__version__),
                         "gpu": str(torch.cuda.get_device_name(0))}

    def read(self, *, id: str, png: bytes, page_sha256: str, prompt: Prompt,
             crop: tuple[int, int, int, int] | None = None) -> RawRead:
        t0 = now()
        base = dict(id=id, prompt_id=prompt.id, prompt_sha256=prompt.sha256, page_sha256=page_sha256,
                    crop=crop, model=MODEL_ID, revision=self.revision,
                    decoding={**DECODING, "max_new_tokens": self.max_new_tokens}, reader_kind=self.kind)
        try:
            self._load()
            import torch
            from PIL import Image

            img = Image.open(io.BytesIO(png)).convert("RGB")
            # Matches the official examples/inference_hf.py at the pinned revision (checked 2026-12-19):
            # image placeholder in the chat turn, template rendered as text, then processor(text, images).
            messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt.text}]}]
            text_in = self._proc.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = self._proc(text=text_in, images=[img], return_tensors="pt").to(self._model.device)
            n_in = int(inputs["input_ids"].shape[-1])
            if n_in + self.max_new_tokens > MAX_CONTEXT:
                raise RuntimeError(f"CONTEXT_OVERFLOW:{n_in}")
            with torch.inference_mode():
                out = self._model.generate(**inputs, do_sample=False, num_beams=1,
                                           max_new_tokens=self.max_new_tokens)
            gen = out[0, n_in:]
            text = self._proc.post_process_image_text_to_text(out[:, n_in:])[0].strip()
            eos = self._model.generation_config.eos_token_id
            eos = set(eos if isinstance(eos, list) else [eos])
            truncated = len(gen) >= self.max_new_tokens and int(gen[-1]) not in eos
            peak = torch.cuda.max_memory_allocated() // (1024 ** 2)
            return RawRead(**base, output=text, elapsed_s=now() - t0, image_size=img.size,
                           new_tokens=len(gen), truncated=truncated,
                           error="TRUNCATED_GENERATION" if truncated else None,
                           versions={**self.versions, "peak_alloc_mib": int(peak)})
        except ReaderUnavailable:
            raise
        except Exception as e:  # OOM, timeouts, bad inputs: recorded, routed to review
            name = type(e).__name__
            code = "OOM" if "OutOfMemory" in name else name
            return RawRead(**base, output=None, elapsed_s=now() - t0, error=f"{code}: {str(e)[:160]}",
                           versions=self.versions)
