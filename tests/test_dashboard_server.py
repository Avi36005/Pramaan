"""The local server must serve every file the built dashboard asks for, and accept a rotated photo."""
import importlib.util
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dashboard/dist"


@pytest.fixture
def client(tmp_path, monkeypatch):
    if not (DIST / "data/bundle.json").exists():
        pytest.skip("dashboard is not built")
    from pramaan.app import api
    monkeypatch.setattr(api, "render_bytes", api.render_bytes)  # restored after the test
    spec = importlib.util.spec_from_file_location("serve_dashboard", ROOT / "scripts/serve_dashboard.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return TestClient(m.dashboard(tmp_path / "db.sqlite", "fixture", str(ROOT / "fixtures/demo/replies.json")))


def test_every_built_file_is_served(client):
    assert client.get("/").content == (DIST / "index.html").read_bytes()
    for p in DIST.rglob("*"):
        if p.is_file() and p.name != "index.html" and "pages" not in p.parts:
            assert client.get("/" + p.relative_to(DIST).as_posix()).content == p.read_bytes(), p


def test_rotated_photo_and_long_pdf(client):
    import pymupdf
    exif = Image.Exif()
    exif[0x0112] = 6
    buf = io.BytesIO()
    Image.new("RGB", (420, 300), "white").save(buf, format="JPEG", exif=exif)
    r = client.post("/api/upload", files={"file": ("p.jpg", buf.getvalue(), "image/jpeg")}).json()
    assert Image.open(io.BytesIO(client.get(f"/api/page/{r['id']}.png").content)).size == (300, 420)
    d = pymupdf.open()
    d.new_page()
    d.new_page()
    r = client.post("/api/upload", files={"file": ("two.pdf", d.tobytes(), "application/pdf")})
    assert r.status_code == 422 and "2 pages" in r.text
