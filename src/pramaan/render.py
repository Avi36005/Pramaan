"""Untrusted document -> pixels. Never extracts embedded text. Single page only in v1."""
from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

MAX_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 40_000_000
DPI = 150
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class RenderError(ValueError):
    pass


@dataclass(frozen=True)
class Page:
    png: bytes
    width: int
    height: int
    file_sha256: str
    pixel_sha256: str  # hash of decoded RGB pixels: metadata/renames never change it


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _pixels_hash(img: Image.Image) -> str:
    rgb = img.convert("RGB")
    return sha256(f"{rgb.width}x{rgb.height}".encode() + rgb.tobytes())


def _finish(img: Image.Image, file_hash: str) -> Page:
    rgb = img.convert("RGB")  # drops EXIF/ICC/text chunks
    if rgb.width * rgb.height > MAX_PIXELS:
        raise RenderError("PIXEL_CAP")
    buf = io.BytesIO()
    rgb.save(buf, format="PNG", optimize=False)
    return Page(buf.getvalue(), rgb.width, rgb.height, file_hash, _pixels_hash(rgb))


def render_bytes(data: bytes, *, dpi: int = DPI) -> Page:
    if len(data) > MAX_BYTES:
        raise RenderError("BYTE_CAP")
    if not data:
        raise RenderError("EMPTY_FILE")
    fh = sha256(data)
    if data[:5] == b"%PDF-":
        import pymupdf as fitz  # rasterise only

        try:
            doc = fitz.open(stream=data, filetype="pdf")
        except Exception:
            raise RenderError("CORRUPT_PDF") from None
        try:
            if doc.needs_pass or doc.is_encrypted:
                raise RenderError("ENCRYPTED_PDF")
            if doc.page_count != 1:
                raise RenderError(f"UNSUPPORTED_PAGE_COUNT:{doc.page_count}")
            pix = doc[0].get_pixmap(dpi=dpi, alpha=False, annots=True)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        finally:
            doc.close()
        return _finish(img, fh)
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in {"PNG", "JPEG", "WEBP", "TIFF"}:
            raise RenderError("UNSUPPORTED_TYPE")
        if getattr(img, "n_frames", 1) != 1:
            raise RenderError("UNSUPPORTED_PAGE_COUNT")
        img.load()
    except RenderError:
        raise
    except Exception:
        raise RenderError("CORRUPT_IMAGE") from None
    return _finish(img, fh)


def render_file(path: str | Path, **kw) -> Page:
    return render_bytes(Path(path).read_bytes(), **kw)


def crop_bottom_right(page: Page, frac_w: float = 0.62, frac_h: float = 0.55) -> tuple[bytes, tuple[int, int, int, int]]:
    """Non-semantic crop: settlement blocks sit low on invoices. Generous padding, no labels used."""
    img = Image.open(io.BytesIO(page.png))
    x0 = int(page.width * (1 - frac_w))
    y0 = int(page.height * (1 - frac_h))
    box = (x0, y0, page.width, page.height)
    buf = io.BytesIO()
    img.crop(box).save(buf, format="PNG")
    return buf.getvalue(), box


def crop_adaptive(page: Page, *, min_width: int = 1100) -> tuple[bytes, tuple[int, int, int, int]]:
    """Non-semantic adaptive crop for the settlement block (no labels, no answer key used).
    Full width (totals may sit left, right or in a sidebar); lower 60% of tall pages, lower 75% of
    short wide pages; upscaled so small digits get more pixels. Box is in original-page coordinates."""
    img = Image.open(io.BytesIO(page.png)).convert("RGB")
    frac_h = 0.60 if page.height >= page.width else 0.75
    box = (0, int(page.height * (1 - frac_h)), page.width, page.height)
    c = img.crop(box)
    if c.width < min_width:
        k = min_width / c.width
        c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    c.save(buf, format="PNG")
    return buf.getvalue(), box
