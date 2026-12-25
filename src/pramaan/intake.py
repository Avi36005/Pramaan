"""Turn a user's files into single upright pages for the frozen reader. Pixels only; no text is extracted.

Files the frozen renderer already handles correctly pass through byte for byte. Only these are converted:
rotated phone photos, multi-page PDF or TIFF, HEIC, images above the pixel cap, see-through images and 16-bit scans.
"""
from __future__ import annotations

import io
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from .render import DPI, MAX_BYTES, MAX_PIXELS

EXT = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".heic", ".heif"}
MAX_PAGES = 20
HEIF = {b"ftyp" + x for x in (b"heic", b"heix", b"mif1", b"msf1", b"hevc")}
DECODE_CAP = 250_000_000  # refuse to decode anything larger than this


def _odd(img: Image.Image) -> bool:
    """See-through pixels would turn black, and 16-bit greys would turn white, in a plain RGB conversion."""
    if img.mode.startswith(("I", "F")):
        return True
    return ("A" in img.getbands() or "transparency" in img.info) and img.convert("RGBA").getchannel("A").getextrema()[0] < 255


def _flat(img: Image.Image) -> Image.Image:
    if img.mode.startswith(("I", "F")):
        top = img.getextrema()[1]
        k = 1 if top <= 255 else 1 / 257
        return img.convert("F").point(lambda v: v * k + 0).convert("L").convert("RGB")
    if _odd(img):
        img = img.convert("RGBA")
        return Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")
    return img.convert("RGB")


def _png(img: Image.Image) -> bytes:
    img = _flat(ImageOps.exif_transpose(img))
    if img.width * img.height > MAX_PIXELS:
        k = (MAX_PIXELS / (img.width * img.height)) ** 0.5
        img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _pdf(data: bytes) -> list[bytes] | None:
    import pymupdf

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:  # noqa: BLE001 - any damaged PDF goes on to review
        return None
    with doc:
        if doc.needs_pass or doc.is_encrypted or doc.page_count == 1:
            return None
        if doc.page_count > MAX_PAGES:
            raise ValueError(f"{doc.page_count} pages; the limit is {MAX_PAGES}")
        out = []
        for page in doc:
            pix = page.get_pixmap(dpi=DPI, alpha=False, annots=True)
            out.append(_png(Image.frombytes("RGB", (pix.width, pix.height), pix.samples)))
        return out


def pages(path: Path) -> list[tuple[str, str, bytes]]:
    """Read one file. See `split`."""
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"larger than {MAX_BYTES // 2**20} MB")
    return split(path.name, path.read_bytes())


def split(name: str, data: bytes) -> list[tuple[str, str, bytes]]:
    """[(label, extension, bytes)]. Raises ValueError with a plain reason when a file cannot be used.

    Damaged or encrypted files pass through unchanged so the pipeline records the error and sends them for review.
    """
    ext = Path(name).suffix.lower()
    keep = [(name, ext, data)]
    if data[:5] == b"%PDF-":
        parts = _pdf(data)
        return keep if parts is None else [(f"{name} · page {i}", ".png", b) for i, b in enumerate(parts, 1)]
    if data[4:12] in HEIF:
        try:
            import pillow_heif
        except ImportError:
            raise ValueError("HEIC needs `pip install pillow-heif`, or save the photo as JPEG") from None
        pillow_heif.register_heif_opener()
    cap = Image.MAX_IMAGE_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            Image.MAX_IMAGE_PIXELS = DECODE_CAP
            img = Image.open(io.BytesIO(data))
            if img.width * img.height > DECODE_CAP:
                raise ValueError("image dimensions are too large")
            frames = getattr(img, "n_frames", 1) if img.format == "TIFF" else 1
            if frames > MAX_PAGES:
                raise ValueError(f"{frames} pages; the limit is {MAX_PAGES}")
            if frames > 1:
                out = []
                for i in range(frames):
                    img.seek(i)
                    out.append((f"{name} · page {i + 1}", ".png", _png(img)))
                return out
            turned = img.getexif().get(0x0112, 1) not in (0, 1)
            if turned or _odd(img) or img.format == "HEIF" or img.width * img.height > MAX_PIXELS:
                return [(name, ".png", _png(img))]
    except ValueError:
        raise
    except Exception:  # noqa: BLE001 - any damaged image goes on to review
        return keep
    finally:
        Image.MAX_IMAGE_PIXELS = cap
    return keep
