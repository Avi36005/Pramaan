#!/usr/bin/env python3
"""One command for evaluation.

  python evaluate.py --config configs/release.yaml --backend cuda --fresh      # official fresh run (1 CUDA GPU)
  python evaluate.py --config configs/release.yaml --replay runs/<id>           # re-score stored reads, labelled replay
  python evaluate.py --config configs/smoke.yaml --backend fixture --fresh      # TEST FIXTURE pipeline check only

Modal is never used here; see `python -m pramaan.launch.modal_launch plan` for the guarded optional path.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import yaml

from pramaan.evaluate import predict, score_run
from pramaan.policy import Policy
from pramaan.readers import ReaderUnavailable, get_reader


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--backend", choices=["cuda", "fixture"], default="cuda")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--fresh", action="store_true")
    g.add_argument("--replay", help="existing run dir whose raw.jsonl is replayed")
    ap.add_argument("--limit", type=int, help="explicit small-sample run (labelled partial)")
    ap.add_argument("--fixtures", help="fixture replies JSON (fixture backend only)")
    ap.add_argument("--model-path", help="authorised local snapshot directory")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text())
    try:
        if a.replay:
            reader = get_reader("replay", publish=True, raw_path=str(Path(a.replay) / "raw.jsonl"))
        elif a.backend == "cuda":
            reader = get_reader("patram-cuda", publish=True, model_path=a.model_path,
                                revision=cfg["model"]["revision"])
            ok, why = reader.available()
            if not ok:
                print(f"READER UNAVAILABLE: {why}\nNo results produced. (No fallback reader exists.)")
                return 3
        else:
            reader = get_reader("fixture", publish=False, path=a.fixtures)
    except ReaderUnavailable as e:
        print(f"READER UNAVAILABLE: {e}")
        return 3
    pol_path = ROOT / cfg["policy"]
    policy = Policy.load(pol_path) if pol_path.exists() else None
    if policy is None:
        print("WARNING: no frozen policy file; V3 routes every item to review (NO_FROZEN_POLICY).")
    stamp = time.strftime("%Y%m%dT%H%M%S")
    kind = "replay" if a.replay else a.backend
    report = {"config": cfg["name"], "kind": kind, "partial": bool(a.limit), "datasets": {}}
    for ds in cfg["datasets"]:
        d = ROOT / ds["dir"]
        man, gold = d / "inputs.jsonl", d / "gold.jsonl"
        if not man.exists() or not gold.exists():
            print(f"MISSING DATASET {ds['name']} at {d}: cannot report a full evaluation.")
            return 4
        out = Path(a.out) / f"{stamp}-{kind}-{ds['name']}"
        s = predict(man, reader, out, policy=policy, limit=a.limit, config={"dataset": ds["name"]})
        m = score_run(out, gold, seed=cfg["seed"], resamples=cfg["bootstrap_resamples"])
        report["datasets"][ds["name"]] = {"run_dir": str(out), "label": m["label"], **s}
        print(f"\n== {ds['name']} ({ds['task']}) :: {m['label']}{' :: PARTIAL' if a.limit else ''}")
        print(f"{'var':4} {'N':>4} {'A':>4} {'W':>3} {'R':>4} {'U':>4} {'err':>3}  {'acc.acc':>7} {'cover':>6} {'review':>6} {'silent':>6}")
        for v, r in m["variants"].items():
            f = lambda x: "  n/a " if x is None else f"{x:6.1%}"
            print(f"{v:4} {r['N']:4} {r['A']:4} {r['W']:3} {r['R']:4} {r['U']:4} {r['processing_errors']:3}  "
                  f"{f(r['accepted_accuracy']):>7} {f(r['coverage'])} {f(r['review_share'])} {f(r['silent_error_share'])}")
    (Path(a.out) / f"{stamp}-{kind}-report.json").write_text(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
