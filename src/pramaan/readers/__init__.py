"""Reader interface. Only the official Patram reader may produce published results."""
from __future__ import annotations

import os
import time
from typing import Protocol

from ..prompts import Prompt
from ..schemas import RawRead


class ReaderUnavailable(RuntimeError):
    pass


class Reader(Protocol):
    kind: str
    publishable: bool

    def available(self) -> tuple[bool, str]: ...

    def read(self, *, id: str, png: bytes, page_sha256: str, prompt: Prompt,
             crop: tuple[int, int, int, int] | None = None) -> RawRead: ...


DECODING = {"do_sample": False, "num_beams": 1, "max_new_tokens": 768}


def get_reader(name: str, *, publish: bool, **kw) -> Reader:
    """Factory. A published run can only obtain a publishable reader; there is no fallback."""
    if name == "fixture":
        if publish or os.environ.get("PRAMAAN_PUBLISH") == "1":
            raise ReaderUnavailable("fixture reader can never be used in a published evaluation")
        from .fixture import FixtureReader
        return FixtureReader(**kw)
    if name == "patram-cuda":
        from .patram import PatramReader
        return PatramReader(**kw)
    if name == "replay":
        from .replay import ReplayReader
        return ReplayReader(**kw)
    raise ReaderUnavailable(f"unknown reader {name!r}")


def timed_error(id, prompt, page_sha256, kind, err, crop=None, model="n/a", revision="n/a") -> RawRead:
    return RawRead(id=id, prompt_id=prompt.id, prompt_sha256=prompt.sha256, page_sha256=page_sha256,
                   crop=crop, model=model, revision=revision, decoding=DECODING, output=None,
                   elapsed_s=0.0, error=err[:200], reader_kind=kind)


now = time.perf_counter
