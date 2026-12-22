#!/usr/bin/env python3
"""One-command offline reproduction of every published Pramaan number. No GPU, no network, no account.

  python scripts/reproduce.py            # all checks, writes runs/reproduce-<stamp>/REPRODUCTION.md
  python scripts/reproduce.py --quick    # skip the replay step (checksums, refit, scoring only)

What it proves, in order:
  1. Integrity   every frozen result file matches its SHA256SUMS; every shipped page matches its manifest digest.
  2. Policy      policy-v4's threshold is re-fitted from CALIBRATION decisions only and matches the frozen file.
  3. Replay      the stored Patram 1.5 outputs are pushed through the frozen v4 code + policy again; every
                 decision file must be byte-identical to the frozen one (labelled REPLAY, never "fresh").
  4. Scoring     an independent pass joins frozen decisions with gold labels and recomputes accepted, wrong,
                 review and abstain counts separately for every stage and every frozen run (v1/v2/v3/v4).
  5. Headlines   the exact figures quoted in the write-up are asserted.

What it does NOT prove: that Patram produces these outputs again. That needs a CUDA GPU and the gated weights:
  python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh
Exit code 0 only if every check passes.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pramaan.evaluate import VARIANTS, calibration_items, predict
from pramaan.policy import Policy, calibrate
from pramaan.readers.replay import ReplayReader

RES = ROOT / "results"
DATA = ROOT / "data" / "built"

# name in frozen analysis.json -> (decisions dir, dataset dir)
FROZEN = {
    "v4_fresh": {
        "stress_fresh_v4": ("v4-stress_fresh/decisions_v4", "stress_fresh"),
        "stress_fresh_v3code": ("v4-stress_fresh/decisions_v3code", "stress_fresh"),
        "intl_fresh_v4": ("v4-intl_fresh/decisions_v4", "intl_fresh"),
        "intl_fresh_v3code": ("v4-intl_fresh/decisions_v3code", "intl_fresh"),
    },
    "v3_frozen": {
        "intl_heldout": ("v3-intl_heldout", "intl_heldout"),
        "stress_test": ("v3-stress_test", "stress_test"),
        "invoice_totals": ("v3-invoice_totals", "invoice_totals"),
        "invoice_extraction": ("v3-invoice_extraction", "invoice_extraction"),
    },
    "frozen_v2": {
        "stress_test": ("v2-stress_test-001/decisions", "stress_test"),
        "invoice_extraction": ("v2-invoice_extraction-001/decisions", "invoice_extraction"),
        "invoice_totals_v2": ("v2-invoice_totals-001/decisions", "invoice_totals"),
        "invoice_totals_v1": ("frozen-invoice_totals-002/decisions", "invoice_totals"),
    },
}
REPLAY = {"stress_fresh": "v4-stress_fresh/decisions_v4", "intl_fresh": "v4-intl_fresh/decisions_v4"}
CALIB = {"intl_calib": "v4-intl_calib", "hb_calib": "v4-hb_calib", "stress_calibration": "v4-stress_calib"}
POLICY_V4_SHA = "5a9296f5e66ad3c3f9509618e60bfb309e56853fd3af49de45b436bb39ecf745"
# (accepted, wrong, review, abstain) of the full system (V3) quoted in the write-up
HEADLINES = {
    ("v4_fresh", "stress_fresh_v4"): (236, 0, 43, 21),
    ("v4_fresh", "stress_fresh_v3code"): (255, 6, 24, 21),
    ("v4_fresh", "intl_fresh_v4"): (112, 1, 48, 20),
    ("v3_frozen", "intl_heldout"): (107, 1, 55, 18),
    ("frozen_v2", "stress_test"): (252, 1, 28, 20),
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_analysis_module():
    spec = importlib.util.spec_from_file_location("heldout_analysis", ROOT / "scripts" / "heldout_analysis.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Log:
    def __init__(self):
        self.rows: list[dict] = []

    def check(self, section: str, name: str, ok: bool, detail: str = "") -> bool:
        self.rows.append({"section": section, "check": name, "ok": bool(ok), "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
        return ok


def integrity(log: Log) -> None:
    print("1. Integrity")
    manifest = (ROOT / "docs/FROZEN.sha256").read_text().splitlines()
    changed = []
    for line in manifest:
        digest, name = line.split(maxsplit=1)
        path = ROOT / name
        if not path.is_file() or sha(path) != digest:
            changed.append(name)
    log.check("integrity", f"{len(manifest)} frozen source, input and archive digests", not changed, ", ".join(changed))
    for d in sorted(p.parent for p in RES.glob("*/SHA256SUMS")):
        bad, n = [], 0
        for line in (d / "SHA256SUMS").read_text().splitlines():
            h, rel = line.split(maxsplit=1)
            n += 1
            f = d / rel.strip()
            if not f.exists() or sha(f) != h:
                bad.append(rel)
        listed = {line.split(maxsplit=1)[1].strip().removeprefix("./") for line in (d / "SHA256SUMS").read_text().splitlines()}
        extra = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() and p.name not in ("SHA256SUMS", ".DS_Store")
                       and str(p.relative_to(d)) not in listed)
        log.check("integrity", f"results/{d.name}: {n} files match SHA256SUMS, no unlisted files", not bad and not extra,
                  ", ".join((bad + [f"unlisted {x}" for x in extra])[:3]))
    for ds in sorted(p.parent for p in DATA.glob("*/inputs.jsonl")):
        rows = [json.loads(l) for l in (ds / "inputs.jsonl").read_text().splitlines() if l.strip()]
        present = [r for r in rows if (ds / r["path"]).exists()]
        if not present and ds.name in {"invoice_extraction", "invoice_totals"}:
            continue  # labels-only set (e.g. public benchmark pages are downloaded, not shipped)
        if not present and (ROOT / "ZIP_README.txt").exists():
            print(f"  [SKIP] data/built/{ds.name}: page images are only in the full repository")
            continue  # compact submission ZIP; a normal clone still fails here
        bad = [r["id"] for r in present if sha(ds / r["path"]) != r["file_sha256"]]
        log.check("integrity", f"data/built/{ds.name}: {len(present)}/{len(rows)} page digests",
                  not bad and len(present) == len(rows), ", ".join(bad[:3]))


def refit(log: Log) -> None:
    print("2. Policy re-fit from calibration splits only")
    pol_path = ROOT / "policies" / "policy-v4.json"
    log.check("policy", "policies/policy-v4.json sha256 = 5a9296f5…", sha(pol_path) == POLICY_V4_SHA, sha(pol_path)[:12])
    frozen = json.loads(pol_path.read_text())
    items, h = [], hashlib.sha256()
    for ds, d in CALIB.items():
        items += calibration_items(RES / "calibration_v4" / d, DATA / ds / "gold.jsonl")
        h.update((DATA / ds / "inputs.jsonl").read_bytes())
    fit = json.loads(calibrate(items, manifest_sha256=h.hexdigest(), seed=20261219).to_json())
    # "version" and "known_gaps" are hand-written labels added after the fit (disclosed); all fitted fields must match
    keys = [k for k in frozen if k not in ("version", "notes", "known_gaps")]
    diff = [k for k in keys if fit.get(k) != frozen.get(k)]
    log.check("policy", f"re-fit equals frozen on {len(keys)} fields (threshold {frozen.get('threshold')}, "
              f"accepted {frozen.get('accepted_at_threshold')})", not diff, "differs: " + ",".join(diff) if diff else "")


def replay(log: Log, out: Path) -> None:
    print("3. Replay stored Patram outputs through frozen v4 code")
    policy = Policy.load(ROOT / "policies" / "policy-v4.json")
    for ds, rel in REPLAY.items():
        src = RES / "v4_fresh" / rel
        reader = ReplayReader(str(src / "raw.jsonl"))
        dst = out / f"replay-{ds}"
        t0 = time.time()
        predict(DATA / ds / "inputs.jsonl", reader, dst, policy=policy, config={"dataset": ds})
        same = [v for v in VARIANTS if (dst / f"decisions_{v}.jsonl").read_bytes() == (src / f"decisions_{v}.jsonl").read_bytes()]
        log.check("replay", f"{ds}: {len(same)}/{len(VARIANTS)} decision files byte-identical",
                  len(same) == len(VARIANTS), f"{time.time() - t0:.0f}s")
        log.check("replay", f"{ds}: raw reads byte-identical", (dst / "raw.jsonl").read_bytes() == (src / "raw.jsonl").read_bytes())


def scoring(log: Log) -> dict:
    print("4. Independent re-scoring of every frozen run (review and abstain counted separately)")
    A = load_analysis_module()
    table = {}
    for group, runs in FROZEN.items():
        frozen = {e["name"]: e for e in json.loads((RES / group / "analysis.json").read_text())}
        for name, (ddir, ds) in runs.items():
            r = A.analyse(name, RES / group / ddir, DATA / ds / "gold.jsonl")
            f = frozen[name]
            mism = []
            for v, x in r["variants"].items():
                got = (x["accepted"], x["wrong_accepted"], x["review"], x["abstain"])
                exp = tuple(f["variants"][v][k] for k in ("accepted", "wrong_accepted", "review", "abstain"))
                if any(list(x[field]) != f["variants"][v][field] for field in ("accepted_accuracy_ci95", "silent_error_ci95")):
                    mism.append(f"{v} confidence interval differs")
                if got != exp:
                    mism.append(f"{v} {got}!={exp}")
                if sum(got[i] for i in (0, 2, 3)) != r["N"]:
                    mism.append(f"{v} accept+review+abstain != N")
            pt = {(t["a"], t["b"]): t["p_exact_mcnemar"] for t in r["paired_wrong_accept_tests"]}
            pf = {(t["a"], t["b"]): t["p_exact_mcnemar"] for t in f["paired_wrong_accept_tests"]}
            if pt != pf:
                mism.append("paired tests differ")
            v3 = r["variants"]["V3"]
            log.check("scoring", f"{group}/{name}: N={r['N']} V3 accept {v3['accepted']} wrong {v3['wrong_accepted']} "
                      f"review {v3['review']} abstain {v3['abstain']}", not mism, "; ".join(mism[:3]))
            table[(group, name)] = r
    return table


def headlines(log: Log, table: dict) -> None:
    print("5. Headline figures")
    for k, exp in HEADLINES.items():
        v3 = table[k]["variants"]["V3"]
        got = (v3["accepted"], v3["wrong_accepted"], v3["review"], v3["abstain"])
        log.check("headline", f"{k[1]} V3 (accept, wrong, review, abstain) = {exp}", got == exp, str(got))
    # paired v3-code vs v4 on the same stress_fresh reads
    A = load_analysis_module()
    g = {(x["id"], x["task"]): x for x in A.load(DATA / "stress_fresh" / "gold.jsonl")}

    def wrong(ddir):
        return {d["id"] for d in A.load(RES / "v4_fresh" / ddir / "decisions_V3.jsonl")
                if d["status"] == "accept" and not A.correct(d, g[(d["id"], d["task"])])}
    w3, w4 = wrong("v4-stress_fresh/decisions_v3code"), wrong("v4-stress_fresh/decisions_v4")
    p = A.mcnemar_exact(len(w3 - w4), len(w4 - w3))
    log.check("headline", f"stress_fresh v3-code -> v4 wrong accepts {len(w3 - w4)} vs {len(w4 - w3)}, exact McNemar p={p}",
              (len(w3 - w4), len(w4 - w3), p) == (6, 0, 0.03125))
    v4 = table[("v4_fresh", "stress_fresh_v4")]["variants"]["V3"]
    ci = v4["silent_error_ci95"]
    log.check("headline", f"stress_fresh v4 silent error 0/300, Wilson 95% CI upper {ci[1]}", v4["wrong_accepted"] == 0 and ci[1] < 0.013)
    intl = {d["id"]: d for d in A.load(RES / "v4_fresh" / "v4-intl_fresh/decisions_v4/decisions_V3.jsonl")}
    gi = {x["id"]: x for x in A.load(DATA / "intl_fresh" / "gold.jsonl")}
    bad = [i for i, d in intl.items() if d["status"] == "accept" and d.get("minor") != gi[i]["minor"]]
    log.check("headline", "intl_fresh v4 only wrong accept is the paid-in-full page id39f9340d35 (-42,102.00 vs 0)",
              bad == ["id39f9340d35"] and intl["id39f9340d35"]["minor"] == -4210200 and gi["id39f9340d35"]["minor"] == 0, str(bad))


def write_report(log: Log, out: Path, quick: bool) -> bool:
    ok = all(r["ok"] for r in log.rows)
    (out / "reproduction.json").write_text(json.dumps({"ok": ok, "quick": quick, "checks": log.rows}, indent=2))
    L = ["# Pramaan reproduction report", "",
         f"Result: **{'ALL CHECKS PASSED' if ok else 'FAILURES PRESENT'}** · {sum(r['ok'] for r in log.rows)}/{len(log.rows)} checks"
         + (" · quick mode (replay skipped)" if quick else ""), "",
         "Label: REPLAY of stored Patram 1.5 outputs + independent re-scoring. Not a fresh GPU run.", "",
         "| Section | Check | Result | Detail |", "|---|---|---|---|"]
    L += [f"| {r['section']} | {r['check']} | {'PASS' if r['ok'] else 'FAIL'} | {r['detail']} |" for r in log.rows]
    (out / "REPRODUCTION.md").write_text("\n".join(L) + "\n")
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="skip replay (step 3)")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    a = ap.parse_args(argv)
    out = Path(a.out) / f"reproduce-{time.strftime('%Y%m%dT%H%M%S')}"
    out.mkdir(parents=True, exist_ok=False)
    log = Log()
    integrity(log)
    refit(log)
    if not a.quick:
        replay(log, out)
    table = scoring(log)
    headlines(log, table)
    ok = write_report(log, out, a.quick)
    print(f"\n{'ALL CHECKS PASSED' if ok else 'FAILURES PRESENT'}: {sum(r['ok'] for r in log.rows)}/{len(log.rows)}  -> {out / 'REPRODUCTION.md'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
