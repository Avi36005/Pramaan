"""Amount payable from five separate readings, for real photographed invoices.

Readings: the plain question, the structured question, the whole-page field read, the enlarged bottom read, and the amount
written in words. Accept when at least three give the same amount and the words, if readable, do not say something else.
Newer than the frozen policy v4, which it never changes. Chosen on 94 practice photos, then tested on separate ones.
"""
from __future__ import annotations

from .fields import FIELDS, norm, parse

NEED = 3


def readings(plain: int | None, structured: int | None, field_reads: dict[str, str | None]) -> dict[str, int | None]:
    v = {w: {k: norm(FIELDS[k], parse(field_reads.get(w)).get(k)) for k in ("amount_payable", "invoice_total", "amount_in_words")} for w in ("full", "bottom")}
    pick = lambda w: v[w]["amount_payable"] if v[w]["amount_payable"] is not None else v[w]["invoice_total"]
    words = v["full"]["amount_in_words"] or v["bottom"]["amount_in_words"]
    return {"plain": plain, "structured": structured, "page": pick("full"), "bottom": pick("bottom"), "words": words}


def decide_payable(r: dict[str, int | None]) -> dict:
    seen = [x for x in r.values() if x is not None]
    if not seen:
        return {"status": "abstain", "minor": None, "agree": 0, "reasons": ["NOT_FOUND"]}
    best = max(sorted(set(seen)), key=seen.count)
    n = seen.count(best)
    why = [] if n >= NEED else ["FEWER_THAN_3_READINGS_AGREE"]
    if r["words"] is not None and r["words"] != best:
        why.append("WORDS_DIFFER_FROM_FIGURES")
    if best <= 0:
        why.append("NOT_A_POSITIVE_AMOUNT")
    return {"status": "review" if why else "accept", "minor": None if why else best, "agree": n, "reasons": why or [f"{n}_READINGS_AGREE"]}
