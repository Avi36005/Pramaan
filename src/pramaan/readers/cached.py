"""Reuse stored Patram reads; call the live Patram reader only for reads not yet stored.
Used to apply a changed verifier without paying again for identical (page, prompt, crop) reads."""
from __future__ import annotations


class CachedReader:
    publishable = True

    def __init__(self, stored: list[dict], live):
        from ..schemas import RawRead
        self.live = live
        self.kind = getattr(live, "kind", "patram-modal")
        self.revision = getattr(live, "revision", None)
        self.rows = {}
        for d in stored:
            r = RawRead.model_validate(d)
            self.rows[(r.id, r.prompt_sha256, r.page_sha256, tuple(r.crop) if r.crop else None)] = r
        self.reused = 0
        self.fresh = 0

    def available(self):
        return self.live.available()

    def read(self, *, id, png, page_sha256, prompt, crop=None):
        r = self.rows.get((id, prompt.sha256, page_sha256, tuple(crop) if crop else None))
        if r is not None:
            self.reused += 1
            return r
        self.fresh += 1
        return self.live.read(id=id, png=png, page_sha256=page_sha256, prompt=prompt, crop=crop)
