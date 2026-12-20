#!/usr/bin/env python3
"""Build all locked datasets into data/built/. Public sets must already be downloaded (pinned)."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pramaan.data import adapters, synth
from pramaan.data.audit import audit, check_labels

SPLITS = {  # disjoint layout families and generator seeds per split (pre-registered)
    "stress_dev": dict(families=["famA", "famB"], n_base=30, seed0=11),
    "stress_calibration": dict(families=["famC", "famD"], n_base=60, seed0=22),
    "stress_test": dict(families=["famE", "famF"], n_base=100, seed0=33),
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / ".cache" / "datasets"))
    ap.add_argument("--starter", default=str(ROOT.parent / "starter" / "pilot"))
    ap.add_argument("--download", action="store_true", help="fetch pinned public sets (free, no login)")
    ap.add_argument("--skip-extraction", action="store_true", help="needs playwright+chromium")
    a = ap.parse_args()
    out = ROOT / "data" / "built"
    cache = Path(a.cache)
    rep = {}
    if Path(a.starter).exists():
        rep["starter_dev"] = adapters.build_starter(Path(a.starter), out / "starter_dev")
    elif (ROOT / "fixtures" / "starter_dev").exists():
        rep["starter_dev"] = adapters.build_starter(ROOT / "fixtures" / "starter_dev", out / "starter_dev")
    for name, kw in SPLITS.items():
        rep[name] = synth.generate(out / name, split=name, **kw)
    if a.download:
        for n in ("invoice_totals", "invoice_extraction"):
            adapters.download(n, cache)
    rep["invoice_totals"] = adapters.build_invoice_totals(cache / "invoice-totals", out / "invoice_totals")
    if not a.skip_extraction:
        rep["invoice_extraction"] = adapters.build_invoice_extraction(cache / "invoice-extraction", out / "invoice_extraction")
    au = audit({k: out / k for k in ("stress_dev", "stress_calibration", "stress_test", "invoice_totals")})
    for k in rep:
        bad = check_labels(out / k / "gold.jsonl")
        if bad:
            au["ok"] = False; au["problems"].append(f"{k}: bad labels {bad[:3]}")
    rep["audit"] = au
    (out / "audit.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps({k: v for k, v in rep.items() if k != "audit"}, indent=1))
    print("AUDIT", "PASS" if au["ok"] else "FAIL", au["n_problems"], au["problems"][:5])
    return 0 if au["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
