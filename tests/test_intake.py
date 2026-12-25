import io
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from run_on_folder import build_manifest

from pramaan.intake import pages
from pramaan.render import MAX_PIXELS, render_bytes


def page(w=300, h=420):
    im = Image.new("RGB", (w, h), "white")
    im.paste("black", (20, 20, 120, 50))
    return im


def save(im, path, **kw):
    im.save(path, **kw)
    return path


def test_normal_files_are_untouched(tmp_path):
    for ext in ("png", "jpg", "webp", "tiff"):
        f = save(page(), tmp_path / f"a.{ext}")
        assert pages(f) == [(f.name, f.suffix, f.read_bytes())]


@pytest.mark.parametrize("tag,turn", [(3, 180), (6, 90), (8, 270)])
def test_rotated_phone_photo_is_upright(tmp_path, tag, turn):
    exif = Image.Exif()
    exif[0x0112] = tag
    f = save(page().rotate(turn, expand=True), tmp_path / "p.jpg", exif=exif, quality=95)
    out = Image.open(io.BytesIO(render_bytes(pages(f)[0][2]).png))
    assert out.size == (300, 420)
    assert max(x[1] for x in ImageChops.difference(out, page()).resize((30, 42), Image.BOX).getextrema()) < 25


def test_multipage_pdf_and_tiff_are_split(tmp_path):
    import pymupdf
    d = pymupdf.open()
    for n in (50, 90):
        d.new_page().draw_rect(pymupdf.Rect(10, 10, n, n), fill=(0, 0, 0))
    d.save(tmp_path / "two.pdf")
    page().save(tmp_path / "t.tiff", save_all=True, append_images=[page(200, 200)])
    for name in ("two.pdf", "t.tiff"):
        got = pages(tmp_path / name)
        assert [g[0] for g in got] == [f"{name} · page 1", f"{name} · page 2"]
        for g in got:
            render_bytes(g[2])


def test_oversized_photo_is_reduced(tmp_path):
    f = save(Image.new("L", (7000, 9900), 255), tmp_path / "big.png")
    p = render_bytes(pages(f)[0][2])
    assert p.width * p.height <= MAX_PIXELS and abs(p.width / p.height - 7000 / 9900) < 0.001
    assert Image.MAX_IMAGE_PIXELS == MAX_PIXELS


def test_folder_reports_what_it_skips(tmp_path, capsys):
    src = tmp_path / "in"
    src.mkdir()
    save(page(), src / "ok.png")
    (src / "copy.png").write_bytes((src / "ok.png").read_bytes())
    (src / "notes.docx").write_bytes(b"x")
    (src / "broken.pdf").write_bytes(b"%PDF-1.4 broken")
    m = build_manifest(src, tmp_path / "out", "payable_now")
    assert len(m.read_text().splitlines()) == 2  # one unique image; the broken PDF goes on to review
    assert "SKIPPED notes.docx" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="does not exist"):
        build_manifest(tmp_path / "nope", tmp_path / "out2", "payable_now")


def test_see_through_and_16_bit_pages_keep_their_text():
    import io
    from PIL import Image, ImageDraw
    from pramaan.intake import split
    def data(im, fmt="PNG"): b = io.BytesIO(); im.save(b, fmt); return b.getvalue()
    def grey(d): im = Image.open(io.BytesIO(split("x.png", d)[0][2])).convert("L"); return im.getpixel((5, 5)), im.getpixel((50, 50))
    clear = Image.new("RGBA", (100, 100), (0, 0, 0, 0)); ImageDraw.Draw(clear).rectangle((40, 40, 60, 60), fill=(0, 0, 0, 255))
    assert grey(data(clear)) == (255, 0) and grey(data(clear, "WEBP"))[0] == 255
    px = [40000 if 40 <= x < 60 and 40 <= y < 60 else 65535 for y in range(100) for x in range(100)]
    deep = Image.frombytes("I;16", (100, 100), b"".join(v.to_bytes(2, "little") for v in px)); a, b = grey(data(deep)); assert a == 255 and abs(b - 156) <= 1
    solid = data(Image.new("RGBA", (100, 100), (9, 9, 9, 255))); assert split("x.png", solid)[0][2] == solid
