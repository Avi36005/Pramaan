"""Page -> raw reads -> decisions for every variant. Reads are shared across ablations.

B0: direct prompt. B1: structured prompt, trust model's target row. V1: B1 + roles/arithmetic.
V2: V1 + at most one targeted re-read for eligible uncertain cases. V3: V2 + frozen risk threshold.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import prompts as P
from .parse import ParseError, parse_direct, parse_reread, parse_structured
from .policy import Policy, risk_score
from .render import Page, crop_adaptive, crop_bottom_right  # noqa: F401
from .schemas import Decision, Evidence, RawRead
from .verify import Verdict, merge_audit, merge_reread, verify_direct, verify_structured


@dataclass
class PageResult:
    reads: list[RawRead]
    decisions: dict[str, Decision]


def merge_summary(v2, rs, task):
    """Confirm or block only; never supplies a value."""
    from .parse import parse_structured as _ps
    if rs.error:
        return Verdict(v2.status, v2.minor, v2.unit, v2.reasons + ["SUMMARY_ERROR"], v2.evidence, v2.candidates, v2.features)
    try:
        vs = verify_structured(_ps(rs.output), task, check_math=True)
    except ParseError as e:
        return Verdict(v2.status, v2.minor, v2.unit, v2.reasons + [f"SUMMARY_PARSE_{e}"], v2.evidence, v2.candidates, v2.features)
    if "MATH_MISMATCH" in vs.reasons or (vs.minor is not None and vs.minor != v2.minor):
        cands = sorted({c for c in [v2.minor, vs.minor, *(vs.candidates or [])] if c is not None})
        return Verdict("review", None, None, v2.reasons + ["SUMMARY_MATH_CONFLICT"], v2.evidence, cands, v2.features)
    if "MATH_MATCH" in vs.reasons and vs.minor == v2.minor:
        return Verdict(v2.status, v2.minor, v2.unit, v2.reasons + ["SUMMARY_MATH_CONFIRMED"], v2.evidence, v2.candidates, v2.features)
    return Verdict(v2.status, v2.minor, v2.unit, v2.reasons + ["SUMMARY_UNCHECKED"], v2.evidence, v2.candidates, v2.features)


def _dec(id, task, variant, v: Verdict, reader, fixture, risk=None, error=None) -> Decision:
    ev = tuple(Evidence(page=e["page"], label=e["label"] or "", raw=e["raw"], role=e.get("role"),
                        region=e.get("region", "full_page")) for e in v.evidence[:12])
    return Decision(id=id, task=task, status=v.status, minor=v.minor if v.status == "accept" else None,
                    unit=v.unit if v.status == "accept" else None, reason_codes=tuple(v.reasons),
                    evidence=ev, variant=variant, error=error, risk=risk,
                    candidates=tuple(v.candidates[:5]), reader=reader, test_fixture=fixture)


def _err(id, task, variant, code, reader, fixture) -> Decision:
    return Decision(id=id, task=task, status="review", minor=None, reason_codes=("PROCESSING_ERROR", code),
                    variant=variant, error=code, reader=reader, test_fixture=fixture)


def run_page(reader, id: str, task: str, page: Page, policy: Policy | None = None,
             variants=("B0", "B1", "V1", "V2", "V3")) -> PageResult:
    fixture = not reader.publishable or reader.kind == "fixture"
    rk = reader.kind
    reads: list[RawRead] = []
    out: dict[str, Decision] = {}
    rd = dict(id=id, png=page.png, page_sha256=page.pixel_sha256)

    if "B0" in variants:
        r0 = reader.read(**rd, prompt=P.b0(task))
        reads.append(r0)
        if r0.error:
            out["B0"] = _err(id, task, "B0", r0.error.split(":")[0], rk, fixture)
        else:
            try:
                out["B0"] = _dec(id, task, "B0", verify_direct(parse_direct(r0.output), task), rk, fixture)
            except ParseError as e:
                out["B0"] = _err(id, task, "B0", f"PARSE_{e}", rk, fixture)

    need_struct = [v for v in variants if v != "B0"]
    if not need_struct:
        return PageResult(reads, out)
    r1 = reader.read(**rd, prompt=P.b1(task))
    reads.append(r1)
    if r1.error:
        for v in need_struct:
            out[v] = _err(id, task, v, r1.error.split(":")[0], rk, fixture)
        return PageResult(reads, out)
    try:
        s = parse_structured(r1.output)
    except ParseError as e:
        for v in need_struct:
            out[v] = _err(id, task, v, f"PARSE_{e}", rk, fixture)
        return PageResult(reads, out)

    b1 = verify_structured(s, task, check_math=False)
    out["B1"] = _dec(id, task, "B1", b1, rk, fixture)
    v1 = verify_structured(s, task, check_math=True)
    out["V1"] = _dec(id, task, "V1", v1, rk, fixture)

    v2 = v1
    if v1.needs_reread and ("V2" in variants or "V3" in variants):
        crop_png, box = crop_adaptive(page)
        r2 = reader.read(id=id, png=crop_png, page_sha256=page.pixel_sha256, prompt=P.reread(), crop=box)
        reads.append(r2)
        if not r2.error:
            try:
                merged = merge_reread(s, parse_reread(r2.output), task)
                if merged is not None:
                    v2 = merged
                    v2.evidence.append({"page": 1, "label": "re-read crop", "raw": None, "role": None,
                                        "region": f"crop:{box[0]},{box[1]},{box[2]},{box[3]}"})
                else:
                    v2 = Verdict(v1.status, v1.minor, v1.unit, v1.reasons + ["REREAD_UNRESOLVED"],
                                 v1.evidence, v1.candidates, v1.features)
            except ParseError as e:
                v2 = Verdict(v1.status, v1.minor, v1.unit, v1.reasons + [f"REREAD_PARSE_{e}"],
                             v1.evidence, v1.candidates, v1.features)
        else:
            v2 = Verdict(v1.status, v1.minor, v1.unit, v1.reasons + ["REREAD_ERROR"], v1.evidence,
                         v1.candidates, v1.features)
        v2.features = {**v1.features, "reread": True}
    elif (v1.status == "accept" and ("MATH_UNCHECKED" in v1.reasons or "TOTAL_AS_PAYABLE_NO_ADJUSTMENT" in v1.reasons)
          and ("V2" in variants or "V3" in variants)):
        # nothing on the page tied the value to other rows: audit every row that can carry this field
        ra = reader.read(**rd, prompt=P.audit(task))
        reads.append(ra)
        if ra.error:
            v2 = Verdict(v1.status, v1.minor, v1.unit, v1.reasons + ["AUDIT_ERROR"], v1.evidence,
                         v1.candidates, v1.features)
        else:
            try:
                v2 = merge_audit(v1, parse_reread(ra.output))
            except ParseError as e:
                v2 = Verdict(v1.status, v1.minor, v1.unit, v1.reasons + [f"AUDIT_PARSE_{e}"], v1.evidence,
                             v1.candidates, v1.features)
        if (task == "payable_now" and v2.status == "accept" and "MATH_UNCHECKED" in v1.reasons):
            # v4: the audit is the same model on the same pixels, so a payable-only confirmation is correlated.
            # Read the whole summary block and recompute the payable from the total and its adjustments.
            rs = reader.read(**rd, prompt=P.summary(task))
            reads.append(rs)
            v2 = merge_summary(v2, rs, task)
        v2.features = {**v1.features, "audit": True}
    out["V2"] = _dec(id, task, "V2", v2, rk, fixture)

    if "V3" in variants:
        from .quality import assess
        q = assess(page.png)  # pixel-only quality signals; no extra model call
        risk = risk_score(v2, b0=out.get("B0"), quality=q)
        if policy is None:
            v3 = Verdict("review", None, None, v2.reasons + ["NO_FROZEN_POLICY"], v2.evidence, v2.candidates)
        elif v2.status == "accept" and risk > policy.threshold:
            v3 = Verdict("review", None, None, v2.reasons + ["RISK_ABOVE_THRESHOLD"], v2.evidence,
                         [v2.minor] if v2.minor is not None else [])
        else:
            v3 = v2
        out["V3"] = _dec(id, task, "V3", v3, rk, fixture, risk=round(risk, 4))
    return PageResult(reads, {k: v for k, v in out.items() if k in variants})
