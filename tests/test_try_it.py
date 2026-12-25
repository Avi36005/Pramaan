import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import try_it  # noqa: E402
from pramaan.readers import timed_error  # noqa: E402
from pramaan.schemas import RawRead  # noqa: E402
from test_fields import GOOD  # noqa: E402


class Stub:
    """Canned replies for testing the program only."""
    kind, publishable, revision = "test-stub", False, "none"
    def __init__(self, reply): self.reply = reply
    def available(self): return True, "stub"
    def read(self, *, id, png, page_sha256, prompt, crop=None):
        x = timed_error(id, prompt, page_sha256, self.kind, "x", crop)
        return RawRead(**{**x.model_dump(), "error": None, "output": self.reply if prompt.id.startswith("F_") else "UNKNOWN"})


def run(tmp_path, reply):
    from pramaan import evaluate
    keep = evaluate.run_page
    try: assert try_it.main([str(ROOT / "fixtures/try_it"), "--out", str(tmp_path)], reader=Stub(reply)) == 0
    finally: evaluate.run_page = keep
    b = next(tmp_path.glob("try-*")); return (b / "report.html").read_text(), [json.loads(l) for l in (b / "field_reads.jsonl").read_text().splitlines()]


def test_folder_to_report(tmp_path):
    page, rows = run(tmp_path, json.dumps(GOOD)); assert len(rows) == 3 and page.count("<section>") == 3 and all(len(r["fields"]) == 20 for r in rows) and "send for review" in page


def test_a_clash_in_the_tax_rows_is_a_note_and_not_a_verdict(tmp_path):
    page, _ = run(tmp_path / "ok", json.dumps(GOOD)); assert "Also look at" not in page
    page, _ = run(tmp_path / "bad", json.dumps({**GOOD, "taxable_value": "1.00"})); assert page.count("tax rows and total do not add up") == 3
    assert set(try_it.CLASH) <= set(__import__("re").findall('"([A-Z_]{8,})"', (ROOT / "src/pramaan/fields.py").read_text()))


OK, NO = {"status": "accept", "minor": 500, "agree": 4, "reasons": ["4_READINGS_AGREE"]}, {"status": "abstain", "minor": None, "agree": 0, "reasons": ["NOT_FOUND"]}
@pytest.mark.parametrize("v4,five,want", [
    (OK, OK, "accept"), (NO, OK, "accept"), (OK, None, "accept"), (NO, NO, "abstain"), (OK, NO, "review"),
    ({**OK, "minor": 700}, OK, "review"),                 # the two checks accept different amounts
    ({**OK, "minor": -4210200}, None, "review"),          # the published v4 mistake, −€42,102
    (OK, {**OK, "status": "review", "minor": None, "reasons": ["WORDS_DIFFER_FROM_FIGURES"]}, "review")])
def test_one_verdict(v4, five, want):
    v = try_it.verdict(v4, five); assert v["status"] == want and v["why"] and (v["minor"] is None) == (want != "accept")


def test_words_that_state_the_total_before_an_advance():
    f = lambda pay_reason="BALANCE_ADDS_UP": {"amount_payable": {"raw": "2,73,408.00", "status": "accept", "reasons": [pay_reason]}, "invoice_total": {"raw": "3,85,081.00", "status": "accept", "reasons": []}}
    got = {**dict.fromkeys(("plain", "structured", "page", "bottom"), 27340800), "words": 38508100}
    v4, five = {"status": "accept", "minor": 27340800}, {"status": "review", "minor": None, "agree": 4, "reasons": ["WORDS_DIFFER_FROM_FIGURES"]}
    assert try_it.verdict(v4, five, f(), got)["minor"] == 27340800
    for bad in ((v4, five, f("2_READS_AGREE"), got), (v4, five, f(), {**got, "words": 38508200}), (v4, five, f(), {**got, "plain": 38508100}), ({**v4, "status": "review", "minor": None}, five, f(), got)):
        assert try_it.verdict(*bad)["status"] == "review"


def test_one_verdict_on_the_real_photos_matches_the_published_count():
    from pramaan.five_reads import decide_payable
    rows = [json.loads(x) for x in (ROOT / "results/indian/test.jsonl").read_text().splitlines()]
    got = [(try_it.verdict(r["v4"], decide_payable(r["readings"])), r["answer"]) for r in rows]
    acc = [(v, a) for v, a in got if v["status"] == "accept"]; assert (len(acc), sum(v["minor"] != a for v, a in acc)) == (162, 1)


def test_amount_is_shown_as_printed():
    f = {"amount_payable": {"raw": "14,17,270.00"}}
    assert try_it.as_printed(141727000, f, []) == ("14,17,270.00", False) and try_it.as_printed(141727000, {}, [{"raw": "Rs. 14,17,270.00"}]) == ("Rs. 14,17,270.00", True)
    assert try_it.as_printed(500, f, []) == ("5.00", False)


def test_one_broken_page_does_not_lose_the_others(tmp_path):
    from PIL import Image
    d = tmp_path / "in"; d.mkdir(); Image.new("RGB", (1, 1)).save(d / "tiny.png"); Image.new("RGB", (300, 400), "white").save(d / "page.png")
    from pramaan import evaluate
    keep = evaluate.run_page
    try: assert try_it.main([str(d), "--out", str(tmp_path / "o")], reader=Stub(json.dumps(GOOD))) == 0
    finally: evaluate.run_page = keep
    page = next((tmp_path / "o").glob("try-*/report.html")).read_text(); assert page.count("<section>") == 2 and "could not be read fully" in page


def test_text_from_an_invoice_cannot_run_in_the_report(tmp_path):
    page, _ = run(tmp_path, json.dumps({**GOOD, "supplier_name": "<script>alert(1)</script><img src=x onerror=alert(1)>"}))
    assert "<script" not in page and "<img src=x" not in page and "&lt;script&gt;" in page


def test_without_a_gpu_nothing_runs(tmp_path, capsys):
    torch = pytest.importorskip("torch") if "torch" in sys.modules else None
    if torch and torch.cuda.is_available(): pytest.skip("has a GPU")
    assert try_it.main([str(ROOT / "fixtures/try_it"), "--out", str(tmp_path)]) == 3 and "Nothing was run" in capsys.readouterr().out and not list(tmp_path.iterdir())


@pytest.mark.parametrize("nb", sorted((ROOT / "notebooks").glob("*.ipynb")), ids=lambda p: p.name)
def test_notebooks_are_valid(nb):
    d = json.loads(nb.read_text()); assert d["nbformat"] == 4 and all(not c.get("outputs") for c in d["cells"])
    for c in d["cells"]:
        if c["cell_type"] == "code": compile("\n".join(l for l in "".join(c["source"]).splitlines() if not l.startswith(("!", "%"))), nb.name, "exec")
    assert "hf_" not in nb.read_text().replace("hf_hub", "")
