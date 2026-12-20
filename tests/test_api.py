from pathlib import Path

from fastapi.testclient import TestClient

from pramaan.app.api import create_app

DEMO = Path(__file__).resolve().parents[1] / "fixtures" / "demo"


def client(tmp_path, backend="fixture"):
    return TestClient(create_app(str(tmp_path / "db.sqlite"), backend, str(DEMO / "replies.json")))


def up(c, name):
    return c.post("/api/upload", files={"file": (f"{name}.png", (DEMO / f"{name}.png").read_bytes(), "image/png")}).json()


def test_health_discloses_unavailable_reader_honestly(tmp_path):
    h = client(tmp_path, "patram-cuda").get("/api/health").json()
    assert h["reader_available"] is False and "torch" in h["reader_status"] or "CUDA" in h["reader_status"]


def test_upload_without_reader_is_pending_not_faked(tmp_path):
    c = client(tmp_path, "patram-cuda")
    r = up(c, "correct")
    assert r["state"] == "pending_reader"
    assert c.get("/api/decisions").json() == []


def test_walkthrough_correct_disputed_missing_zero(tmp_path):
    c = client(tmp_path)
    assert c.get("/api/health").json()["test_fixture"] is True
    ids = {n: up(c, n)["id"] for n in ("correct", "zero_due", "disputed", "missing")}
    v1 = {n: c.get(f"/api/decision/{i}").json()["variants"]["V1"] for n, i in ids.items()}
    assert v1["correct"]["status"] == "accept"
    assert v1["zero_due"]["status"] == "accept" and v1["zero_due"]["minor"] == 0
    assert v1["disputed"]["status"] == "review" and v1["disputed"]["minor"] is None
    assert v1["missing"]["status"] == "abstain" and v1["missing"]["minor"] is None
    # repeat upload is a cache hit, not a new run
    assert up(c, "correct")["state"] == "cached"


def test_correction_persists_without_altering_machine_decision(tmp_path):
    c = client(tmp_path)
    i = up(c, "disputed")["id"]
    d = c.get(f"/api/decision/{i}").json()["variants"]["V3"]
    assert c.post("/api/review", json={"run_id": d["run_id"], "id": i, "action": "correct", "minor": 123400,
                                       "note": "checked statement"}).status_code == 200
    c2 = TestClient(create_app(str(tmp_path / "db.sqlite"), "fixture", str(DEMO / "replies.json")))  # "refresh"
    after = c2.get(f"/api/decision/{i}").json()
    assert after["variants"]["V3"]["status"] == d["status"] and after["variants"]["V3"]["minor"] is None
    assert after["reviews"][0]["minor"] == 123400


def test_bad_review_and_corrupt_upload_rejected(tmp_path):
    c = client(tmp_path)
    assert c.post("/api/review", json={"run_id": "x", "id": "y", "action": "pay", "minor": 1}).status_code == 422
    assert c.post("/api/review", json={"run_id": "x", "id": "y", "action": "correct", "minor": True}).status_code == 422
    r = c.post("/api/upload", files={"file": ("x.pdf", b"%PDF-1.4 junk", "application/pdf")})
    assert r.status_code == 422 and "CORRUPT_PDF" in r.text
