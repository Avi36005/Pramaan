from scripts.track3.balance_study import reconcile


def test_balance_reconciliation():
    direct = {"minor": 12500, "unit": "INR", "status": "accept"}
    rows = [
        {"role": "invoice_total", "label": "Total", "raw": "Rs. 100.00"},
        {"role": "advance", "label": "Previous balance", "raw": "Rs. 25.00"},
        {"role": "payable_now", "label": "Due", "raw": "Rs. 125.00"},
    ]
    structured = dict(direct, evidence=rows)
    review = {"status": "review", "reason_codes": ["MATH_MISMATCH", "REREAD_UNRESOLVED"]}
    assert reconcile(direct, structured, review, {}) == 12500
    for row in ({"label": "Advance paid"}, {"raw": "Rs. 24.99"}, {"raw": "US$25.00"}):
        changed = [rows[0], rows[1] | row, rows[2]]
        assert reconcile(direct, dict(structured, evidence=changed), review, {}) is None
    assert reconcile(direct, dict(structured, evidence=rows + rows), review, {}) is None
    assert reconcile(direct, structured, dict(review, status="abstain"), {}) is None
    assert reconcile(direct, structured, dict(review, error="bad read"), {}) is None
    assert reconcile(direct, dict(structured, minor=100), review, {}) is None
