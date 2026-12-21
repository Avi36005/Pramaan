"""Generate a separate, synthetic, paired cohort. No Patram calls."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright

from pramaan.data import adapters, intl, synth

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "var/v5-cohort"


def records(path):
    return list(map(json.loads, path.read_text().splitlines()))


def audit():
    seen = {key: set() for key in ("id", "file_sha256", "group")}
    for folder in (ROOT / "data/built").iterdir():
        for name in ("inputs", "gold"):
            path = folder / f"{name}.jsonl"
            if path.exists():
                for row in records(path):
                    for key, values in seen.items():
                        if key in row:
                            values.add(row[key])
    for name in ("indian", "international"):
        folder = OUT / name
        pages, labels = [records(folder / f"{p}.jsonl") for p in ("inputs", "gold")]
        assert len(pages) == len(labels) == 540
        assert [p["id"] for p in pages] == [p["id"] for p in labels]
        for page in pages:
            assert set(page) == {"id", "task", "path", "file_sha256"}
            assert hashlib.sha256((folder / page["path"]).read_bytes()).hexdigest() == page["file_sha256"]
        for key, prior in seen.items():
            counts = Counter(r[key] for r in (labels if key == "group" else pages))
            assert set(counts.values()) == ({3} if key == "group" else {1})
            assert not prior.intersection(counts), key
            prior.update(counts)
        print(name, len(pages), "pages, 180 sources, verified")


def main():
    OUT.mkdir(exist_ok=False)
    synth.generate(
        OUT / "indian", split="test", families=["famA", "famB", "famC", "famD", "famE", "famF"], n_base=180, seed0=51271
    )
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--single-process", "--in-process-gpu", "--no-zygote", "--disable-gpu"])
        page = browser.new_page(java_script_enabled=False, offline=True, viewport={"width": 1240, "height": 1600})
        page.route("**/*", lambda route: route.abort())

        def render(html, dst):
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(dst), full_page=True)

        with patch.object(adapters, "render_html_offline", render):
            intl.generate(
                OUT / "international", split="test", families=["I1", "I2", "I3", "I4", "I5"], n_base=180, seed0=51272
            )
        browser.close()
    audit()


if __name__ == "__main__":
    main()
