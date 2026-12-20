"""Fresh evaluation / replay / scoring. Blind predictions are written before any gold is opened.

Stages are separate operations:
  predict  : manifest + reader -> runs/<run_id>/raw.jsonl, decisions_<V>.jsonl (no gold access)
  score    : decisions + gold -> metrics.json, comparison.csv, failures.csv, curves (separate op)
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import platform
import time
from pathlib import Path

from . import prompts as P
from .pipeline import run_page
from .policy import Policy
from .render import RenderError, render_file
from .schemas import Decision, InputRow

VARIANTS = ("B0", "B1", "V1", "V2", "V3")


def manifest_sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def predict(manifest: Path, reader, out_dir: Path, *, policy: Policy | None, limit: int | None = None,
            resume: bool = False, config: dict | None = None) -> dict:
    manifest = Path(manifest)
    rows = [InputRow.model_validate_json(l) for l in manifest.read_text(encoding="utf-8").splitlines() if l.strip()]
    if limit:
        rows = rows[:limit]
    out_dir = Path(out_dir)
    cfg = {"manifest_sha256": manifest_sha(manifest), "reader": reader.kind,
           "revision": getattr(reader, "revision", None), "prompts": P.manifest(),
           "policy_sha256": policy.sha256 if policy else None, "limit": limit, **(config or {})}
    cfg_path = out_dir / "config.json"
    if out_dir.exists() and any(out_dir.iterdir()):
        if not resume:
            raise FileExistsError(f"{out_dir} exists; each run gets a new path (or --resume)")
        if json.loads(cfg_path.read_text()) != json.loads(json.dumps(cfg)):
            raise ValueError("resume rejected: configuration differs from the checkpoint")
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(cfg, indent=2, sort_keys=True))
    done = set()
    ck = out_dir / "checkpoint.jsonl"
    if resume and ck.exists():
        done = {json.loads(l)["id"] for l in ck.read_text().splitlines() if l.strip()}
    t0 = time.time()
    with open(out_dir / "raw.jsonl", "a") as raw_f, open(ck, "a") as ck_f:
        for r in rows:
            if r.id in done:
                continue
            path = manifest.parent / r.path
            try:
                page = render_file(path)
                if page.file_sha256 != r.file_sha256:
                    raise RenderError("FILE_DIGEST_MISMATCH")
                res = run_page(reader, r.id, r.task, page, policy=policy)
                decs, reads = res.decisions, res.reads
            except RenderError as e:
                decs = {v: Decision(id=r.id, task=r.task, status="review", reason_codes=("PROCESSING_ERROR", str(e)),
                                    variant=v, error=str(e), reader=reader.kind,
                                    test_fixture=not reader.publishable) for v in VARIANTS}
                reads = []
            raw_f.writelines(rd.model_dump_json() + "\n" for rd in reads)
            raw_f.flush()
            # atomic per-page checkpoint: decisions for all variants in one line
            ck_f.write(json.dumps({"id": r.id, "decisions": {k: d.model_dump(mode="json") for k, d in decs.items()}}) + "\n")
            ck_f.flush()
            os.fsync(ck_f.fileno())
    all_rows = [json.loads(l) for l in ck.read_text().splitlines() if l.strip()]
    for v in VARIANTS:
        with open(out_dir / f"decisions_{v}.jsonl", "w") as f:
            for row in all_rows:
                if v in row["decisions"]:
                    f.write(json.dumps(row["decisions"][v], ensure_ascii=False) + "\n")
    calls = sum(1 for l in (out_dir / "raw.jsonl").read_text().splitlines() if l.strip())
    summary = {"pages": len(all_rows), "model_calls": calls, "wall_s": round(time.time() - t0, 2),
               "reader": reader.kind, "fresh": reader.kind not in ("replay",),
               "test_fixture": not reader.publishable, "python": platform.python_version()}
    (out_dir / "predict_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def calibration_items(run_dir: Path, gold_path: Path) -> list[tuple[float, bool, bool]]:
    """(risk, V2 accepted, V2 correct) from a CALIBRATION split run only. Never a test split."""
    from .score import load_jsonl
    gold = {(g["id"], g["task"]): g for g in load_jsonl(gold_path)}
    v2 = {(d["id"], d["task"]): d for d in load_jsonl(run_dir / "decisions_V2.jsonl")}
    items = []
    for d in load_jsonl(run_dir / "decisions_V3.jsonl"):
        k = (d["id"], d["task"])
        acc = v2[k]["status"] == "accept"
        ok = acc and gold[k]["kind"] == "answerable" and v2[k]["minor"] == gold[k]["minor"]
        items.append((float(d.get("risk") if d.get("risk") is not None else 9.0), acc, ok))
    return items


def score_run(run_dir: Path, gold_path: Path, *, seed: int = 20261219, resamples: int = 2000) -> dict:
    from .score import bootstrap_diff, load_jsonl, outcomes, paired, rates
    gold = load_jsonl(gold_path)
    res, outs = {}, {}
    for v in VARIANTS:
        p = run_dir / f"decisions_{v}.jsonl"
        if not p.exists():
            continue
        outs[v] = outcomes(gold, load_jsonl(p))
        res[v] = rates(outs[v])
    comp = {}
    if "B1" in outs:
        for v in ("V1", "V2", "V3"):
            if v in outs:
                comp[f"{v}_vs_B1"] = {"paired": paired(outs["B1"], outs[v]),
                                      "silent_error_diff": bootstrap_diff(outs["B1"], outs[v], n=resamples, seed=seed),
                                      "coverage_diff": bootstrap_diff(outs["B1"], outs[v], "coverage", n=resamples, seed=seed)}
    if "B0" in outs and "V3" in outs:
        comp["V3_vs_B0"] = {"paired": paired(outs["B0"], outs["V3"]),
                            "silent_error_diff": bootstrap_diff(outs["B0"], outs["V3"], n=resamples, seed=seed)}
    summary = json.loads((run_dir / "predict_summary.json").read_text())
    metrics = {"run": str(run_dir.name), "gold_sha256": manifest_sha(gold_path), "variants": res,
               "comparisons": comp, "predict": summary,
               "label": "TEST FIXTURE - NOT PATRAM" if summary.get("test_fixture") else
                        ("REPLAY of stored Patram reads" if not summary.get("fresh") else "FRESH Patram run")}
    (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    with open(run_dir / "comparison.csv", "w", newline="") as f:
        w = csv.writer(f)
        keys = ["N", "A", "W", "R", "U", "processing_errors", "accepted_accuracy", "coverage", "review_share",
                "abstain_share", "silent_error_share", "correct_automated_share"]
        w.writerow(["variant"] + keys)
        for v, r in res.items():
            w.writerow([v] + [r[k] if not isinstance(r[k], float) else f"{r[k]:.4f}" for k in keys])
    with open(run_dir / "failures.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variant", "id", "kind", "status", "wrong_accept", "error"])
        for v, rows in outs.items():
            for r in rows:
                if r["wrong_accept"] or r["error"] or not r["right_route"]:
                    w.writerow([v, r["id"], r["kind"], r["status"], r["wrong_accept"], r["error"]])
    if "V3" in outs:
        risk_curve(run_dir, gold)
    return metrics


def risk_curve(run_dir: Path, gold: list[dict]) -> None:
    """Descriptive accepted-error vs coverage across the frozen grid (not used to choose anything)."""
    from .policy import GRID
    from .score import load_jsonl
    g = {(x["id"], x["task"]): x for x in gold}
    v2 = {d["id"]: d for d in load_jsonl(run_dir / "decisions_V2.jsonl")}
    v3 = load_jsonl(run_dir / "decisions_V3.jsonl")
    N = len(v3)
    pts = []
    for t in GRID:
        acc = [d for d in v3 if v2[d["id"]]["status"] == "accept" and (d.get("risk") or 1) <= t]
        W = sum(1 for d in acc if g[(d["id"], d["task"])]["minor"] != v2[d["id"]]["minor"])
        pts.append({"threshold": t, "coverage": len(acc) / N if N else None,
                    "accepted_error": W / len(acc) if acc else None, "A": len(acc), "W": W})
    (run_dir / "risk_coverage.json").write_text(json.dumps({"exploratory": True, "points": pts}, indent=2))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        xs = [p["coverage"] for p in pts if p["accepted_error"] is not None]
        ys = [p["accepted_error"] for p in pts if p["accepted_error"] is not None]
        plt.figure(figsize=(5, 3.5)); plt.plot(xs, ys, marker="o")
        plt.xlabel("coverage (A/N)"); plt.ylabel("accepted error (W/A)"); plt.title("Risk–coverage (descriptive)")
        plt.tight_layout(); plt.savefig(run_dir / "risk_coverage.png", dpi=150); plt.close()
    except ImportError:
        pass
