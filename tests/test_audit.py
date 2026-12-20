from pramaan.verify import Verdict, merge_audit


def _v1(minor=1000000):
    return Verdict("accept", minor, "INR", ["EXPLICIT_BALANCE", "MATH_UNCHECKED"], [], features={})


def test_audit_conflict_blocks():
    v = merge_audit(_v1(), (("Amount payable now", "10,000.00"), ("Balance due", "12,000.00")))
    assert v.status == "review" and "AUDIT_CONFLICT" in v.reasons and v.minor is None


def test_audit_confirms_same_value_repeated():
    v = merge_audit(_v1(), (("Amount payable now", "10,000.00"), ("Balance due", "₹10,000.00")))
    assert v.status == "accept" and "AUDIT_CONFIRMED" in v.reasons and v.minor == 1000000


def test_audit_unreadable_or_empty_does_not_confirm():
    assert "AUDIT_UNRESOLVED" in merge_audit(_v1(), (("Balance due", None),)).reasons
    assert "AUDIT_UNRESOLVED" in merge_audit(_v1(), ()).reasons


def test_audit_never_supplies_a_value():
    v = merge_audit(_v1(minor=None), (("Balance due", "5.00"),))
    assert v.status == "review"


def test_blank_payable_row_blocks_total_standing_in():
    v1 = Verdict("accept", 500000, "INR", ["TOTAL_AS_PAYABLE_NO_ADJUSTMENT", "MATH_MATCH"], [], features={})
    v = merge_audit(v1, (("Amount payable now", "---"),))
    assert v.status == "review" and "AUDIT_BLANK_TARGET" in v.reasons


def test_dates_and_terms_in_audit_are_ignored():
    rows = (("Due Date:", "16/10/2025"), ("Terms:", "Due on receipt"), ("Payment Due", "Aug 27, 2025"),
            ("Amount Payable:", "10,000.00"))
    v = merge_audit(_v1(), rows)
    assert v.status == "accept" and "AUDIT_CONFIRMED" in v.reasons


def test_blank_dash_still_counts_as_blank_target():
    v1 = Verdict("accept", 500000, "INR", ["TOTAL_AS_PAYABLE_NO_ADJUSTMENT", "MATH_MATCH"], [], features={})
    assert merge_audit(v1, (("Payment Due", "2025-01-31"), ("Balance due", "---"))).status == "review"
    assert merge_audit(v1, (("Payment Due", "2025-01-31"), ("Total", "5,000.00"))).status == "accept"
