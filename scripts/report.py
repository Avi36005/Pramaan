"""Experiment report from per-case decisions + stored raw reads (run AFTER predictions exist).

  python scripts/report.py DECISIONS_DIR GOLD.jsonl RAW_READS.jsonl [--cost-usd X] [--label NAME] [--json OUT]

Per variant: N, accepted, wrong accepted, accepted accuracy (Wilson 95% CI), coverage, review, abstain,
silent error rate (Wilson 95% CI), correct-automated share, model calls per page.
Latency p50/p95 per model call, and cost per 1,000 pages when --cost-usd is given.
Risk-coverage curve for V3 (risk threshold sweep over the stored risk scores) and the V3 operating point
at the coverage of each baseline, so variants are compared at matched coverage.
"""
import argparse
import json
import math
from pathlib import Path

VARIANTS = ("B0", "B1", "V1", "V2", "V3")
CALLS = {"B0": ("B0",), "B1": ("B1",), "V1": ("B1",), "V2": ("B1", "R1", "A1"), "V3": ("B0", "B1", "R1", "A1")}


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def load(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("decisions_dir"); ap.add_argument("gold"); ap.add_argument("raw")
    ap.add_argument("--cost-usd", type=float); ap.add_argument("--label", default="")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    gold = {(g["id"], g["task"]): g for g in load(a.gold)}
    raw = load(a.raw)
    by_page = {}
    for r in raw:
        by_page.setdefault(r["id"], []).append(r)
    out = {"label": a.label, "variants": {}}
    n_pages = None
    for v in VARIANTS:
        p = Path(a.decisions_dir) / f"decisions_{v}.jsonl"
        if not p.exists():
            continue
        ds = load(p)
        N = len(ds); n_pages = N
        acc = [d for d in ds if d["status"] == "accept"]
        right = sum(1 for d in acc if gold[(d["id"], d["task"])]["kind"] == "answerable"
                    and d.get("minor") == gold[(d["id"], d["task"])]["minor"])
        W = len(acc) - right
        R = sum(1 for d in ds if d["status"] == "review"); U = sum(1 for d in ds if d["status"] == "abstain")
        calls = sum(1 for rr in raw if rr["prompt_id"].split("_")[0] in CALLS[v])
        out["variants"][v] = {
            "N": N, "accepted": len(acc), "wrong_accepted": W,
            "accepted_accuracy": round(right / len(acc), 4) if acc else None,
            "accepted_accuracy_ci95": wilson(right, len(acc)),
            "coverage": round(len(acc) / N, 4), "review_rate": round(R / N, 4), "abstain_rate": round(U / N, 4),
            "silent_error_rate": round(W / N, 4), "silent_error_ci95": wilson(W, N),
            "correct_automated": round(right / N, 4), "model_calls_per_page": round(calls / N, 3)}
    lat = sorted(r["elapsed_s"] for r in raw if r.get("elapsed_s"))
    if lat:
        out["latency_s_per_call"] = {"p50": round(lat[len(lat) // 2], 2), "p95": round(lat[int(0.95 * (len(lat) - 1))], 2),
                                     "calls": len(lat)}
    if a.cost_usd is not None and n_pages:
        out["gpu_cost_usd"] = a.cost_usd
        out["usd_per_1000_pages"] = round(a.cost_usd / n_pages * 1000, 2)
    # risk-coverage curve for V3 from stored risks (V2-accepted items have a risk; others are routed)
    v3p = Path(a.decisions_dir) / "decisions_V3.jsonl"
    v2p = Path(a.decisions_dir) / "decisions_V2.jsonl"
    if v3p.exists() and v2p.exists():
        v2 = {(d["id"], d["task"]): d for d in load(v2p)}
        items = []
        for d in load(v3p):
            k = (d["id"], d["task"])
            if v2[k]["status"] == "accept" and d.get("risk") is not None:
                g = gold[k]
                items.append((float(d["risk"]), g["kind"] == "answerable" and v2[k].get("minor") == g["minor"]))
        N = len(load(v3p))
        curve = []
        for t in sorted({0.0} | {r for r, _ in items}):
            sel = [ok for r, ok in items if r <= t + 1e-9]
            if sel:
                curve.append({"threshold": round(t, 4), "coverage": round(len(sel) / N, 4),
                              "accepted": len(sel), "wrong": len(sel) - sum(sel),
                              "accepted_accuracy": round(sum(sel) / len(sel), 4)})
        out["risk_coverage_curve_V3"] = curve
        matched = {}
        for b in ("B0", "B1", "V1"):
            if b in out["variants"]:
                cov = out["variants"][b]["coverage"]
                pts = [c for c in curve if c["coverage"] <= cov + 1e-9]
                if pts:
                    best = max(pts, key=lambda c: c["coverage"])
                    matched[b] = {"baseline_coverage": cov, "baseline_wrong": out["variants"][b]["wrong_accepted"],
                                  "V3_coverage": best["coverage"], "V3_wrong": best["wrong"]}
        out["matched_coverage"] = matched
    txt = json.dumps(out, indent=1)
    if a.json:
        Path(a.json).write_text(txt)
    print(f"== {a.label}")
    print(f"{'var':4} {'N':>4} {'acc':>4} {'wrong':>5} {'acc_acc':>8} {'95%CI':>15} {'cover':>6} {'review':>6} {'abst':>5} {'silent':>7} {'calls/p':>7}")
    for v, r in out["variants"].items():
        ci = r["accepted_accuracy_ci95"]
        print(f"{v:4} {r['N']:>4} {r['accepted']:>4} {r['wrong_accepted']:>5} {str(r['accepted_accuracy']):>8} "
              f"{str(ci[0]) + '-' + str(ci[1]) if ci[0] is not None else '-':>15} {r['coverage']:>6} {r['review_rate']:>6} "
              f"{r['abstain_rate']:>5} {r['silent_error_rate']:>7} {r['model_calls_per_page']:>7}")
    for k in ("latency_s_per_call", "gpu_cost_usd", "usd_per_1000_pages", "matched_coverage"):
        if k in out:
            print(k, out[k])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
