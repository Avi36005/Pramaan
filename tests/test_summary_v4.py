import json
from types import SimpleNamespace as NS

from pramaan.pipeline import merge_summary
from pramaan.policy import features
from pramaan.verify import Verdict


def _v2(minor=1000000):
    return Verdict("accept", minor, "INR", ["EXPLICIT_BALANCE", "MATH_UNCHECKED", "AUDIT_CONFIRMED"], [], [], features={})


def _rs(rows, err=None):
    return NS(error=err, output=json.dumps({"rows": [{"label": l, "amount": a, "role": r} for l, a, r in rows],
                                             "state": "present"}))


def test_summary_recompute_blocks_misread_digit():
    rs = _rs([("Total", "9,500.00", "invoice_total"), ("Previous balance", "1,500.00", "previous_balance"),
              ("Balance due", "10,000.00", "payable_now")])
    v = merge_summary(_v2(1000000), rs, "payable_now")      # 9,500 + 1,500 = 11,000 != 10,000
    assert v.status == "review" and "SUMMARY_MATH_CONFLICT" in v.reasons and v.minor is None


def test_summary_recompute_confirms_and_clears_unchecked_feature():
    rs = _rs([("Total", "8,500.00", "invoice_total"), ("Previous balance", "1,500.00", "previous_balance"),
              ("Balance due", "10,000.00", "payable_now")])
    v = merge_summary(_v2(), rs, "payable_now")
    assert v.status == "accept" and "SUMMARY_MATH_CONFIRMED" in v.reasons
    assert features(v)["math_unchecked"] == 0


def test_payable_only_summary_stays_unchecked():
    v = merge_summary(_v2(), _rs([("Balance due", "10,000.00", "payable_now")]), "payable_now")
    assert v.status == "accept" and "SUMMARY_UNCHECKED" in v.reasons and features(v)["math_unchecked"] == 1


def test_summary_never_supplies_value_and_errors_do_not_confirm():
    assert "SUMMARY_ERROR" in merge_summary(_v2(), _rs([], err="timeout"), "payable_now").reasons
    v = merge_summary(_v2(), NS(error=None, output="not json"), "payable_now")
    assert any(r.startswith("SUMMARY_PARSE_") for r in v.reasons) and features(v)["math_unchecked"] == 1
