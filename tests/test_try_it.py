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


def test_totals_that_do_not_add_up_get_a_plain_warning(tmp_path, capsys):
    page, _ = run(tmp_path / "ok", json.dumps(GOOD)); assert "by hand" not in page.lower()
    page, _ = run(tmp_path / "bad", json.dumps({**GOOD, "taxable_value": "1.00"}))
    assert page.count("taxes and total do not add up") == 3 and "CHECK BY HAND" in capsys.readouterr().out
    assert set(try_it.CLASH) <= set(__import__("re").findall('"([A-Z_]{8,})"', (ROOT / "src/pramaan/fields.py").read_text()))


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
