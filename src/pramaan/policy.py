"""Interpretable ranked risk score + threshold calibration. A score is not a probability."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

FEATURE_WEIGHTS = {  # hand-set ranking weights, fixed before calibration (documented, not fitted)
    "math_unchecked": 0.35,
    "no_total_check": 0.10,
    "total_as_payable": 0.20,
    "b0_disagrees": 0.30,
    "b0_not_accept": 0.15,
    "unit_ambiguous": 0.10,
    "reread_used": 0.10,
    "many_rows": 0.05,
    "low_quality": 0.15,   # blur / low contrast / dark page from pixels (quality.py)
}
HARD_FAIL = {"MATH_MISMATCH", "DUPLICATE_CONFLICTING_TARGET", "ADJUSTMENT_WITHOUT_BALANCE",
             "STATE_CONFLICT", "MIXED_CURRENCY", "PROCESSING_ERROR"}


def features(verdict, b0=None, quality=None) -> dict[str, int]:
    r = set(verdict.reasons)
    f = verdict.features or {}
    b0_minor = getattr(b0, "minor", None)
    return {
        "math_unchecked": int("MATH_UNCHECKED" in r and "SUMMARY_MATH_CONFIRMED" not in r
                              and ("AUDIT_CONFIRMED" not in r or any(x.startswith("SUMMARY_") for x in r))),
        "no_total_check": int(f.get("total_check", "unknown") != "pass"),
        "total_as_payable": int("TOTAL_AS_PAYABLE_NO_ADJUSTMENT" in r),
        "b0_disagrees": int(b0 is not None and b0_minor is not None and verdict.minor is not None
                            and b0_minor != verdict.minor),
        "b0_not_accept": int(b0 is not None and getattr(b0, "status", None) != "accept"),
        "unit_ambiguous": int(bool(f.get("unit_ambiguous"))),
        "reread_used": int(bool(f.get("reread"))),
        "many_rows": int(f.get("n_rows", 0) > 14),
        "low_quality": int(bool(quality and quality.get("flags"))),
    }


def risk_score(verdict, b0=None, quality=None, weights=None) -> float:
    if verdict.status != "accept":
        return 1.0
    w = weights or FEATURE_WEIGHTS
    return sum(w.get(k, 0.0) * v for k, v in features(verdict, b0, quality).items())


@dataclass(frozen=True)
class Policy:
    threshold: float
    version: str = "policy-v1"
    target_risk: float = 0.02
    min_accepted: int = 30
    grid: tuple[float, ...] = ()
    n_calibration: int = 0
    accepted_at_threshold: int = 0
    wrong_at_threshold: int = 0
    calibration_manifest_sha256: str = ""
    feasible: bool = False
    seed: int = 0
    feature_names: tuple[str, ...] = tuple(FEATURE_WEIGHTS)
    weights: dict = field(default_factory=lambda: dict(FEATURE_WEIGHTS))
    known_gaps: tuple[str, ...] = ()

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.to_json().encode()).hexdigest()

    @classmethod
    def load(cls, path) -> Policy:
        d = json.loads(open(path, encoding="utf-8").read())
        d["grid"] = tuple(d["grid"])
        d["feature_names"] = tuple(d["feature_names"])
        d["known_gaps"] = tuple(d["known_gaps"])
        return cls(**d)


GRID = tuple(round(x * 0.05, 2) for x in range(21))
CONSERVATIVE = 0.0  # accept only zero-risk-feature items when calibration is infeasible


def calibrate(items: list[tuple[float, bool, bool]], *, target: float = 0.02, min_accepted: int = 30,
              manifest_sha256: str = "", grid=GRID, seed: int = 0) -> Policy:
    """items: (risk, accepted_by_V2, correct_if_accepted). Pick the highest-coverage threshold whose
    empirical accepted risk <= target with >= min_accepted accepts. Ties: lower review share (same
    thing as coverage here), then lower threshold (fewer borderline accepts). Infeasible ->
    conservative labelled policy. A fully abstaining policy has A=0 and can never be selected."""
    best: tuple | None = None
    for t in grid:
        acc = [(r, ok) for r, a, ok in items if a and r <= t]
        A = len(acc)
        W = sum(1 for _, ok in acc if not ok)
        if A < min_accepted or A == 0:
            continue
        if W / A > target:
            continue
        key = (A, -t)
        if best is None or key > best[0]:
            best = (key, t, A, W)
    if best is None:
        acc = [(r, ok) for r, a, ok in items if a and r <= CONSERVATIVE]
        return Policy(CONSERVATIVE, target_risk=target, min_accepted=min_accepted, grid=tuple(grid),
                      n_calibration=len(items), accepted_at_threshold=len(acc),
                      wrong_at_threshold=sum(1 for _, ok in acc if not ok),
                      calibration_manifest_sha256=manifest_sha256, feasible=False, seed=seed,
                      known_gaps=("INFEASIBLE: target not met with enough accepts; conservative policy",))
    _, t, A, W = best
    return Policy(t, target_risk=target, min_accepted=min_accepted, grid=tuple(grid),
                  n_calibration=len(items), accepted_at_threshold=A, wrong_at_threshold=W,
                  calibration_manifest_sha256=manifest_sha256, feasible=True, seed=seed,
                  known_gaps=("calibration data is synthetic",))
