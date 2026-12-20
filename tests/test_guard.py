"""Every denial must make ZERO billable calls. Fake provider counts calls. All facts fictional."""
import dataclasses
import threading

import pytest

from pramaan.launch.guard import Blocked, Evidence, Gate, Ledger, Plan, sign

NOW = 1_800_000_000
KEY = b"k" * 32
H64 = "a" * 64
REV = "0" * 40


def plan(**kw):
    base = dict(run_id="pilot-001", stage="pilot", profile="pramaan", workspace="ws-fiction",
                environment="pramaan-dev", resources=("pramaan-patram-pilot", "pramaan-weights-v1"), gpu="L4",
                max_pages=20, max_model_calls=60, max_containers=1, retries=0, timeout_s=900, max_cost_cents=120,
                code_sha256=H64, model_revision=REV, manifest_sha256=H64, command="x", expires_utc=NOW + 1800)
    base.update(kw)
    return Plan(**base)


def ev(**kw):
    base = dict(checked_utc=NOW - 10, profile="pramaan", workspace="ws-fiction", environment="pramaan-dev",
                credits_left=6000, credits_expire_utc=NOW + 10**7, net_spend_limit=0, usage_headroom=6000,
                other_commitments=0, pending_project=0, existing_resources={})
    base.update(kw)
    return Evidence(**base)


class FakeEvidence:
    def __init__(self, e):
        self.e = e if callable(e) else (lambda: e)

    def collect(self):
        return self.e()


class Counter:
    def __init__(self):
        self.calls = 0

    def __call__(self, p):
        self.calls += 1
        return {"app_id": "ap-fake", "call_ids": ["fc-1"]}


def gate(tmp_path, e=None, key=KEY, env=None):
    return Gate(Ledger(tmp_path / "ledger.jsonl"), FakeEvidence(e or ev()), lambda: key, clock=lambda: NOW,
                env=env if env is not None else {})


def go(g, p, approval="auto"):
    c = Counter()
    appr = sign(p.sha256, KEY) if approval == "auto" else approval
    try:
        g.run(p, appr, c)
        return c, None
    except Blocked as b:
        return c, b.reasons


def test_happy_path_reserves_then_launches_once(tmp_path):
    g = gate(tmp_path)
    c, r = go(g, plan())
    assert r is None and c.calls == 1
    st = g.ledger.totals()["runs"]["pilot-001"]
    assert st["state"] == "awaiting_reconciliation" and st["reserved_cents"] == 120


@pytest.mark.parametrize("name,p,e,appr,env,expect", [
    ("no approval", plan(), ev(), None, {}, "no_valid_owner_approval"),
    ("forged approval", plan(), ev(), "f" * 64, {}, "no_valid_owner_approval"),
    ("wrong workspace", plan(), ev(workspace="kaggle-ws"), "auto", {}, "identity_workspace"),
    ("wrong profile", plan(), ev(profile="acct1"), "auto", {}, "identity_profile"),
    ("kaggle profile", plan(profile="acct1"), ev(profile="acct1"), "auto", {}, "forbidden_profile"),
    ("placeholder env", plan(environment="default"), ev(environment="default"), "auto", {}, "identity_environment"),
    ("ambient token", plan(), ev(), "auto", {"MODAL_TOKEN_ID": "x"}, "ambient_override"),
    ("ambient config path", plan(), ev(), "auto", {"MODAL_CONFIG_PATH": "/x"}, "ambient_override"),
    ("stale evidence", plan(), ev(checked_utc=NOW - 301), "auto", {}, "stale_evidence"),
    ("future evidence", plan(), ev(checked_utc=NOW + 5), "auto", {}, "stale_evidence"),
    ("expired plan", plan(expires_utc=NOW), ev(), "auto", {}, "plan_expired"),
    ("unknown credits", plan(), ev(credits_left=None), "auto", {}, "unknown_money"),
    ("unknown spend limit", plan(), ev(net_spend_limit=None), "auto", {}, "unknown_money"),
    ("nonzero spend limit", plan(), ev(net_spend_limit=500), "auto", {}, "nonzero_out_of_pocket_exposure"),
    ("pending charges", plan(), ev(pending_project=1), "auto", {}, "pending_charges"),
    ("credits expire", plan(), ev(credits_expire_utc=NOW + 60), "auto", {}, "credits_expire_before_plan_end"),
    ("foreign resource", plan(resources=("ntl-train",)), ev(), "auto", {}, "foreign_resource"),
    ("prefix resource", plan(resources=("pramaan-patram-pilot-2",)), ev(), "auto", {}, "resource_not_allowlisted"),
    ("unknown origin", plan(), ev(existing_resources={"pramaan-weights-v1": "unknown"}), "auto", {},
     "resource_origin_unknown:pramaan-weights-v1"),
    ("gpu upgrade", plan(gpu="A100-40GB"), ev(), "auto", {}, "unapproved_compute"),
    ("parallel", plan(max_containers=2), ev(), "auto", {}, "unapproved_compute"),
    ("retries", plan(retries=1), ev(), "auto", {}, "unapproved_compute"),
    ("too many pilot pages", plan(max_pages=21, max_model_calls=63), ev(), "auto", {}, "unapproved_compute"),
    ("unpinned model", plan(model_revision="main"), ev(), "auto", {}, "model_revision_not_pinned"),
    ("over pilot cap", plan(max_cost_cents=201), ev(), "auto", {}, "over_limit"),
    ("reserve protected", plan(), ev(credits_left=1300), "auto", {}, "over_limit"),
    ("other commitments", plan(), ev(other_commitments=4700, usage_headroom=4800), "auto", {}, "over_limit"),
])
def test_denials_make_zero_billable_calls(tmp_path, name, p, e, appr, env, expect):
    g = gate(tmp_path, e, env=env)
    c, r = go(g, p, appr)
    assert c.calls == 0, name
    assert r and expect in r, (name, r)
    assert g.ledger.totals()["runs"] == {}


def test_changed_plan_invalidates_approval(tmp_path):
    p = plan()
    appr = sign(p.sha256, KEY)
    p2 = dataclasses.replace(p, max_pages=19, max_model_calls=57)
    c, r = go(gate(tmp_path), p2, appr)
    assert c.calls == 0 and "no_valid_owner_approval" in r


def test_duplicate_run_and_replay_of_plan_blocked(tmp_path):
    g = gate(tmp_path)
    c1, _ = go(g, plan())
    g.ledger.update("pilot-001", state="reconciled", actual_cents=50)
    c2, r2 = go(g, plan())                       # same plan reused
    c3, r3 = go(g, plan(run_id="pilot-002"))     # new run id but within cap
    assert c1.calls == 1 and c2.calls == 0 and ("duplicate_run_id" in r2 or "plan_already_used" in r2)
    assert c3.calls == 1


def test_unreconciled_prior_run_blocks_next(tmp_path):
    g = gate(tmp_path)
    go(g, plan())
    c, r = go(g, plan(run_id="pilot-002"))
    assert c.calls == 0 and "unreconciled_prior_run" in r


def test_crash_keeps_reservation(tmp_path):
    g = gate(tmp_path)

    def boom(p):
        raise ConnectionError("lost")

    with pytest.raises(ConnectionError):
        g.run(plan(), sign(plan().sha256, KEY), boom)
    t = g.ledger.totals()
    assert t["reserved"] == 120 and t["runs"]["pilot-001"]["state"] == "unknown_after_error"
    c, r = go(g, plan(run_id="pilot-002"))
    assert c.calls == 0 and "unreconciled_prior_run" in r


def test_cumulative_pilot_cap(tmp_path):
    g = gate(tmp_path)
    go(g, plan(max_cost_cents=150))
    g.ledger.update("pilot-001", state="reconciled", actual_cents=150)
    c, r = go(g, plan(run_id="pilot-002", max_cost_cents=60))
    assert c.calls == 0 and "over_limit" in r


def test_evidence_drift_between_checks_blocks(tmp_path):
    seq = iter([ev(), ev(credits_left=5000)])
    g = gate(tmp_path, lambda: next(seq))
    c, r = go(g, plan())
    assert c.calls == 0 and "evidence_changed" in r


def test_evidence_provider_failure_blocks(tmp_path):
    def bad():
        raise FileNotFoundError

    c, r = go(gate(tmp_path, bad), plan())
    assert c.calls == 0 and r[0].startswith("evidence_unavailable")


def test_missing_key_blocks(tmp_path):
    c, r = go(gate(tmp_path, key=None), plan())
    assert c.calls == 0 and "no_valid_owner_approval" in r


def test_concurrent_launch_rejected(tmp_path):
    import fcntl
    g = gate(tmp_path)
    fh = open(g.ledger.path, "a")
    fcntl.flock(fh, fcntl.LOCK_EX)
    try:
        res = {}
        t = threading.Thread(target=lambda: res.update(r=go(g, plan())))
        t.start(); t.join(5)
        c, r = res["r"]
        assert c.calls == 0 and "concurrent_launch" in r
    finally:
        fcntl.flock(fh, fcntl.LOCK_UN); fh.close()


def test_preemption_cannot_repeat_completed_step(tmp_path):
    """A platform restart re-delivering the same plan finds it already reserved/used."""
    g = gate(tmp_path)
    go(g, plan())
    g.ledger.update("pilot-001", state="reconciled", actual_cents=40)
    c, r = go(g, plan())
    assert c.calls == 0


def test_modal_launch_plan_is_no_cost(tmp_path, monkeypatch, capsys):
    import sys
    monkeypatch.setitem(sys.modules, "modal", None)  # importing modal would fail
    from pramaan.launch import modal_launch as M
    monkeypatch.setattr(M, "PRIVATE", tmp_path)
    man = tmp_path / "inputs.jsonl"
    man.write_text('{"id":"a","path":"x.pdf","task":"payable_now","file_sha256":"' + H64 + '"}\n')
    rc = M.main(["plan", "--manifest", str(man), "--run-id", "t1"])
    out = capsys.readouterr().out
    assert rc == 3 and '"remote_objects_created": 0' in out and "NO_COST_DRY_RUN" in out
