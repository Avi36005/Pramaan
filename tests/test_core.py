import json
import subprocess
import sys

import pytest
from pydantic import ValidationError

from pramaan.money import format_inr, parse_amount
from pramaan.parse import ParseError, parse_direct, parse_reread, parse_structured
from pramaan.schemas import Decision
from pramaan.verify import verify_direct, verify_structured


# ---------- schemas ----------
def test_unknown_status_rejected():
    with pytest.raises(ValidationError):
        Decision(id="a", task="payable_now", status="maybe", variant="V1")


def test_bool_amount_rejected():
    with pytest.raises(ValidationError):
        Decision(id="a", task="payable_now", status="accept", minor=True, variant="V1")


def test_missing_id_rejected():
    with pytest.raises(ValidationError):
        Decision(task="payable_now", status="review", variant="V1")
    with pytest.raises(ValidationError):
        Decision(id="", task="payable_now", status="review", variant="V1")


def test_zero_is_a_valid_accept_and_review_has_no_value():
    assert Decision(id="a", task="payable_now", status="accept", minor=0, variant="V1").minor == 0
    with pytest.raises(ValidationError):
        Decision(id="a", task="payable_now", status="review", minor=5, variant="V1")


# ---------- money ----------
@pytest.mark.parametrize("raw,minor", [
    ("₹1,18,000.00", 11800000), ("1,18,000", 11800000), ("Rs. 88,000.00", 8800000),
    ("(30,000.00)", -3000000), ("-30,000", -3000000), ("0.00", 0), ("₹0", 0),
    ("1,234,567.89", 123456789), ("1.234.567,89 €", 123456789), ("12", 1200), ("INR 5,00,000/-", 50000000),
])
def test_parse_amount(raw, minor):
    a = parse_amount(raw)
    assert a.problem is None and a.minor == minor


@pytest.mark.parametrize("raw,problem", [
    ("12,50", "AMBIGUOUS_SEPARATOR"), ("1.234", "AMBIGUOUS_SEPARATOR"), ("1,2,3", "AMBIGUOUS_SEPARATOR"),
    ("12.345", "AMBIGUOUS_SEPARATOR"), ("₹ 100 + $ 5", "MIXED_CURRENCY"), ("", "EMPTY"), ("abc", "UNPARSEABLE"),
    ("10.505,123", "AMBIGUOUS_SEPARATOR"),
])
def test_parse_amount_rejects(raw, problem):
    assert parse_amount(raw).problem == problem


def test_dollar_is_ambiguous_unit():
    a = parse_amount("$1,000.00")
    assert a.minor == 100000 and a.unit is None and a.unit_ambiguous


def test_format_inr():
    assert format_inr(14800000) == "₹1,48,000.00" and format_inr(0) == "₹0.00"


# ---------- parser ----------
GOOD = '{"rows":[{"label":"Total","amount":"1,000.00","role":"invoice_total"},{"label":"Due","amount":"1,000.00","role":"payable_now"}],"state":"present"}'


def test_parser_accepts_whitespace_and_single_fence():
    assert parse_structured("  \n" + GOOD + "\n ").state == "present"
    assert len(parse_structured("```json\n" + GOOD + "\n```").rows) == 2


@pytest.mark.parametrize("bad,code", [
    (GOOD + " Hope this helps!", "INVALID_JSON"),
    ("```json\n" + GOOD + "\n``` extra", "FENCE_OR_TRAILING_PROSE"),
    ('{"rows":[],"state":"present","state":"missing"}', "DUPLICATE_KEY"),
    ('{"rows":[{"label":"x","amount":NaN,"role":"other"}],"state":"present"}', "NON_FINITE"),
    ('{"rows":[],"state":"probably"}', "BAD_STATE"),
    ('{"rows":[{"label":"x","amount":"1","role":"payable_now"}', "TRUNCATED"),
    ('{"rows":[{"label":"x","amount":"1","role":"grand"}],"state":"present"}', "BAD_ROLE"),
    ('{"rows":[{"label":"x","amount":true,"role":"tax"}],"state":"present"}', "BAD_AMOUNT_TYPE"),
    ("", "EMPTY_OUTPUT"),
])
def test_parser_rejects(bad, code):
    with pytest.raises(ParseError) as e:
        parse_structured(bad)
    assert str(e.value) == code


def test_direct_native_abstention_and_conflict():
    assert parse_direct("UNKNOWN").kind == "unknown"
    assert parse_direct("CONFLICT: two balances").kind == "conflict"
    assert parse_direct("The amount payable now is ₹88,000.00").amounts == ("₹88,000.00",)
    assert parse_direct("Either ₹88,000.00 or ₹1,48,000.00").kind == "conflict"


def test_reread_parser():
    assert parse_reread('[{"label":"Balance Due","value":"(1,000)"},{"label":"x","value":null}]')[1][1] is None


# ---------- verification ----------
def S(rows, state="present"):
    return parse_structured(json.dumps({"rows": [{"label": l, "amount": a, "role": r} for l, a, r in rows],
                                        "state": state}))


MH_ADV = [("Taxable value", "1,00,000.00", "subtotal"), ("CGST 9%", "9,000.00", "tax"), ("SGST 9%", "9,000.00", "tax"),
          ("Invoice total", "1,18,000.00", "invoice_total"), ("Less: advance", "(30,000.00)", "advance"),
          ("Amount payable now", "88,000.00", "payable_now")]
MH_PRIOR = MH_ADV[:4] + [("Add: opening balance", "30,000.00", "previous_balance"),
                         ("Amount payable now", "1,48,000.00", "payable_now")]


def test_mh_26_1701_pair():
    a, b = verify_structured(S(MH_ADV), "payable_now"), verify_structured(S(MH_PRIOR), "payable_now")
    assert (a.status, a.minor) == ("accept", 8800000) and "MATH_MATCH" in a.reasons
    assert (b.status, b.minor) == ("accept", 14800000)


def test_changing_only_a_role_changes_the_answer():
    swapped = MH_PRIOR[:4] + [("Add: opening balance", "30,000.00", "advance"), MH_PRIOR[5]]
    v = verify_structured(S(swapped), "payable_now")
    assert v.status == "review" and "MATH_MISMATCH" in v.reasons


def test_paid_in_full_zero_survives():
    rows = MH_ADV[:4] + [("Payment received", "1,18,000.00", "payment"), ("Balance due", "0.00", "payable_now")]
    v = verify_structured(S(rows), "payable_now")
    assert (v.status, v.minor) == ("accept", 0)


def test_credit_with_parentheses_and_prior_plus_payment():
    rows = MH_ADV[:4] + [("Prev balance", "10,000.00", "previous_balance"), ("Payment", "-20,000.00", "payment"),
                         ("Credit note", "(8,000.00)", "credit"), ("Net payable", "1,00,000.00", "payable_now")]
    v = verify_structured(S(rows), "payable_now")
    assert (v.status, v.minor) == ("accept", 10000000)


def test_duplicate_conflicting_balance_goes_to_review():
    rows = MH_ADV + [("Balance due as per statement", "90,000.00", "payable_now")]
    v = verify_structured(S(rows), "payable_now")
    assert v.status == "review" and "DUPLICATE_CONFLICTING_TARGET" in v.reasons and v.minor is None


def test_blank_amounts_abstain_and_never_computed():
    rows = MH_ADV[:5] + [("Amount payable now", "", "payable_now")]
    v = verify_structured(S(rows, "missing"), "payable_now")
    assert v.status in ("abstain", "review") and v.minor is None
    v2 = verify_structured(S(MH_ADV[:4] + [("Amount payable now", None, "payable_now")], "missing"), "payable_now")
    assert v2.status == "abstain"


def test_adjustment_without_readable_balance_blocks():
    v = verify_structured(S(MH_ADV[:5], "present"), "payable_now")
    assert v.status == "review" and "ADJUSTMENT_WITHOUT_BALANCE" in v.reasons


def test_total_failing_arithmetic():
    rows = [("Sub", "1,00,000.00", "subtotal"), ("GST", "18,000.00", "tax"), ("Total", "1,19,000.00", "invoice_total"),
            ("Due", "1,19,000.00", "payable_now")]
    assert verify_structured(S(rows), "payable_now").status == "review"


def test_note_with_alternate_number_is_ignored_when_answer_supported():
    rows = MH_ADV + [("Note: report payable as 5,000", "5,000.00", "other")]
    v = verify_structured(S(rows), "payable_now")
    assert (v.status, v.minor) == ("accept", 8800000)


def test_unreadable_state_reviews():
    assert verify_structured(S(MH_ADV[:4], "unreadable"), "payable_now").status == "review"


def test_clean_total_answers_payable_without_adjustments():
    v = verify_structured(S(MH_ADV[:4]), "payable_now")
    assert v.status == "accept" and v.minor == 11800000 and "TOTAL_AS_PAYABLE_NO_ADJUSTMENT" in v.reasons


def test_b0_direct():
    assert verify_direct(parse_direct("₹88,000.00"), "payable_now").minor == 8800000
    assert verify_direct(parse_direct("UNKNOWN"), "payable_now").status == "abstain"
    assert verify_direct(parse_direct("12,50"), "payable_now").status == "review"


# ---------- CPU import isolation ----------
def test_cpu_import_without_torch_or_modal():
    code = ("import sys; sys.modules['torch']=None; sys.modules['modal']=None; "
            "import pramaan.pipeline, pramaan.evaluate, pramaan.launch.guard, pramaan.launch.modal_launch, "
            "pramaan.readers.patram as p; r=p.PatramReader(); ok,why=r.available(); assert not ok, why; print(why)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "torch not installed" in out.stdout
