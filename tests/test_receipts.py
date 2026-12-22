import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("receipt_rules", Path(__file__).parents[1] / "scripts/receipts/rules.py")
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)


def reads(direct, rows):
    table = [{"label": k, "amount": v, "role": r} for k, v, r in rows]
    return [{"prompt_id": "B0_x", "output": direct, "error": None, "truncated": False},
            {"prompt_id": "B1_x", "output": json.dumps({"rows": table, "state": "present"}), "error": None,
             "truncated": False}]


@pytest.mark.parametrize("raw,want", [("20.000", 20000), ("Rp. 39.000", 39000), (".50,000", 50000), ("70000.00", 70000),
                                      ("1.234.500,00", 1234500), ("-2,045", -2045), ("12,34", None), ("1,2345", None),
                                      ("2 35000.00", None), ("2,352,460 THB", None), ("", None), (None, None)])
def test_rupiah(raw, want):
    assert rules.rupiah(raw) == want


def test_cash_minus_change_proves_total():
    got = rules.decide(reads("45,500", [("TOTAL", "45,500", "invoice_total"), ("CASH", "50,000", "payment"),
                                        ("CHANGE", "4,500", "payment")]))
    assert (got["status"], got["value"], got["reasons"]) == ("accept", 45500, ["PAID_MINUS_CHANGE"])


def test_agreement_without_proof_is_reviewed():
    got = rules.decide(reads("62,000", [("TOTAL", "62,000", "invoice_total")]))
    assert (got["status"], got["value"], got["reasons"]) == ("review", None, ["NO_ARITHMETIC_PROOF"])


def test_cash_given_is_not_the_total():
    got = rules.decide(reads("10,000", [("Sub Total", "7,500", "subtotal"), ("Tax", "750", "tax"),
                                        ("Total Bayar", "8,250", "invoice_total"), ("Cash", "10,000", "payment")]))
    assert got["status"] == "review" and "READS_DISAGREE" in got["reasons"]


def test_wrong_total_that_both_reads_share_fails_arithmetic():
    got = rules.decide(reads("48,500", [("TOTAL", "48,500", "invoice_total"), ("CASH", "50,000", "payment"),
                                        ("CHANGE", "4,500", "payment")]))
    assert got["status"] == "review"


def test_unknown_abstains():
    assert rules.decide(reads("UNKNOWN", []))["status"] == "abstain"
