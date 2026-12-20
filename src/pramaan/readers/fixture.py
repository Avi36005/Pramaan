"""TEST-ONLY reader. Returns labelled canned replies keyed by page hash. Never publishable."""
from __future__ import annotations

import json
from pathlib import Path

from ..prompts import Prompt
from ..schemas import RawRead
from . import DECODING


class FixtureReader:
    kind = "fixture"
    publishable = False

    def __init__(self, replies: dict | None = None, path: str | None = None):
        """replies: {(id or page_sha256): {prompt_id_prefix: output_text | {"error": str}}}"""
        self.replies = dict(replies or {})
        if path:
            self.replies.update(json.loads(Path(path).read_text(encoding="utf-8")))
        self.calls = 0

    def available(self):
        return True, "TEST FIXTURE reader (not Patram, never publishable)"

    def read(self, *, id, png, page_sha256, prompt: Prompt, crop=None) -> RawRead:
        self.calls += 1
        entry = self.replies.get(id) or self.replies.get(page_sha256) or {}
        key = next((k for k in entry if prompt.id.startswith(k)), None)
        val = entry.get(key) if key else None
        err = None
        out = None
        if isinstance(val, dict) and "error" in val:
            err = val["error"]
        elif val is None:
            err = "FIXTURE_MISSING"
        else:
            out = val
        return RawRead(id=id, prompt_id=prompt.id, prompt_sha256=prompt.sha256, page_sha256=page_sha256,
                       crop=crop, model="TEST-FIXTURE", revision="fixture", decoding=DECODING, output=out,
                       elapsed_s=0.0, error=err, reader_kind=self.kind)
