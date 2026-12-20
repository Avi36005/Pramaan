"""The single gate for every billable path (CPU prep, image build, GPU inference).

Design: callers can never pass a trusted "approved" boolean. Approval is a file signed by an
owner-held HMAC key that is bound to the exact plan hash. Identity evidence, credits and spend
facts are supplied by a separate Evidence provider; anything unknown blocks. Every denial happens
before any provider object is touched, so billable call count stays zero.

LIMITS (honest): this cannot enforce a provider bill, stop another user of the workspace, or
prove facts the owner typed incorrectly. It narrows mistakes; Modal's spend limit is the backstop.
"""
from __future__ import annotations

import fcntl
import hashlib
import hmac
import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Protocol

CENT = 1
PROJECT_CAP = 2300          # USD 23: owner cap set 2026-12-19 (was 48)
RESERVE = 1200              # USD 12 protected, never usable
PILOT_CAP = 200             # USD 2 cumulative pilot
EVIDENCE_TTL = 300          # seconds
MARGIN_PCT = 30
ALLOWED_GPU = "L4"
FORBIDDEN_PROFILES = {"acct1", "acct3", "default", ""}   # Kaggle-project aliases & ambient defaults
FORBIDDEN_RESOURCES = {"ntl-train", "ntl", "glmq4"}
APPROVED_RESOURCES = {"pramaan-patram-pilot", "pramaan-weights-v1", "pramaan-hf-read."}
STAGE_CAPS = {"pilot": 200, "prompt_dev": 600, "calibration": 800, "frozen_eval": 1600,
              "rerun": 900, "demo": 400, "troubleshoot": 300}
AMBIENT_VARS = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET", "MODAL_PROFILE", "MODAL_ENVIRONMENT",
                "MODAL_CONFIG_PATH", "MODAL_SERVER_URL", "MODAL_IDENTITY_TOKEN", "MODAL_WORKSPACE",
                "MODAL_OIDC_TOKEN")
PLACEHOLDERS = {"", "default", "unknown", "unset", "auto", "*", "tbd", "none", "null"}


class Blocked(RuntimeError):
    def __init__(self, reasons):
        self.reasons = tuple(reasons)
        super().__init__("BLOCKED: " + ", ".join(self.reasons))


def _named(x) -> bool:
    return isinstance(x, str) and x == x.strip() and x.lower() not in PLACEHOLDERS


@dataclass(frozen=True)
class Plan:
    """Everything the owner approves. Its canonical hash is what the approval signs."""
    run_id: str
    stage: str
    profile: str
    workspace: str
    environment: str
    resources: tuple[str, ...]
    gpu: str
    max_pages: int
    max_model_calls: int
    max_containers: int
    retries: int
    timeout_s: int
    max_cost_cents: int          # upper bound incl. startup, idle, prep, >=30% margin
    code_sha256: str
    model_revision: str
    manifest_sha256: str
    command: str
    expires_utc: int
    shards: tuple[str, ...] = ("s0",)

    def canonical(self) -> bytes:
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":")).encode()

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.canonical()).hexdigest()


@dataclass(frozen=True)
class Evidence:
    """Facts observed independently at check time (cents). None = unknown = block."""
    checked_utc: int
    profile: str | None
    workspace: str | None
    environment: str | None
    credits_left: int | None
    credits_expire_utc: int | None
    net_spend_limit: int | None      # must be exactly 0
    usage_headroom: int | None
    other_commitments: int | None
    pending_project: int | None      # unposted project charges
    existing_resources: dict = field(default_factory=dict)  # name -> "ours"|"unknown"


class EvidenceProvider(Protocol):
    def collect(self) -> Evidence: ...


def sign(plan_sha: str, key: bytes) -> str:
    return hmac.new(key, plan_sha.encode(), hashlib.sha256).hexdigest()


def ambient_overrides(env: dict | None = None) -> list[str]:
    env = os.environ if env is None else env
    return [v for v in AMBIENT_VARS if env.get(v)]


class Ledger:
    """Private append-only JSONL ledger with an exclusive file lock. Reservations persist until
    reconciled; a crash or disconnect keeps them counted."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch(mode=0o600)
        os.chmod(self.path, 0o600)

    def entries(self) -> list[dict]:
        return [json.loads(x) for x in self.path.read_text().splitlines() if x.strip()]

    def _append(self, fh, row: dict):
        fh.write(json.dumps(row, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())

    def totals(self, entries=None) -> dict:
        entries = self.entries() if entries is None else entries
        state: dict[str, dict] = {}
        for e in entries:
            state.setdefault(e["run_id"], {}).update(e)
        posted = sum(s.get("actual_cents", 0) for s in state.values() if s.get("state") == "reconciled")
        reserved = sum(s["reserved_cents"] for s in state.values() if s.get("state") != "reconciled")
        pilot_posted = sum(s.get("actual_cents", 0) for s in state.values()
                           if s.get("stage") == "pilot" and s.get("state") == "reconciled")
        pilot_reserved = sum(s["reserved_cents"] for s in state.values()
                             if s.get("stage") == "pilot" and s.get("state") != "reconciled")
        stage = {}
        for s in state.values():
            v = s.get("actual_cents", 0) if s.get("state") == "reconciled" else s["reserved_cents"]
            stage[s["stage"]] = stage.get(s["stage"], 0) + v
        return {"posted": posted, "reserved": reserved, "pilot": pilot_posted + pilot_reserved,
                "stage": stage, "runs": state}

    def reserve(self, plan: Plan, check: Callable[[dict], list[str]]) -> dict:
        """Atomically: lock, re-check limits against current totals, refuse duplicates, append."""
        with open(self.path, "a+") as fh:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Blocked(["concurrent_launch"]) from None
            fh.seek(0)
            entries = [json.loads(x) for x in fh.read().splitlines() if x.strip()]
            t = self.totals(entries)
            reasons = []
            if plan.run_id in t["runs"]:
                reasons.append("duplicate_run_id")
            if any(s.get("plan_sha256") == plan.sha256 for s in t["runs"].values()):
                reasons.append("plan_already_used")
            if any(s.get("state") not in ("reconciled",) for s in t["runs"].values()):
                reasons.append("unreconciled_prior_run")
            reasons += check(t)
            if reasons:
                raise Blocked(reasons)
            row = {"run_id": plan.run_id, "stage": plan.stage, "plan_sha256": plan.sha256,
                   "reserved_cents": plan.max_cost_cents, "state": "reserved", "t": int(time.time())}
            self._append(fh, row)
            return row

    def update(self, run_id: str, **kw):
        with open(self.path, "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            cur = self.totals()["runs"].get(run_id)
            if cur is None:
                raise KeyError(run_id)
            self._append(fh, {**cur, **kw, "t": int(time.time())})


def check(plan: Plan, ev: Evidence, *, approval: str | None, key: bytes | None, now: int,
          env: dict | None = None) -> list[str]:
    """Pure checks. Empty list is necessary, never sufficient, for a launch."""
    r: list[str] = []
    # consent bound to exact plan
    if not key or not approval or not hmac.compare_digest(sign(plan.sha256, key), approval):
        r.append("no_valid_owner_approval")
    if not (now < plan.expires_utc):
        r.append("plan_expired")
    # identity
    for name in ("profile", "workspace", "environment"):
        p, o = getattr(plan, name), getattr(ev, name)
        if not _named(p) or p != o:
            r.append(f"identity_{name}")
    if plan.profile.lower() in FORBIDDEN_PROFILES:
        r.append("forbidden_profile")
    if ambient_overrides(env):
        r.append("ambient_override")
    if not (isinstance(ev.checked_utc, int) and 0 <= now - ev.checked_utc <= EVIDENCE_TTL):
        r.append("stale_evidence")
    # resources: exact allowlist, never a prefix
    if not plan.resources or any(x not in APPROVED_RESOURCES for x in plan.resources):
        r.append("resource_not_allowlisted")
    if any(x in FORBIDDEN_RESOURCES for x in plan.resources):
        r.append("foreign_resource")
    for name in plan.resources:
        if ev.existing_resources.get(name) == "unknown":
            r.append(f"resource_origin_unknown:{name}")
    # compute shape
    if (plan.gpu != ALLOWED_GPU or plan.max_containers != 1 or plan.retries != 0
            or not 0 < plan.timeout_s <= 1800 or plan.stage not in STAGE_CAPS
            or not 1 <= plan.max_pages <= (20 if plan.stage == "pilot" else 1000)
            or plan.max_model_calls < plan.max_pages or plan.max_model_calls > plan.max_pages * 3):
        r.append("unapproved_compute")
    if not re.fullmatch(r"[0-9a-f]{40}", plan.model_revision or ""):
        r.append("model_revision_not_pinned")
    for h in (plan.code_sha256, plan.manifest_sha256):
        if not re.fullmatch(r"[0-9a-f]{64}", h or ""):
            r.append("unhashed_code_or_manifest")
            break
    # money: every amount must be known
    amounts = (ev.credits_left, ev.credits_expire_utc, ev.net_spend_limit, ev.usage_headroom,
               ev.other_commitments, ev.pending_project)
    if any(type(a) is not int or a < 0 for a in amounts) or type(plan.max_cost_cents) is not int:
        r.append("unknown_money")
        return r
    if ev.net_spend_limit != 0:
        r.append("nonzero_out_of_pocket_exposure")
    if ev.pending_project:
        r.append("pending_charges")
    if ev.credits_expire_utc <= plan.expires_utc:
        r.append("credits_expire_before_plan_end")
    if plan.max_cost_cents <= 0:
        r.append("nonpositive_estimate")
    return r


def money_check(plan: Plan, ev: Evidence):
    def inner(t: dict) -> list[str]:
        r = []
        used = t["posted"] + t["reserved"]
        stage_used = t["stage"].get(plan.stage, 0)
        headroom = min(
            PROJECT_CAP - used,
            STAGE_CAPS[plan.stage] - stage_used,
            (ev.credits_left or 0) - (ev.other_commitments or 0) - RESERVE - t["reserved"],
            (ev.usage_headroom or 0) - (ev.other_commitments or 0) - t["reserved"],
        )
        if plan.stage == "pilot":
            headroom = min(headroom, PILOT_CAP - t["pilot"])
        if not 0 < plan.max_cost_cents <= headroom:
            r.append("over_limit")
        return r
    return inner


@dataclass
class Gate:
    """The one entry point. `launch` is only invoked after every check passes and the cost is
    reserved. Tests pass a fake launcher that counts billable calls."""
    ledger: Ledger
    evidence: EvidenceProvider
    key_loader: Callable[[], bytes | None]
    clock: Callable[[], int] = lambda: int(time.time())
    env: dict | None = None

    def preflight(self, plan: Plan, approval: str | None) -> tuple[list[str], Evidence | None]:
        try:
            ev = self.evidence.collect()
        except Exception as e:
            return [f"evidence_unavailable:{type(e).__name__}"], None
        reasons = check(plan, ev, approval=approval, key=self.key_loader(), now=self.clock(), env=self.env)
        t = self.ledger.totals()
        reasons += money_check(plan, ev)(t)
        if any(s.get("state") != "reconciled" for s in t["runs"].values()):
            reasons.append("unreconciled_prior_run")
        return sorted(set(reasons)), ev

    def run(self, plan: Plan, approval: str | None, launch: Callable[[Plan], dict]) -> dict:
        reasons, ev = self.preflight(plan, approval)
        if reasons:
            raise Blocked(reasons)
        # re-collect immediately before reserving: evidence must not drift
        reasons2, ev2 = self.preflight(plan, approval)
        changed = ev2 is None or ev is None or _identity(ev2) != _identity(ev) or \
            ev2.credits_left != ev.credits_left or ev2.pending_project != ev.pending_project
        if reasons2 or changed:
            raise Blocked(reasons2 or ["evidence_changed"])
        self.ledger.reserve(plan, lambda t: money_check(plan, ev2)(t))
        self.ledger.update(plan.run_id, state="dispatched")
        try:
            result = launch(plan)
        except BaseException as e:
            # reservation stays: an interrupted call may still bill
            self.ledger.update(plan.run_id, state="unknown_after_error", error=type(e).__name__)
            raise
        self.ledger.update(plan.run_id, state="awaiting_reconciliation",
                           app_id=result.get("app_id"), call_ids=result.get("call_ids", []))
        return result


def _identity(ev: Evidence | None):
    return None if ev is None else (ev.profile, ev.workspace, ev.environment)


class ManualEvidence:
    """Owner-entered facts in a private JSON file (copied from Modal dashboard, no secrets).
    Missing or malformed fields stay None and therefore block."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def collect(self) -> Evidence:
        d = json.loads(self.path.read_text())
        f = {k: d.get(k) for k in Evidence.__dataclass_fields__}
        f["existing_resources"] = d.get("existing_resources") or {}
        return Evidence(**f)
