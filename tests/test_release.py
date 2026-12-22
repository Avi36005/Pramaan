"""Release tooling: offline reproduction, own-folder runner, dashboard bundle. No GPU, no network."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_reproduce_full_passes(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "reproduce.py"), "--out", str(tmp_path)],
                       capture_output=True, text=True, timeout=600, check=False)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    rep = json.loads(next(tmp_path.glob("reproduce-*/reproduction.json")).read_text())
    assert rep["ok"] and not rep["quick"]
    sections = {c["section"] for c in rep["checks"]}
    assert {"integrity", "policy", "replay", "scoring", "headline"} <= sections
    assert sum(c["section"] == "replay" for c in rep["checks"]) == 4


def test_reproduce_detects_tampered_decision(tmp_path, monkeypatch):
    rp = _mod("reproduce")
    real = rp.RES
    fake = tmp_path / "results"
    import shutil
    shutil.copytree(real, fake)
    for p in fake.rglob("*"):
        p.chmod(0o755 if p.is_dir() else 0o644)
    f = fake / "v4_fresh" / "v4-stress_fresh" / "decisions_v4" / "decisions_V3.jsonl"
    rows = f.read_text().splitlines()
    d = json.loads(rows[0]); d["status"] = "accept"; d["minor"] = (d.get("minor") or 0) + 100
    rows[0] = json.dumps(d)
    f.write_text("\n".join(rows) + "\n")
    monkeypatch.setattr(rp, "RES", fake)
    log = rp.Log()
    rp.integrity(log)
    assert any(not c["ok"] and "v4_fresh" in c["check"] for c in log.rows)


def test_review_and_abstain_are_counted_separately():
    rp = _mod("reproduce")
    log = rp.Log()
    table = rp.scoring(log)
    assert all(c["ok"] for c in log.rows)
    v3 = table[("v4_fresh", "stress_fresh_v4")]["variants"]["V3"]
    assert (v3["review"], v3["abstain"]) == (43, 21)
    for r in table.values():
        for v in r["variants"].values():
            assert v["accepted"] + v["review"] + v["abstain"] == r["N"]


def test_folder_runner_refuses_without_gpu(tmp_path, capsys):
    pytest.importorskip("PIL")
    try:
        import torch  # noqa: F401
        pytest.skip("torch present; refusal path not testable here")
    except ImportError:
        pass
    rof = _mod("run_on_folder")
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "x.png").write_bytes((ROOT / "data/built/stress_fresh/pages/012c1816ba5c.png").read_bytes())
    assert rof.main([str(tmp_path / "in"), "--out", str(tmp_path / "out")]) == 3
    assert "READER UNAVAILABLE" in capsys.readouterr().out
    assert not (tmp_path / "out").exists()


def test_folder_manifest_is_blind_and_hashed(tmp_path):
    rof = _mod("run_on_folder")
    src = tmp_path / "in"; src.mkdir()
    (src / "Invoice 1.png").write_bytes((ROOT / "data/built/stress_fresh/pages/012c1816ba5c.png").read_bytes())
    (src / "notes.txt").write_text("ignored")
    man = rof.build_manifest(src, tmp_path / "m", "payable_now")
    rows = [json.loads(l) for l in man.read_text().splitlines()]
    assert len(rows) == 1 and set(rows[0]) == {"id", "path", "task", "file_sha256"}
    assert (tmp_path / "m" / rows[0]["path"]).exists()


def test_dashboard_bundle_is_genuine_and_consistent(tmp_path, monkeypatch):
    bd = _mod("build_dashboard_data")
    monkeypatch.setattr(bd, "OUT", tmp_path / "data")
    assert bd.main() == 0
    b = json.loads((tmp_path / "data" / "bundle.json").read_text())
    cases = {c["id"]: c for c in b["cases"]}
    assert len(cases) == 480
    caught, fail = cases[b["featured"]["caught"]], cases[b["featured"]["failure"]]
    assert (caught["outcome_v3code"], caught["outcome"]) == ("wrong_accept", "review")
    assert "SUMMARY_MATH_CONFLICT" in caught["decisions"]["V3"]["reason_codes"]
    assert fail["outcome"] == "wrong_accept" and fail["decisions"]["V3"]["minor"] == -4210200
    assert sum(c["caught_by_v4"] for c in b["cases"]) == 6
    # every model output shown is verbatim from a stored real Patram read
    raw = {}
    for ds in ("stress_fresh", "intl_fresh"):
        for l in (ROOT / f"results/v4_fresh/v4-{ds}/decisions_v4/raw.jsonl").read_text().splitlines():
            r = json.loads(l)
            assert r["reader_kind"] in ("patram-modal", "patram-cuda")
            raw[(r["id"], r["prompt_id"])] = r["output"]
    for c in b["cases"]:
        for rd in c["reads"]:
            assert raw[(c["id"], rd["prompt"])] == rd["output"]
    # per-set counts agree with the frozen analysis, review and abstain separate
    runs = {r["name"]: r for r in b["runs"]}
    for ds in ("stress_fresh", "intl_fresh"):
        v = runs[f"{ds}_v4"]["variants"]["V3"]
        got = [c["outcome"] for c in b["cases"] if c["set"] == ds]
        assert got.count("review") == v["review"] and got.count("abstain") == v["abstain"]
        assert got.count("wrong_accept") == v["wrong_accepted"]


def test_folder_duplicate_files_read_once_and_all_names_kept(tmp_path):
    rof = _mod("run_on_folder")
    src = tmp_path / "in"; src.mkdir()
    page = (ROOT / "data/built/stress_fresh/pages/012c1816ba5c.png").read_bytes()
    (src / "a.png").write_bytes(page)
    (src / "a copy.PNG").write_bytes(page)
    man = rof.build_manifest(src, tmp_path / "m", "payable_now")
    rows = [json.loads(l) for l in man.read_text().splitlines()]
    assert len(rows) == 1
    names = json.loads((tmp_path / "m" / "names.json").read_text())
    assert names[rows[0]["id"]] == "a copy.PNG = a.png"


def test_folder_money_is_exact_integer_formatting():
    rof = _mod("run_on_folder")
    assert rof.money_plain(-4210200, "EUR") == "-42,102.00 EUR"
    assert rof.money_plain(123456789012345, None) == "1,234,567,890,123.45 (unit unclear)"


def test_reproduce_flags_unlisted_result_file(tmp_path, monkeypatch):
    import shutil
    rp = _mod("reproduce")
    fake = tmp_path / "results"
    shutil.copytree(rp.RES / "v4_fresh", fake / "v4_fresh")
    for p in fake.rglob("*"):
        p.chmod(0o755 if p.is_dir() else 0o644)
    (fake / "v4_fresh" / "injected.jsonl").write_text("{}\n")
    monkeypatch.setattr(rp, "RES", fake)
    log = rp.Log()
    rp.integrity(log)
    bad = [c for c in log.rows if not c["ok"]]
    assert bad and "unlisted injected.jsonl" in bad[0]["detail"]


def test_dashboard_arithmetic_agrees_with_pipeline(tmp_path, monkeypatch):
    bd = _mod("build_dashboard_data")
    monkeypatch.setattr(bd, "OUT", tmp_path / "data")
    bd.main()
    b = json.loads((tmp_path / "data" / "bundle.json").read_text())
    for c in b["cases"]:
        rc, a = c["decisions"]["V1"]["reason_codes"], c["arithmetic"]["B1"] or {}
        if "MATH_MATCH" in rc:
            assert a.get("payable_check") == "pass" or (a.get("no_payable_row") and a.get("total_check") == "pass"), c["id"]
        if "MATH_MISMATCH" in rc:
            assert "fail" in (a.get("payable_check"), a.get("total_check")), c["id"]
        if "SUMMARY_MATH_CONFIRMED" in c["decisions"]["V3"]["reason_codes"]:
            assert c["arithmetic"]["A2"]["payable_check"] == "pass", c["id"]


def test_replay_no_fallback_or_label_access_during_prediction(tmp_path, monkeypatch):
    rp = _mod("reproduce")
    src = rp.RES / "v4_fresh" / rp.REPLAY["stress_fresh"]
    first = (src / "raw.jsonl").read_text().splitlines()[0]
    file = tmp_path / "one-read.jsonl"
    file.write_text(first + "\n")
    reader = rp.ReplayReader(str(file))
    manifest = rp.DATA / "stress_fresh" / "inputs.jsonl"
    original = Path.open

    def guarded(path, *args, **kwargs):
        assert path.name != "gold.jsonl"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    with pytest.raises(KeyError, match="no stored read.*B1_structured"):
        rp.predict(manifest, reader, tmp_path / "incomplete", policy=None, limit=1)
    complete = rp.ReplayReader(str(src / "raw.jsonl"))
    report = rp.predict(manifest, complete, tmp_path / "complete", policy=None, limit=1)
    assert report["reader"] == "replay" and not report["fresh"]


def test_blind_packet_contains_no_key(tmp_path):
    import csv

    _mod("blind_sample").export(tmp_path)
    pack = tmp_path / "reviewer"
    assert not (pack / "key.csv").exists()
    with (pack / "responses.csv").open() as f:
        data = list(csv.reader(f))[1:]
    assert len(data) == len(list(pack.glob("*.png"))) == 13
    assert all(not any(row[1:]) for row in data)


def test_folder_survives_one_unexpected_read(tmp_path, monkeypatch):
    """Two subtotal rows with a blank first one crash the frozen verifier. That page must become a review, not end the run."""
    from pramaan import evaluate
    rof = _mod("run_on_folder")
    calls = []

    def flaky(reader, id, *a, **k):
        calls.append(id)
        if len(calls) == 1:
            None + 1
        raise evaluate.RenderError("STOP_HERE")
    src = tmp_path / "in"
    src.mkdir()
    for n in ("012c1816ba5c", "3e940d4e338e"):
        (src / f"{n}.png").write_bytes((ROOT / f"data/built/stress_fresh/pages/{n}.png").read_bytes())
    man = rof.build_manifest(src, tmp_path / "input", "payable_now")
    monkeypatch.setattr(evaluate, "run_page", rof.one_bad_page_is_a_review(flaky))
    from pramaan.readers import get_reader
    evaluate.predict(man, get_reader("replay", publish=True, raw_path=str(ROOT / "results/v4_fresh/v4-stress_fresh/decisions_v4/raw.jsonl")), tmp_path / "d", policy=None)
    rows = [json.loads(x) for x in (tmp_path / "d/decisions_V3.jsonl").read_text().splitlines()]
    assert len(calls) == 2 and [r["status"] for r in rows] == ["review", "review"]
    assert "UNEXPECTED_READ_TypeError" in rows[0]["reason_codes"]
    with pytest.raises(RuntimeError):
        rof.one_bad_page_is_a_review(lambda *a: (_ for _ in ()).throw(RuntimeError("CUDA out of memory")))(None, "x")
