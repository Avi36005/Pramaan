from pramaan.money import parse_amount
from pramaan.parse import Row, Structured
from pramaan.verify import verify_structured


def test_explicit_dollar_variants_and_iso_codes():
    assert (parse_amount("S$1,234.50").minor, parse_amount("S$1,234.50").unit) == (123450, "SGD")
    assert parse_amount("CA$ 99.00").unit == "CAD" and parse_amount("A$10.00").unit == "AUD"
    assert parse_amount("AED 5,000.25").minor == 500025


def test_decimal_comma_only_with_unit_that_uses_it():
    assert parse_amount("1.234,56 €").minor == 123456
    assert parse_amount("12,50 €").minor == 1250
    assert parse_amount("12,50").minor is None  # no unit: still ambiguous


def test_bare_dollar_stays_ambiguous():
    a = parse_amount("$10.00")
    assert a.minor == 1000 and a.unit_ambiguous


def test_due_label_outranks_role_tag():
    s = Structured((Row("Amount Due", "S$1,711.05", "invoice_total"),), "present")
    v = verify_structured(s, "payable_now")
    assert v.status == "accept" and v.minor == 171105


def test_previous_balance_label_not_relabelled():
    s = Structured((Row("Previous balance due", "500.00", "invoice_total"),), "present")
    v = verify_structured(s, "payable_now")
    assert v.minor != 50000 or "TOTAL_AS_PAYABLE_NO_ADJUSTMENT" in v.reasons
