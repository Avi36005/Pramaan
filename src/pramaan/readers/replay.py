"""Replay previously stored raw reads. Labelled replay; never claims fresh inference."""
from __future__ import annotations

from pathlib import Path

from ..schemas import RawRead


class ReplayReader:
    kind = "replay"
    publishable = True  # publishes only what a real reader wrote; results labelled "replay"

    def __init__(self, raw_path: str):
        self.rows: dict[tuple, RawRead] = {}
        for line in Path(raw_path).read_text(encoding="utf-8").splitlines():
            r = RawRead.model_validate_json(line)
            if r.reader_kind not in ("patram-cuda", "patram-modal"):
                raise ValueError(f"replay source must be a real Patram read, got {r.reader_kind}")
            self.rows[(r.id, r.prompt_sha256, r.page_sha256, r.crop)] = r

    def available(self):
        return True, f"replay of {len(self.rows)} stored Patram reads"

    def read(self, *, id, png, page_sha256, prompt, crop=None) -> RawRead:
        r = self.rows.get((id, prompt.sha256, page_sha256, tuple(crop) if crop else None))
        if r is None:
            raise KeyError(f"no stored read for {id}/{prompt.id}; replay cannot invent one")
        return r
