"""Dataset adapters -> blind inputs.jsonl + private gold.jsonl. No dataset code is executed.

Public sets are pinned by revision. A missing or altered download is a hard failure; there is no
substitute dataset.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from decimal import Decimal
from pathlib import Path

from PIL import Image

SOURCES = {
    "invoice_totals": {"repo": "hyperbots-inc/synthetic-invoice-totals",
                       "revision": "47e8a20859b04eb3c622650f40ed55381e9be619", "count": 100,
                       "license": "CC BY 4.0", "author": "Hyperbots Inc."},
    "invoice_extraction": {"repo": "hyperbots-inc/synthetic-invoice-extraction",
                           "revision": "d896aa34de210ab5ccd2d2730d417254e8926763", "count": 200,
                           "license": "CC BY 4.0", "author": "Hyperbots Inc."},
}


class DatasetError(RuntimeError):
    pass


def to_minor(v) -> int:
    t = str(v).strip()
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d{1,2})?", t):  # verified format of the pinned label strings
        t = t.replace(",", "")
    d = Decimal(t)
    q = d * 100
    if q != q.to_integral_value():
        raise DatasetError(f"sub-paise gold value {v}")
    return int(q)


def opaque(prefix: str, key: str) -> str:
    return prefix + hashlib.sha256(key.encode()).hexdigest()[:10]


def download(name: str, cache: Path) -> Path:
    from huggingface_hub import snapshot_download
    s = SOURCES[name]
    pat = ["data/test/*", "README.md"] if name == "invoice_totals" else ["data/test.jsonl", "README.md"]
    return Path(snapshot_download(s["repo"], repo_type="dataset", revision=s["revision"], allow_patterns=pat,
                                  local_dir=str(cache / name.replace("_", "-")), token=False))


def build_invoice_totals(src: Path, out: Path) -> dict:
    meta = src / "data" / "test" / "metadata.jsonl"
    if not meta.exists():
        raise DatasetError(f"missing {meta}: download invoice_totals at pinned revision first")
    rows = [json.loads(l) for l in meta.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(rows) != SOURCES["invoice_totals"]["count"]:
        raise DatasetError(f"expected 100 rows, got {len(rows)}")
    need = {"file_name", "id", "payable_amount", "scenario"}
    (out / "pages").mkdir(parents=True, exist_ok=True)
    inputs, gold = [], []
    for r in rows:
        if need - set(r):
            raise DatasetError(f"missing columns {need - set(r)}")
        img = Image.open(src / "data" / "test" / r["file_name"]).convert("RGB")  # strips EXIF
        oid = opaque("it", r["id"])
        dst = out / "pages" / f"{oid}.png"
        img.save(dst, format="PNG")
        data = dst.read_bytes()
        inputs.append({"id": oid, "path": f"pages/{oid}.png", "task": "payable_now",
                       "file_sha256": hashlib.sha256(data).hexdigest()})
        gold.append({"id": oid, "task": "payable_now", "kind": "answerable", "minor": to_minor(r["payable_amount"]),
                     "unit": "INR" if "₹" in str(r.get("payable_text", "")) else None, "group": r["id"],
                     "source": "invoice_totals", "scenario": r["scenario"],
                     "emphasis_misleading": r.get("emphasis_misleading"), "source_id": r["id"]})
    return _write(out, inputs, gold, "invoice_totals")


def render_html_offline(html: str, dst: Path, width: int = 1240) -> None:
    """Render self-contained HTML with JS, network and file access blocked (Playwright/Chromium).
    STATUS: requires `pip install playwright && playwright install chromium`; not part of CPU tests."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--disable-gpu"])
        ctx = b.new_context(java_script_enabled=False, viewport={"width": width, "height": 1600},
                            device_scale_factor=1, offline=True)
        page = ctx.new_page()
        page.route("**/*", lambda route: route.abort() if not route.request.url.startswith("data:")
                   and route.request.url != "about:blank" else route.continue_())
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(dst), full_page=True)
        b.close()


def trim_margins(img: Image.Image, pad: int = 40) -> Image.Image:
    """Deterministic, non-semantic: crop to the non-white bounding box plus padding."""
    from PIL import ImageChops
    bg = Image.new("RGB", img.size, (255, 255, 255))
    box = ImageChops.difference(img, bg).convert("L").point(lambda p: 255 if p > 12 else 0).getbbox()
    if not box:
        return img
    x0, y0, x1, y1 = box
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def build_invoice_extraction(src: Path, out: Path) -> dict:
    f = src / "data" / "test.jsonl"
    if not f.exists():
        raise DatasetError(f"missing {f}")
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(rows) != SOURCES["invoice_extraction"]["count"]:
        raise DatasetError(f"expected 200 rows, got {len(rows)}")
    (out / "pages").mkdir(parents=True, exist_ok=True)
    inputs, gold = [], []
    for r in rows:
        try:
            total = r["labels"]["entities"]["total_amount"]
            html = r["html"]
        except (KeyError, TypeError):
            raise DatasetError(f"row {r.get('id')} lacks html or labels.entities.total_amount") from None
        oid = opaque("ie", r["id"])
        dst = out / "pages" / f"{oid}.png"
        render_html_offline(html, dst)
        img = trim_margins(Image.open(dst).convert("RGB"))
        img.save(dst, format="PNG")
        data = dst.read_bytes()
        inputs.append({"id": oid, "path": f"pages/{oid}.png", "task": "invoice_total",
                       "file_sha256": hashlib.sha256(data).hexdigest()})
        gold.append({"id": oid, "task": "invoice_total", "kind": "answerable", "minor": to_minor(total),
                     "unit": r["labels"]["entities"].get("currency"), "group": r["id"], "source": "invoice_extraction",
                     "family": r.get("layout"), "country": r.get("country")})
    return _write(out, inputs, gold, "invoice_extraction")


def build_starter(starter_pilot: Path, out: Path) -> dict:
    """Copy the 20 permitted synthetic dev PDFs (kit originals) and their answer key."""
    (out / "pages").mkdir(parents=True, exist_ok=True)
    inputs = [json.loads(l) for l in (starter_pilot / "inputs.jsonl").read_text().splitlines() if l.strip()]
    gold = [json.loads(l) for l in (starter_pilot / "gold.jsonl").read_text().splitlines() if l.strip()]
    for r in inputs:
        shutil.copyfile(starter_pilot / r["path"], out / r["path"])
        if hashlib.sha256((out / r["path"]).read_bytes()).hexdigest() != r["file_sha256"]:
            raise DatasetError(f"digest mismatch {r['id']}")
    for g in gold:
        g["source"] = "starter_dev"
    return _write(out, inputs, gold, "starter_dev")


def _write(out: Path, inputs, gold, name) -> dict:
    ids = [r["id"] for r in inputs]
    if len(ids) != len(set(ids)):
        raise DatasetError("duplicate ids")
    (out / "inputs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in inputs))
    (out / "gold.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in gold))
    return {"name": name, "pages": len(inputs)}
