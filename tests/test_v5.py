"""Synthetic policy stress tests. These do not exercise a model."""

import random

import pytest

from pramaan.schemas import Decision, Evidence
from pramaan.v5 import _verify, decide


def amount(n):
    return f"US${n // 100}.{n % 100:02d}"


def test_50000_synthetic_equations():
    rng = random.Random(582104)
    for _ in range(5000):
        total = rng.randint(1, 100000000)
        prior = rng.randint(1, 100000)
        target = total + prior
        base = ("Invoice total", amount(total), "invoice_total")
        due = ("Please pay", amount(target), "payable_now")
        add = ("Previous balance", amount(prior), "advance")
        valid = [base, add, due]
        assert _verify(valid, target, set()) == "USD"
        assert _verify([add, due], target, set(), audit=True) == "USD"
        for bad in [
            valid + [due],
            valid + [base],
            valid + [add],
            [base, due],
            [base, ("Advance paid", amount(prior), "advance"), due],
            [base, ("Previous balance", amount(prior + 1), "advance"), due],
            [base, ("Previous balance", "Rs. 1.00", "advance"), due],
            [base, add, ("Please pay", None, "payable_now")],
        ]:
            assert _verify(bad, target, set()) is None


def decisions(value, evidence=()):
    return {
        key: Decision(
            id="demo", task="payable_now", variant=key, status="accept", minor=value, evidence=evidence, unit="EUR"
        )
        for key in ("B0", "B1", "V3")
    }


def test_hold_negative_preserve_zero():
    assert decide(decisions(0), [])["minor"] == 0
    ds = decisions(-10)
    result = decide(ds, [])
    assert result["status"] == "review" and result["minor"] is result["unit"] is None
    assert ds["V3"].minor == -10


def test_blank_label_overrides_incorrect_role():
    blank = Evidence(label="Please pay", role="payment", raw=None)
    assert decide(decisions(200, (blank,)), [])["status"] == "review"


def test_reject_wrong_page():
    ds = decisions(100)
    ds["B0"] = ds["B0"].model_copy(update={"id": "other"})
    with pytest.raises(ValueError):
        decide(ds, [])


def test_multiple_audit_targets_block():
    rows = [("Previous balance", "US$5.00", None), ("Amount due", "US$9.00", None), ("Please pay", "US$8.00", None)]
    assert _verify(rows, 800, set(), audit=True) is None
