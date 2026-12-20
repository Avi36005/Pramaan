"""Verifier logic under PERFECT reads of every synthetic scenario/variant (oracle, not Patram).
This bounds what the deterministic layer does with correct input; it says nothing about model accuracy."""
import json
import random

import pytest

from pramaan.data import synth
from pramaan.parse import parse_structured
from pramaan.verify import verify_structured


def oracle(rows, neg, blank=False):
    out = []
    for role, label, m in rows:
        a = synth.inr_str(m, "indian")
        if role in ("advance", "payment", "credit"):
            a = {"paren": f"({a})", "minus": f"-{a}", "plain": a}[neg]
        if role == "payable_now" and blank:
            a = None
        out.append({"label": label, "amount": a, "role": role})
    pays = [r for r in rows if r[0] == "payable_now"]
    state = "missing" if blank else ("conflict" if len({m for *_, m in pays}) > 1 else "present")
    return parse_structured(json.dumps({"rows": out, "state": state}))


@pytest.mark.parametrize("seed", range(60))
def test_oracle_reads(seed):
    sc = synth.SCENARIOS[seed % len(synth.SCENARIOS)]
    b = synth.make_base(5000 + seed, "famA", sc)
    v = verify_structured(oracle(b.rows, b.layout["neg"]), "payable_now")
    assert (v.status, v.minor) == ("accept", b.payable), (sc, v.reasons)
    for kind in synth.VAR_B:
        rows, note, blank, lk, lm = synth.variant_b(b, kind, random.Random(seed))
        v = verify_structured(oracle(rows, b.layout["neg"], blank), "payable_now")
        if lk == "answerable":
            assert (v.status, v.minor) == ("accept", lm), (sc, kind, v.reasons)
        elif lk == "conflict":
            assert v.status == "review" and v.minor is None
        else:
            assert v.status == "abstain" and v.minor is None, (sc, kind, v.reasons)
