import json

import pytest

from pramaan.fields import FIELDS, checks, decide, gstin_ok, norm, words_to_minor

GOOD = dict(supplier_name="Meghna Works", supplier_gstin="27AAPFU0939F1ZV", buyer_name="Indus Mart", buyer_gstin=None, invoice_number="A/12", invoice_date="16/06/2026",
            due_date="16/07/2026", po_number="PO-9", place_of_supply="Maharashtra (27)", taxable_value="1,000.00", cgst="90.00", sgst="90.00", igst=None, round_off=None,
            invoice_total="1,180.00", amount_in_words="Rupees One Thousand One Hundred Eighty Only", advance_paid="180.00", previous_balance=None, amount_payable="1,000.00", bank_ifsc="KVXB0123456")
def reads(full=None, top=None, bottom=None): return {v: json.dumps({**GOOD, **(x or {})}) for v, x in (("full", full), ("top", top), ("bottom", bottom))}


def test_twenty_fields_all_accepted_on_a_consistent_page():
    d = decide(reads()); assert len(FIELDS) == len(d) == 20
    assert {k for k, x in d.items() if x["status"] == "accept"} == {k for k, v in GOOD.items() if v is not None}
    assert d["igst"]["status"] == "abstain" and d["igst"]["value"] is None


def test_one_changed_digit_in_every_read_is_caught_by_printed_arithmetic():
    x = {"invoice_total": "1,780.00"}; d = decide(reads(x, x, x))
    assert d["invoice_total"]["status"] == "review" and "TAX_DOES_NOT_ADD_UP" in d["invoice_total"]["reasons"]


def test_wrong_gstin_character_agreed_by_all_reads_goes_to_review():
    x = {"supplier_gstin": "27AAPFU0939F1ZW"}; assert decide(reads(x, x, x))["supplier_gstin"]["status"] == "review"


def test_disagreeing_reads_are_never_accepted():
    for k, v in GOOD.items():
        if v is not None and k != "amount_in_words": assert decide(reads(top={k: "77" if k not in ("invoice_date", "due_date") else "01/01/2020"}))[k]["status"] == "review", k


def test_optional_quality_rule_accepts_only_proved_fields_on_a_poor_page():
    d = decide(reads(), good_page=False, use=("agree", "checks", "quality")); assert d["supplier_name"]["status"] == "review" and d["supplier_gstin"]["status"] == "accept" and d["invoice_total"]["status"] == "accept"


@pytest.mark.parametrize("bad", [None, "", "{", "[]", "null", '{"invoice_total": {"a": 1}}', "I don't know", '{"cgst": true}'])
def test_damaged_replies_never_accept(bad): assert not any(x["status"] == "accept" for x in decide({"full": bad, "top": bad, "bottom": bad}).values())


@pytest.mark.parametrize("s,m", [("Rupees Two Lakh Seven Hundred Nine and Paise Fifty Only", 20070950), ("One Thousand Eight and Forty Paise Only", 100840), ("Rupees Nil", None), ("Rupees One Zillion", None), ("Zero", 0)])
def test_words(s, m): assert words_to_minor(s) == m


@pytest.mark.parametrize("s,d", [("5-Dec-2026", "2026-12-05"), ("05/12/26", "2026-12-05"), ("31/02/2026", None), ("2026-12-05", "2026-12-05"), ("12.06.2026", "2026-06-12")])
def test_dates_are_day_first(s, d): assert norm("date", s) == d


def test_gstin_and_state(): assert gstin_ok("27AAPFU0939F1ZV") and not gstin_ok("99AAPFU0939F1ZV") and norm("state", "Kerala (27)").endswith("?")
def test_checks_ignore_missing_values(): assert checks({k: None for k in FIELDS}) == ({}, {})


def test_gstin_is_taken_from_a_zoomed_read_only_when_its_check_digit_proves_it():
    slip, true = {"supplier_gstin": "27AAPFFU0939F1ZV"}, "27AAPFU0939F1ZV"
    d = decide(reads(slip))["supplier_gstin"]; assert d["status"] == "accept" and d["value"] == true and "CORRECT_IN_ZOOMED_READ" in d["reasons"]
    assert decide(reads(slip, slip, slip))["supplier_gstin"]["status"] == "review"


def test_two_different_valid_gstins_or_a_swapped_party_are_not_accepted():
    from pramaan.fields import A36
    other = next(s for c in A36 if gstin_ok(s := "29BBCDE1234F1Z" + c)); near = next(s for c in A36 if gstin_ok(s := "27AAPFU0938F1Z" + c))
    for x in (other, near): assert decide(reads(top={"supplier_gstin": x}))["supplier_gstin"]["status"] == "review"
    assert decide(reads({"buyer_gstin": GOOD["supplier_gstin"]}))["buyer_gstin"]["status"] == "review"
    both = {"buyer_gstin": other}; d = decide(reads(both, both, {"buyer_gstin": None, "supplier_gstin": other}))
    assert d["supplier_gstin"]["value"] == GOOD["supplier_gstin"] and d["buyer_gstin"]["value"] == other


def test_equal_total_and_payable_is_not_a_proof():
    from pramaan.fields import FIELDS as F
    v = dict.fromkeys(F) | {"invoice_total": 100, "amount_payable": 100}; ok, bad = checks(v); assert "amount_payable" not in ok and "amount_payable" not in bad


@pytest.mark.parametrize("r,status,minor", [((5, 5, 5, None, None), "accept", 5), ((5, 5, None, None, None), "review", None), ((5, 5, 5, 5, 6), "review", None), ((5, 5, 7, 7, 5), "accept", 5),
                                            ((None,) * 5, "abstain", None), ((0, 0, 0, None, None), "review", None), ((5, 5, 7, 7, None), "review", None)])
def test_five_readings(r, status, minor):
    from pramaan.five_reads import decide_payable
    d = decide_payable(dict(zip(("plain", "structured", "page", "bottom", "words"), r))); assert (d["status"], d["minor"]) == (status, minor)


def test_readings_fall_back_to_the_total_only_when_no_payable_is_printed():
    from pramaan.five_reads import readings
    a = readings(1, None, reads()); assert a["page"] == 100000 and a["words"] == 118000
    b = readings(1, None, reads({"amount_payable": None})); assert b["page"] == 118000
