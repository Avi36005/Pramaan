"""The second scorer must agree with the published reports, and must notice when a decision is changed."""
import ast
import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit/recompute.py"
spec = importlib.util.spec_from_file_location("recompute", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.fixture(scope="module")
def report():
    return audit.build()


def test_no_project_code_is_imported():
    names = set()
    for node in ast.walk(ast.parse(SCRIPT.read_text())):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module.split(".")[0])
    assert names <= {"argparse", "json", "math", "random", "re", "statistics", "sys", "collections", "pathlib"}


def test_matches_published_reports_and_saved_copy(report):
    assert report["comparison"]["mismatches"] == []
    assert json.loads((ROOT / "results/evaluation_audit/report.json").read_text()) == report


@pytest.mark.parametrize("pop,stage,want", [
    ("indian", "direct", (279, 37, 6, 15)), ("indian", "v4", (236, 0, 43, 21)),
    ("international", "direct", (145, 29, 24, 11)), ("international", "v4", (112, 1, 48, 20)),
    ("combined", "direct", (424, 66, 30, 26)), ("combined", "v4", (348, 1, 91, 41))])
def test_headline_counts(report, pop, stage, want):
    x = report["populations"][pop]["stages"][stage]
    assert (x["accepted"], x["wrong"], x["review"], x["abstain"]) == want


def test_fate_of_the_66_wrong_accepts(report):
    x = report["populations"]["combined"]["plain_patram_wrong_accepts_in_v4"]
    got = [x[k]["count"] for k in ("corrected", "sent_for_review", "abstained", "still_wrong", "new_wrong_accepts")]
    assert x["plain_patram_wrong_accepts"] == 66 and got == [4, 49, 13, 0, 1]


def test_receipts_and_planted_notes(report):
    r, n = report["receipts"], report["planted_notes"]
    assert [r["plain"]["accepted"], r["plain"]["wrong"], r["pramaan"]["accepted"], r["pramaan"]["wrong"]] == [92, 4, 69, 0]
    assert len(r["unusable"]) == 5 and r["exact_p"] == 0.125
    assert [n["simple"]["v4"]["correct"], n["simple"]["v4"]["wrong"], n["harder"]["v4"]["planted"]] == [35, 0, 4]


def test_changed_result_is_reported(report):
    altered = copy.deepcopy(report)
    altered["populations"]["indian"]["stages"]["v4"]["wrong"] += 1
    assert audit.compare(altered, ROOT)["mismatches"]


def test_exact_and_wilson_formulas():
    assert audit.exact_p(6, 0) == 0.03125
    lo, hi = audit.wilson(0, 100)
    assert lo == 0 and hi == pytest.approx(0.0370, abs=1e-4)


@pytest.mark.parametrize("text,want", [("Rs. 1,63,488.64", 16348864), ("84 616,88 €", 8461688), ("-£818.00", -81800),
                                       ("0,00 €", 0), ("UNKNOWN", None)])
def test_amount(text, want):
    assert audit.amount(text) == want
