"""Candidate payable-only policy. Uses the v4 reads without changing their ordering."""

from .money import parse_amount
from .parse import ParseError, parse_reread, parse_structured
from .schemas import Decision

PRIOR = {
    "previous balance",
    "balance carried forward",
    "opening balance b/f",
    "add: balance brought forward",
    "balance brought forward",
    "opening balance",
    "prior unpaid balance",
}
DEPOSIT = {"advance paid", "advance payment", "deposit received", "less deposit paid"}
DUE = {
    "total due now",
    "balance due",
    "please pay",
    "amount payable",
    "amount payable now",
    "net amount payable",
    "total amount due",
    "amount due",
    "net payable",
}


def _verify(rows, target, units, audit=False):
    """Match every settlement label and require a unique printed payable."""
    seen = {}
    for label, raw, role in rows:
        label = " ".join(label.casefold().split())
        if label in PRIOR:
            key = "prior"
        elif label in DEPOSIT:
            key = "deposit"
        elif label in DUE:
            key = "due"
        elif not audit and role == "invoice_total":
            key = "total"
        elif not audit and role in ("subtotal", "tax"):
            continue
        else:
            return None
        a = parse_amount(raw)
        if key in seen or a.problem or a.minor is None or not a.unit or a.unit_ambiguous:
            return None
        units.add(a.unit)
        if len(units) != 1 or (a.minor <= 0 and key != "deposit"):
            return None
        seen[key] = a.minor
    if seen.get("due") != target or "prior" not in seen:
        return None
    if not audit and seen.get("total", 0) + seen["prior"] - abs(seen.get("deposit", 0)) != target:
        return None
    if not audit and "total" not in seen:
        return None
    return next(iter(units))


def decide(decisions, reads):
    """Return a distinct candidate row. No paths, gold, family or split available."""
    final = decisions["V3"]
    direct, structured = decisions["B0"], decisions["B1"]
    if any(d.id != final.id or d.task != "payable_now" or d.variant != key for key, d in decisions.items()) or any(
        r.id != final.id for r in reads
    ):
        raise ValueError("inconsistent page or task")
    reasons = set(final.reason_codes)
    action, value, unit = final.status, final.minor, final.unit
    reason = None
    if action == "accept":
        if value < 0:
            action, reason = "review", "NEGATIVE_PAYABLE_CHECK"
        elif any(
            (e.role == "payable_now" or e.label.strip().casefold() in DUE) and not (e.raw or "").strip()
            for e in final.evidence
        ):
            action, reason = "review", "BLANK_PRINTED_PAYABLE"
        if reason:
            value, unit = None, None
    elif (
        action == "review"
        and not final.error
        and direct.status == structured.status == "accept"
        and direct.minor == structured.minor
        and direct.minor > 0
        and not any(r.error or r.truncated for r in reads)
    ):
        target = direct.minor
        units = {d.unit for d in (direct, structured) if d.unit}
        rows = []
        audit = False
        try:
            if reasons == {"EXPLICIT_BALANCE", "MATH_UNCHECKED", "AUDIT_CONFLICT"}:
                audit = True
                matches = [r for r in reads if r.prompt_id.startswith("A1_")]
                if len(matches) == 1:
                    rows = [(k, v, None) for k, v in parse_reread(matches[0].output)]
            elif reasons == {"EXPLICIT_BALANCE", "MATH_UNCHECKED", "AUDIT_CONFIRMED", "SUMMARY_MATH_CONFLICT"}:
                matches = [r for r in reads if r.prompt_id.startswith("A2_")]
                if len(matches) == 1:
                    summary = parse_structured(matches[0].output)
                    if summary.state == "present":
                        rows = [(r.label, r.amount, r.role) for r in summary.rows]
            elif reasons == {"EXPLICIT_BALANCE", "MATH_MISMATCH", "REREAD_UNRESOLVED"}:
                rows = [(e.label, e.raw, e.role) for e in structured.evidence]
        except (ParseError, TypeError):
            rows = []
        verified = _verify(rows, target, units, audit)
        if verified:
            action, value, unit = "accept", target, verified
            reason = "PRIOR_LABEL_AGREEMENT" if audit else "PRIOR_BALANCE_RECONCILED"
    update = {"status": action, "minor": value, "unit": unit}
    if reason:
        update.update(reason_codes=(*final.reason_codes, reason), risk=None)
    result = Decision.model_validate({**final.model_dump(), **update})
    return {**result.model_dump(mode="json"), "variant": "v5"}
