"""Audit locked cohort and exercise production page decoding without model calls."""

import hashlib
import json
from pathlib import Path

from pramaan.quality import assess
from pramaan.render import render_file
from pramaan.schemas import InputRow

ROOT = Path(__file__).resolve().parents[2]


def verify():
    for name in ("locked", "cohort"):
        for row in (ROOT / f"docs/v5/{name}.sha256").read_text().splitlines():
            digest, path = row.split()
            if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
                raise ValueError(f"changed {path}")
    pixels = set()
    for name in ("indian", "international"):
        directory = ROOT / "var/v5-cohort" / name
        lines = (directory / "inputs.jsonl").read_text().splitlines()
        if len(lines) != 540:
            raise ValueError("unexpected cohort size")
        for line in lines:
            row = InputRow.model_validate(json.loads(line))
            page = render_file(directory / row.path)
            if page.file_sha256 != row.file_sha256 or page.pixel_sha256 in pixels:
                raise ValueError(f"duplicate or changed page {row.id}")
            pixels.add(page.pixel_sha256)
            assess(page.png)
        print(name, len(lines), "page integrity, decoding and quality checks passed")


if __name__ == "__main__":
    verify()
