"""Versioned prompt registry. Final strings are hashed; gold values can never enter a prompt."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parents[2] / "prompts"
FIELD = {"payable_now": "payable_now (amount still payable now)",
         "invoice_total": "invoice_total (this invoice's total before settlements)"}


@dataclass(frozen=True)
class Prompt:
    id: str
    text: str

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()


def _load(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8").strip()


def b0(task: str) -> Prompt:
    return Prompt(f"B0_{task}.v1", _load(f"B0_{task}.v1.txt"))


def b1(task: str) -> Prompt:
    return Prompt("B1_structured.v1", _load("B1_structured.v1.txt").format(field=FIELD[task]))


def reread() -> Prompt:
    return Prompt("R1_reread.v1", _load("R1_reread.v1.txt"))


def audit(task: str) -> Prompt:
    """Whole-page OCR 3.0-style audit: list only the rows that can carry the requested field."""
    return Prompt(f"A1_audit_{task}.v1", _load(f"A1_audit_{task}.v1.txt"))


def summary(task: str) -> Prompt:
    """v4: whole-summary read so the payable can be recomputed from total and adjustments."""
    return Prompt(f"A2_summary_{task}.v1", _load(f"A2_summary_{task}.v1.txt"))


def manifest() -> dict[str, str]:
    out = {}
    for t in FIELD:
        for p in (b0(t), b1(t), audit(t)):
            out[f"{p.id}:{t}"] = p.sha256
    out[reread().id] = reread().sha256
    return out
