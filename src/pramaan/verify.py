"""Deterministic verification: roles + arithmetic -> decision with explicit reason codes.

Model agreement is only a signal. A printed payable is required for acceptance; arithmetic never
manufactures a missing printed field.
"""
from __future__ import annotations

import re

from dataclasses import dataclass, field

from .money import Amount, parse_amount
from .parse import Direct, Row, Structured

ADD_TOTAL = ("subtotal", "tax", "shipping")
SETTLE_SUB = ("advance", "payment", "credit")


@dataclass
class Verdict:
    status: str
    minor: int | None
    unit: str | None
    reasons: list[str] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    candidates: list[int] = field(default_factory=list)
    features: dict = field(default_factory=dict)
    needs_reread: bool = False


def _amts(rows, role):
    out = []
    for r in rows:
        if r.role == role:
            out.append((r, parse_amount(r.amount)))
    return out


def _distinct_values(pairs):
    return sorted({a.minor for _, a in pairs if a.minor is not None})


def verify_direct(d: Direct, task: str) -> Verdict:
    """B0: the direct answer, with only parsing checks."""
    if d.kind == "unknown":
        return Verdict("abstain", None, None, ["MODEL_UNKNOWN"])
    if d.kind == "conflict":
        return Verdict("review", None, None, ["MODEL_CONFLICT"])
    a = parse_amount(d.amounts[0])
    ev = [{"page": 1, "label": "direct answer", "raw": d.amounts[0], "role": task, "region": "full_page"}]
    if a.problem:
        return Verdict("review", None, None, ["AMOUNT_" + a.problem], ev)
    return Verdict("accept", a.minor, a.unit, ["DIRECT_ANSWER"], ev,
                   features={"unit_ambiguous": a.unit_ambiguous})


def _sign_once(a: Amount) -> int:
    """Settlement rows may be printed as 30,000 or (30,000) or -30,000: subtract magnitude once."""
    assert a.minor is not None
    return abs(a.minor)


_DUE_LABEL = re.compile(r"\b(amount|balance|total)\s+(now\s+)?(due|payable|owing|to\s+pay)\b|\bbalance\s+due\b|"
                        r"\bamount\s+payable\b|\bnet\s+payable\b|\bdue\s+now\b|\bpay\s+this\s+amount\b", re.I)
_PRIOR_LABEL = re.compile(r"\b(previous|prior|brought|opening|last|carried|b/f|old)\b", re.I)


def relabel_due_rows(rows):
    """The printed label outranks the model's role tag: 'Amount Due', 'Balance Due', 'Total Due' tagged as
    invoice_total are the payable amount. Prior-period balances are never relabelled."""
    from .parse import Row as R
    out = []
    for r in rows:
        if r.role == "invoice_total" and r.label and _DUE_LABEL.search(r.label) and not _PRIOR_LABEL.search(r.label):
            out.append(R(r.label, r.amount, "payable_now"))
        else:
            out.append(r)
    return tuple(out)


def verify_structured(s: Structured, task: str, *, check_math: bool = True) -> Verdict:
    rows = relabel_due_rows(s.rows) if task == "payable_now" else s.rows
    target_role = "payable_now" if task == "payable_now" else "invoice_total"
    feats: dict = {"n_rows": len(rows), "state": s.state}
    reasons: list[str] = []
    evidence = [{"page": 1, "label": r.label, "raw": r.amount, "role": r.role, "region": "full_page"}
                for r in rows if r.role != "other"]

    if s.state in ("missing",) and not any(r.role == target_role and r.amount for r in rows):
        return Verdict("abstain", None, None, ["FIELD_MISSING"], evidence, features=feats)
    if s.state == "unreadable":
        return Verdict("review", None, None, ["FIELD_UNREADABLE"], evidence, features=feats, needs_reread=True)

    targets = _amts(rows, target_role)
    bad = [a for _, a in targets if a.problem and a.problem != "EMPTY"]
    vals = _distinct_values(targets)
    units = {a.unit for _, a in targets if a.unit}
    feats.update(n_target=len(targets), n_target_values=len(vals))
    settle = {k: _amts(rows, k) for k in ("advance", "payment", "credit", "previous_balance")}
    has_adjust = any(any(a.minor for _, a in v) for v in settle.values())
    feats["has_adjustment"] = has_adjust

    # payable task: a clean invoice total can answer only when no settlement row is visible
    if task == "payable_now" and not vals and not bad:
        totals = _distinct_values(_amts(rows, "invoice_total"))
        if has_adjust:
            return Verdict("review", None, None, ["ADJUSTMENT_WITHOUT_BALANCE"], evidence,
                           features=feats, needs_reread=True)
        if len(totals) == 1 and s.state == "present":
            vals = totals
            targets = _amts(rows, "invoice_total")
            reasons.append("TOTAL_AS_PAYABLE_NO_ADJUSTMENT")
        else:
            code = "FIELD_MISSING" if s.state != "conflict" else "STATE_CONFLICT"
            st = "abstain" if s.state != "conflict" else "review"
            return Verdict(st, None, None, [code], evidence, features=feats)

    if bad:
        return Verdict("review", None, None, ["AMOUNT_" + bad[0].problem], evidence, features=feats,
                       needs_reread=True)
    if not vals:
        return Verdict("abstain", None, None, ["FIELD_MISSING"], evidence, features=feats)
    if len(vals) > 1:
        return Verdict("review", None, None, ["DUPLICATE_CONFLICTING_TARGET"], evidence,
                       candidates=vals, features=feats, needs_reread=True)
    if s.state == "conflict":
        return Verdict("review", None, None, ["STATE_CONFLICT"], evidence, candidates=vals, features=feats)
    if len(units) > 1:
        return Verdict("review", None, None, ["MIXED_CURRENCY"], evidence, candidates=vals, features=feats)

    value = vals[0]
    unit = next(iter(units)) if units else None
    if not reasons:
        reasons.append("EXPLICIT_BALANCE" if target_role == "payable_now" else "EXPLICIT_TOTAL")
    feats["unit_ambiguous"] = any(a.unit_ambiguous for _, a in targets)
    if not check_math:
        return Verdict("accept", value, unit, reasons, evidence, features=feats)

    math = reconcile(rows, task, value)
    feats.update(math)
    if math["total_check"] == "fail" or math["payable_check"] == "fail":
        return Verdict("review", None, None, reasons + ["MATH_MISMATCH"], evidence,
                       candidates=[value], features=feats, needs_reread=True)
    if math["payable_check"] == "pass" or math["total_check"] == "pass":
        reasons.append("MATH_MATCH")
    else:
        reasons.append("MATH_UNCHECKED")
    if task == "payable_now" and has_adjust and math["payable_check"] != "pass":
        # visible adjustments but cannot tie them to the printed payable: not safe for auto-entry
        return Verdict("review", None, None, reasons + ["ADJUSTMENT_UNRECONCILED"], evidence,
                       candidates=[value], features=feats, needs_reread=True)
    return Verdict("accept", value, unit, reasons, evidence, features=feats)


def _single(rows, role):
    pairs = _amts(rows, role)
    vals = _distinct_values(pairs)
    if any(a.problem and a.problem != "EMPTY" for _, a in pairs):
        return "bad", None
    if not pairs or not vals:
        return "absent", None
    if len(vals) > 1:
        return "conflict", None
    return "ok", pairs[0][1]


def reconcile(rows: tuple[Row, ...], task: str, value: int) -> dict:
    """Two equations, each pass/fail/unknown. Repeated identical rows count once."""
    out = {"total_check": "unknown", "payable_check": "unknown"}
    st, total = _single(rows, "invoice_total")
    # Equation 1: invoice_total = subtotal + taxes + shipping - discount
    sub_st, sub = _single(rows, "subtotal")
    if st == "ok" and sub_st == "ok":
        taxes = {parse_amount(r.amount).minor for r in rows if r.role == "tax"}
        taxes.discard(None)
        tax_rows = [parse_amount(r.amount) for r in rows if r.role == "tax"]
        # distinct tax lines (CGST + SGST may be equal; count printed rows, not distinct values)
        tax_sum = sum(abs(a.minor) for a in tax_rows if a.minor is not None)
        ship = sum(abs(a.minor) for _, a in _amts(rows, "shipping") if a.minor is not None)
        disc = sum(abs(a.minor) for _, a in _amts(rows, "discount") if a.minor is not None)
        expect = sub.minor + tax_sum + ship - disc
        alt = sub.minor + ship - disc  # subtotal already tax-inclusive
        out["total_check"] = "pass" if total.minor in (expect, alt) else "fail"
        if total.minor != expect and total.minor == alt and tax_sum:
            out["total_note"] = "tax_inclusive_subtotal"
    if task == "invoice_total":
        if st == "ok" and total.minor != value:
            out["total_check"] = "fail"
        return out
    # Equation 2: payable = invoice_total + previous_balance - advance - payment - credit
    # Several rows of one role may be genuine (two advances) or a repeated summary line. Both
    # readings are tried; the check passes only if one reproduces the PRINTED payable exactly.
    if st != "ok":
        return out
    options = [0]
    for role, sign in (("advance", -1), ("payment", -1), ("credit", -1), ("previous_balance", 1)):
        pairs = _amts(rows, role)
        if any(a.problem and a.problem != "EMPTY" for _, a in pairs):
            return out
        mags = [abs(a.minor) for _, a in pairs if a.minor is not None]
        if not mags:
            continue
        sums = {sum(mags), sum(set(mags))}
        options = [o + sign * x for o in options for x in sums]
    expected = sorted({total.minor + o for o in options})
    out["payable_check"] = "pass" if value in expected else "fail"
    out["payable_expected"] = expected[0] if len(expected) == 1 else expected
    return out


def merge_reread(s: Structured, reread_rows, task: str) -> Verdict | None:
    """Use a re-read only to confirm. It can never convert a visible mismatch into accept."""
    from .parse import Row as R
    target = "payable_now" if task == "payable_now" else "invoice_total"
    keys = {"payable_now": ("payable", "balance due", "amount due", "due now", "net payable", "to pay"),
            "invoice_total": ("invoice total", "grand total", "total amount", "total invoice")}[target]
    hits = [parse_amount(v) for lbl, v in reread_rows if any(k in lbl.lower() for k in keys)]
    vals = sorted({a.minor for a in hits if a.minor is not None})
    if len(vals) != 1:
        return None
    first = verify_structured(s, task)
    if first.status == "review" and "MATH_MISMATCH" in first.reasons:
        return None
    if first.candidates and vals[0] in first.candidates and "DUPLICATE_CONFLICTING_TARGET" not in first.reasons:
        rows = tuple(r for r in s.rows if r.role != target) + (R("re-read", f"{vals[0]/100:.2f}", target),)
        v = verify_structured(Structured(rows, "present"), task)
        if v.status == "accept":
            v.reasons.append("REREAD_CONFIRMED")
            return v
    return None


_DATE_RE = re.compile(r"\b\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b"
                      r"|\b(net\s+\d+|due\s+on\s+receipt|days?)\b", re.I)


def _not_an_amount(v: str | None) -> bool:
    """Dates, payment terms and other non-money values that an audit read may list next to 'due' labels."""
    if v is None:
        return False
    return bool(_DATE_RE.search(v)) or not re.search(r"\d", v)


def merge_audit(v1: Verdict, audit_rows) -> Verdict:
    audit_rows = tuple((l, v) for l, v in audit_rows if not (_not_an_amount(v) and v and v.strip() not in ("-", "---", "—")))
    """Audit an accepted-but-unchecked value against every row the page labels as the target field.
    It can only confirm or block; it never supplies a value."""
    vals = sorted({a.minor for a in (parse_amount(v) for _, v in audit_rows if v is not None)
                   if a.minor is not None})
    unreadable = any(v is None or parse_amount(v).minor is None for _, v in audit_rows)
    if v1.minor is None:
        return Verdict("review", None, None, v1.reasons + ["AUDIT_NO_VALUE"], v1.evidence,
                       candidates=vals, features=v1.features)
    if any(x != v1.minor for x in vals):
        return Verdict("review", None, None, v1.reasons + ["AUDIT_CONFLICT"], v1.evidence,
                       candidates=sorted(set(vals) | {v1.minor}), features=v1.features)
    if "TOTAL_AS_PAYABLE_NO_ADJUSTMENT" in v1.reasons and unreadable:
        # a payable row exists but is blank/unreadable: the total must not stand in for it
        return Verdict("review", None, None, v1.reasons + ["AUDIT_BLANK_TARGET"], v1.evidence,
                       candidates=[v1.minor], features=v1.features)
    if vals == [v1.minor] and not unreadable:
        return Verdict(v1.status, v1.minor, v1.unit, v1.reasons + ["AUDIT_CONFIRMED"], v1.evidence,
                       v1.candidates, v1.features)
    return Verdict(v1.status, v1.minor, v1.unit, v1.reasons + ["AUDIT_UNRESOLVED"], v1.evidence,
                   v1.candidates, v1.features)
