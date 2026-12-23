"""Official Patram 1.5 split over two smaller GPUs in half precision (float16), for free machines such as Kaggle's 2x T4.

The published results used one L4 in bfloat16. T4 cards have no native bfloat16, so answers can differ slightly here.
The weights, revision, prompts, decoding and decision rules are the same.
"""
from __future__ import annotations

from . import ReaderUnavailable
from .patram import PatramReader

GIB = 1024 ** 3


class SplitPatramReader(PatramReader):
    def __init__(self, *a, max_memory: dict | None = None, **kw):
        kw.setdefault("kind", "patram-split-fp16")
        super().__init__(*a, **kw)
        self.max_memory = max_memory

    def available(self) -> tuple[bool, str]:
        ok, why = super().available()
        if not ok or self.max_memory:
            return ok, why
        import torch
        sizes = [torch.cuda.get_device_properties(i).total_memory / GIB for i in range(torch.cuda.device_count())]
        if len(sizes) < 2 or sum(sizes) < 26:
            return False, f"needs two GPUs with 26 GB together, found {[round(s) for s in sizes]} GB"
        return True, f"{len(sizes)} GPUs, {sum(sizes):.0f} GB together"

    def _load(self):
        if self._model is not None:
            return
        ok, why = self.available()
        if not ok:
            raise ReaderUnavailable(why)
        import os

        import torch
        import transformers
        from transformers import AutoModelForImageTextToText, AutoProcessor

        kw = dict(trust_remote_code=True)
        if not os.path.isdir(self.model_path):
            kw["revision"] = self.revision
        # leave more room on the first GPU: it also holds the page image and the answer
        mem = self.max_memory or {i: "8GiB" if i == 0 else "13GiB" for i in range(torch.cuda.device_count())}
        self._proc = AutoProcessor.from_pretrained(self.model_path, **kw)
        self._model = AutoModelForImageTextToText.from_pretrained(self.model_path, torch_dtype=torch.float16, device_map="auto", max_memory=mem, **kw).eval()
        self.versions = {"torch": str(torch.__version__), "transformers": str(transformers.__version__), "dtype": "float16",
                         "gpu": " + ".join(torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count()))}


def pick_reader(model_path: str | None = None):
    """One GPU with 20 GB or more: the published setup. Otherwise two smaller GPUs. No other fallback."""
    one, two = PatramReader(model_path=model_path), SplitPatramReader(model_path=model_path)
    ok, why = one.available()
    if not ok:
        raise ReaderUnavailable(why)
    import torch
    if torch.cuda.get_device_properties(0).total_memory / GIB >= 20:
        return one
    ok, why = two.available()
    if not ok:
        raise ReaderUnavailable(why)
    return two
