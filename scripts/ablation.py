"""Component ablation from stored reads (offline, no model calls). Run AFTER predictions exist.

  python scripts/ablation.py DECISIONS_DIR GOLD.jsonl RAW.jsonl [--usd-per-call X]

Each configuration is derived deterministically from the stored per-page decisions:
  B1 structure only      | +arithmetic (V1)     | +audit only (V2 without crop re-read)
  +crop re-read only     | V2 (both)            | V3 (V2 + calibrated risk routing)
For each: accepted, wrong, correct-automated, extra model calls over B1, and GPU dollars per wrong
answer removed relative to B1 (using the measured cost per call).
"""
import argparse
import json
from pathlib import Path


def load(p):
    return {(d["id"], d["task"]): d for d in (json.loads(l) for l in Path(p).read_text().splitlines() if l.strip())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("decisions_dir"); ap.add_argument("gold"); ap.add_argument("raw")
    ap.add_argument("--usd-per-call", type=float, default=0.0011)
    a = ap.parse_args(argv)
    D = Path(a.decisions_dir)
    gold = load(a.gold)
    b1, v1, v2, v3 = (load(D / f"decisions_{v}.jsonl") for v in ("B1", "V1", "V2", "V3"))
    raw = [json.loads(l) for l in Path(a.raw).read_text().splitlines() if l.strip()]
    extra = {}
    for r in raw:
        p = r["prompt_id"].split("_")[0]
        if p in ("R1", "A1", "B0"):
            extra.setdefault(r["id"], set()).add(p)

    def mix(base, over, use):
        return {k: (over[k] if use(k) else base[k]) for k in base}
    used_audit = lambda k: "A1" in extra.get(k[0], set())
    used_crop = lambda k: "R1" in extra.get(k[0], set())
    configs = {
        "B1 structure only": (b1, set()),
        "+arithmetic (V1)": (v1, set()),
        "+audit only": (mix(v1, v2, used_audit), {"A1"}),
        "+crop re-read only": (mix(v1, v2, used_crop), {"R1"}),
        "V2 = arithmetic+audit+crop": (v2, {"A1", "R1"}),
        "V3 = V2 + risk routing": (v3, {"A1", "R1", "B0"}),
    }

    def score(dec):
        acc = [k for k, d in dec.items() if d["status"] == "accept"]
        right = sum(1 for k in acc if gold[k]["kind"] == "answerable" and dec[k].get("minor") == gold[k]["minor"])
        return len(acc), len(acc) - right, right
    N = len(b1)
    A0, W0, R0 = score(b1)
    print(f"{'configuration':30} {'acc':>4} {'wrong':>5} {'correct_auto':>12} {'extra_calls':>11} {'usd_per_error_removed':>21}")
    rows = []
    for name, (dec, kinds) in configs.items():
        A, W, R = score(dec)
        calls = sum(1 for r in raw if r["prompt_id"].split("_")[0] in kinds)
        usd = calls * a.usd_per_call
        Wb = score(v1)[1] if name.startswith(("+audit", "+crop")) else W0  # marginal over V1 for single add-ons
        per = (usd / (Wb - W)) if Wb > W and calls else None
        rows.append({"config": name, "accepted": A, "wrong": W, "correct_automated": R, "extra_calls": calls,
                     "extra_usd": round(usd, 4), "usd_per_error_removed": round(per, 4) if per else None})
        print(f"{name:30} {A:>4} {W:>5} {R / N:>12.3f} {calls:>11} {str(round(per, 4)) if per else '-':>21}")
    Path(D / "ablation.json").write_text(json.dumps({"N": N, "rows": rows}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
