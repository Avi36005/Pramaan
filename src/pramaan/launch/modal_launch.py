"""Guarded Modal launcher + no-cost `plan` command. The only code path that can reach Modal.

`plan` prints scope, caps, counts and readiness and never imports modal. `pilot` builds the plan,
passes the Gate (owner HMAC approval over the plan hash, fresh evidence, ledger reservation) and
only then runs Modal in an isolated child process with an explicit token/profile and a scrubbed
environment. Nothing runs without a reviewed approval file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

from .cost import upper_bound_cents, worst_case_cents
from .guard import FORBIDDEN_PROFILES, Blocked, Gate, Ledger, ManualEvidence, Plan, ambient_overrides

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[1]
PRIVATE = Path(os.environ.get("PRAMAAN_PRIVATE_DIR", REPO.parent / "private"))
REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"


def code_sha256() -> str:
    h = hashlib.sha256()
    for p in sorted(list(PKG.rglob("*.py")) + list((REPO / "prompts").glob("*.txt"))):
        h.update(str(p.relative_to(REPO)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def file_sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_binding() -> dict:
    """Reads profile/workspace/environment names only. Token values are never returned or printed."""
    f = PRIVATE / "modal.env"
    out = {}
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    return {"profile": out.get("PRAMAAN_MODAL_PROFILE", ""), "workspace": out.get("PRAMAAN_MODAL_WORKSPACE", ""),
            "environment": out.get("PRAMAAN_MODAL_ENVIRONMENT", ""),
            "token_present": bool(out.get("PRAMAAN_MODAL_TOKEN_ID") and out.get("PRAMAAN_MODAL_TOKEN_SECRET"))}


P95_S = 10  # observed pilot-003 p95 8.4 s per call on L4


def wall_budget_s(calls: int) -> int:
    """Overall wall-clock budget for one run, enforced in the child (not only per remote call)."""
    return int(calls * P95_S * 1.3) + 600


def build_pilot_plan(manifest: Path, *, run_id: str, minutes_valid: int = 30, stage: str = "pilot") -> Plan:
    b = read_binding()
    pages = sum(1 for l in Path(manifest).read_text().splitlines() if l.strip())
    if stage == "pilot":
        pages = min(pages, 20)
    calls = pages * 3
    if stage == "pilot":
        # two remote calls (first page, then rest) may each cold-start; count both lifetimes
        est = upper_bound_cents(calls=calls, p95_seconds_per_call=20, startup_s=2 * 420, idle_s=2 * 60)
        worst = worst_case_cents(gpu="L4", timeout_s=900, startup_s=600, idle_s=60, attempts=2)
        cost, timeout = max(est, worst), 900
    else:
        # chunked calls on one warm container; whole run capped by wall_budget_s in the child
        cost = upper_bound_cents(calls=calls, p95_seconds_per_call=P95_S, startup_s=600, idle_s=120,
                                 other_usd=0.0)
        cost = max(cost, math.ceil(wall_budget_s(calls) * 0.000306 * 100 * 1.3))  # wall bound at L4+CPU+RAM rate
        timeout = 1800
    return Plan(run_id=run_id, stage=stage, profile=b["profile"], workspace=b["workspace"],
                environment=b["environment"], resources=("pramaan-patram-pilot", "pramaan-weights-v1"),
                gpu="L4", max_pages=pages, max_model_calls=calls, max_containers=1, retries=0,
                timeout_s=timeout, max_cost_cents=cost, code_sha256=code_sha256(),
                model_revision=REVISION, manifest_sha256=file_sha256(manifest),
                command=f"python -m pramaan.launch.modal_launch pilot --manifest {manifest} --run-id {run_id}",
                expires_utc=int(time.time()) + minutes_valid * 60)


def plan_path(run_id: str) -> Path:
    return PRIVATE / "plans" / f"{run_id}.json"


def load_plan(run_id: str) -> Plan:
    d = json.loads(plan_path(run_id).read_text())
    d["resources"] = tuple(d["resources"]); d["shards"] = tuple(d["shards"])
    return Plan(**d)


def cmd_plan(a) -> int:
    plan = build_pilot_plan(Path(a.manifest), run_id=a.run_id, stage=a.stage)
    if not plan_path(a.run_id).exists():
        plan_path(a.run_id).parent.mkdir(parents=True, exist_ok=True)
        plan_path(a.run_id).write_bytes(plan.canonical())
    else:
        plan = load_plan(a.run_id)  # frozen at first creation; a new review needs a new run id
    b = read_binding()
    ledger = Ledger(PRIVATE / "ledger.jsonl")
    t = ledger.totals()
    ready = []
    if not b["profile"] or b["profile"].lower() in FORBIDDEN_PROFILES:
        ready.append("set a dedicated Pramaan profile name in private/modal.env (not acct1/acct3)")
    if not b["workspace"] or not b["environment"]:
        ready.append("set workspace and environment names in private/modal.env")
    if not b["token_present"]:
        ready.append("owner must place a token for that ONE workspace in private/modal.env")
    if ambient_overrides():
        ready.append(f"unset ambient Modal variables: {ambient_overrides()}")
    if not (PRIVATE / "evidence.json").exists():
        ready.append("owner fills private/evidence.json from the Modal dashboard (credits, $0 spend limit)")
    if not (PRIVATE / "approval.key").exists():
        ready.append("owner creates private/approval.key (python -m pramaan.launch.modal_launch keygen)")
    print(json.dumps({"NO_COST_DRY_RUN": True, "plan": json.loads(plan.canonical()), "plan_sha256": plan.sha256,
                      "max_cost_usd": plan.max_cost_cents / 100, "ledger": {k: v for k, v in t.items() if k != "runs"},
                      "readiness_blockers": ready, "remote_objects_created": 0}, indent=2))
    return 0 if not ready else 3


def cmd_keygen(a) -> int:
    k = PRIVATE / "approval.key"
    if k.exists():
        print("approval.key already exists; not overwritten")
        return 1
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    k.write_bytes(os.urandom(32))
    os.chmod(k, 0o600)
    print(f"created {k} (owner-only). Sign a reviewed plan with: approve --plan-sha <sha>")
    return 0


def cmd_approve(a) -> int:
    """Run BY THE OWNER in their own terminal after reading the plan. Prints a signature bound to it."""
    import hmac
    key = (PRIVATE / "approval.key").read_bytes()
    print(hmac.new(key, a.plan_sha.encode(), hashlib.sha256).hexdigest())
    return 0


def isolated_env(binding_file: Path) -> dict:
    """Minimal child environment: no inherited Modal/HF vars, explicit token for one workspace."""
    vals = {}
    for line in binding_file.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip()
    env = {"PATH": "/usr/bin:/bin:" + str(Path(sys.executable).parent), "HOME": str(PRIVATE / "modal_home"),
           "LANG": "C.UTF-8", "PYTHONPATH": str(REPO / "src")}
    Path(env["HOME"]).mkdir(mode=0o700, exist_ok=True)
    env["MODAL_TOKEN_ID"] = vals["PRAMAAN_MODAL_TOKEN_ID"]
    env["MODAL_TOKEN_SECRET"] = vals["PRAMAAN_MODAL_TOKEN_SECRET"]
    env["MODAL_ENVIRONMENT"] = vals["PRAMAAN_MODAL_ENVIRONMENT"]
    env["PRAMAAN_TIMEOUT_S"] = os.environ.get("PRAMAAN_TIMEOUT_S", "900")
    env["MODAL_CONFIG_PATH"] = str(PRIVATE / "modal_home" / "pramaan.modal.toml")  # empty; never ~/.modal.toml
    return env


def cmd_pilot(a) -> int:
    plan = load_plan(a.run_id)
    fresh = build_pilot_plan(Path(a.manifest), run_id=a.run_id, stage=plan.stage)
    if (a.plan_sha != plan.sha256 or fresh.code_sha256 != plan.code_sha256
            or fresh.manifest_sha256 != plan.manifest_sha256 or fresh.profile != plan.profile
            or fresh.workspace != plan.workspace or fresh.environment != plan.environment):
        print("BLOCKED: plan, code, manifest or binding changed since review")
        return 2
    gate = Gate(ledger=Ledger(PRIVATE / "ledger.jsonl"), evidence=ManualEvidence(PRIVATE / "evidence.json"),
                key_loader=lambda: (PRIVATE / "approval.key").read_bytes() if (PRIVATE / "approval.key").exists() else None)

    def launch(p: Plan) -> dict:
        (PRIVATE / "runs" / p.run_id).mkdir(parents=True, exist_ok=True)
        # Identity read-back inside the child before any app is created is a TODO for the pilot.
        proc = subprocess.run([sys.executable, "-m", "pramaan.launch.modal_child", str(a.manifest), p.run_id,
                               str(p.max_model_calls), str(p.timeout_s),
                               str(PRIVATE / "runs" / p.run_id / "model_examples.json"),
                               str(p.max_pages), str(wall_budget_s(p.max_model_calls)),
                               str(PRIVATE / "runs" / p.run_id / "partial.jsonl")],
                              env={**isolated_env(PRIVATE / "modal.env"), "PRAMAAN_TIMEOUT_S": str(p.timeout_s),
                                   **({"PRAMAAN_REUSE": os.environ["PRAMAAN_REUSE"]} if os.environ.get("PRAMAAN_REUSE") else {})}, capture_output=True, text=True,
                              timeout=wall_budget_s(p.max_model_calls) + 900)
        out_dir = PRIVATE / "runs" / p.run_id
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "stdout.json").write_text(proc.stdout)
        (out_dir / "stderr.txt").write_text(proc.stderr[-20000:])
        if proc.returncode != 0:
            raise RuntimeError(f"child exit {proc.returncode}")
        return json.loads(proc.stdout.strip().splitlines()[-1])

    try:
        res = gate.run(plan, a.approval, launch)
    except Blocked as e:
        print(str(e))
        return 2
    print(json.dumps({k: v for k, v in res.items() if k != "results"}, indent=2))
    print("Next: confirm terminal state in Modal dashboard, then `reconcile --run-id ... --actual-cents N`.")
    return 0


def cmd_reconcile(a) -> int:
    Ledger(PRIVATE / "ledger.jsonl").update(a.run_id, state="reconciled", actual_cents=int(a.actual_cents))
    print("reconciled")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pramaan.launch.modal_launch")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan"); p.add_argument("--manifest", required=True); p.add_argument("--run-id", default="pilot-001")
    p.add_argument("--stage", default="pilot", choices=["pilot", "calibration", "frozen_eval", "prompt_dev"])
    sp.add_parser("keygen")
    p = sp.add_parser("approve"); p.add_argument("--plan-sha", required=True)
    p = sp.add_parser("pilot"); p.add_argument("--manifest", required=True); p.add_argument("--run-id", required=True)
    p.add_argument("--plan-sha", required=True); p.add_argument("--approval", required=True)
    p = sp.add_parser("reconcile"); p.add_argument("--run-id", required=True); p.add_argument("--actual-cents", required=True)
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "keygen": cmd_keygen, "approve": cmd_approve, "pilot": cmd_pilot,
            "reconcile": cmd_reconcile}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
