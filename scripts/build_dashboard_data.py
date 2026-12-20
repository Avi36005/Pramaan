#!/usr/bin/env python3
"""Build the static evidence-dashboard bundle from FROZEN results only (no model calls, no network).

  python scripts/build_dashboard_data.py            # -> dashboard/public/data/{bundle.json,pages/*.jpg}

Every model output in the bundle is copied verbatim from a stored Patram 1.5 read (raw.jsonl of a frozen run).
Arithmetic panels are recomputed by the frozen verifier (pramaan.verify.reconcile) from those outputs.
Ground truth comes from the synthetic generator's gold file and is shown only as "answer key".
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from PIL import Image

from pramaan.money import parse_amount
from pramaan.parse import ParseError, parse_structured
from pramaan.verify import reconcile, relabel_due_rows

RES, DATA = ROOT / "results", ROOT / "data" / "built"
OUT = ROOT / "dashboard" / "public" / "data"
VARIANTS = ("B0", "B1", "V1", "V2", "V3")
SETS = {"stress_fresh": "v4-stress_fresh", "intl_fresh": "v4-intl_fresh"}
FEATURED = {
    "caught": "3e940d4e338e",      # photocopy misread, accepted by v3 code, sent to review by v4
    "failure": "id39f9340d35",     # paid in full, v4 accepted -42,102.00 (answer key 0)
}
RUNS = [  # (version, analysis group, name in analysis.json, label, kind)
    ("v4", "v4_fresh", "stress_fresh_v4", "Stress · fresh", "headline"),
    ("v4", "v4_fresh", "intl_fresh_v4", "International · fresh", "headline"),
    ("v3 code", "v4_fresh", "stress_fresh_v3code", "Stress · fresh (v3 code, same reads)", "comparison"),
    ("v3 code", "v4_fresh", "intl_fresh_v3code", "International · fresh (v3 code, same reads)", "comparison"),
    ("v3", "v3_frozen", "intl_heldout", "International · held-out", "earlier"),
    ("v3", "v3_frozen", "stress_test", "Stress · test", "earlier"),
    ("v3", "v3_frozen", "invoice_totals", "Hyperbots Invoice Totals", "exploratory"),
    ("v3", "v3_frozen", "invoice_extraction", "Hyperbots Invoice Extraction (invoice total)", "earlier"),
    ("v2", "frozen_v2", "stress_test", "Stress · test", "earlier"),
    ("v2", "frozen_v2", "invoice_totals_v2", "Hyperbots Invoice Totals", "exploratory"),
    ("v1", "frozen_v2", "invoice_totals_v1", "Hyperbots Invoice Totals", "pre-registered"),
    ("v2", "frozen_v2", "invoice_extraction", "Hyperbots Invoice Extraction (invoice total)", "earlier"),
]


def load(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def arithmetic(output: str | None, task: str = "payable_now") -> dict | None:
    """Parse a structured Patram output and run the frozen verifier's two equations on it."""
    try:
        s = parse_structured(output)
    except ParseError as e:
        return {"parse_error": str(e)}
    rows = relabel_due_rows(s.rows) if s.rows else s.rows
    items = []
    for r in rows:
        a = parse_amount(r.amount)
        items.append({"label": r.label, "raw": r.amount, "role": r.role, "minor": a.minor, "unit": a.unit,
                      "problem": a.problem})
    pay = [i for i in items if i["role"] == "payable_now" and i["minor"] is not None]
    res = {"state": s.state, "rows": items, "printed_payable": pay[0]["minor"] if pay else None}
    if pay:
        res.update(reconcile(rows, task, pay[0]["minor"]))
    else:
        # no payable row printed: the total equation can still be checked (the verifier does the same)
        tot = [i for i in items if i["role"] == "invoice_total" and i["minor"] is not None]
        if len(tot) == 1:
            res["total_check"] = reconcile(rows, "invoice_total", tot[0]["minor"])["total_check"]
        res["no_payable_row"] = True
    return res


def page_image(src: Path, dst: Path) -> None:
    im = Image.open(src).convert("L")
    w = 1000
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=62, optimize=True, progressive=True)
    dst.write_bytes(buf.getvalue())


def outcome(d: dict, g: dict) -> str:
    if d["status"] == "accept":
        return "correct_accept" if g["kind"] == "answerable" and d.get("minor") == g["minor"] else "wrong_accept"
    return d["status"]


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "pages").mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("ha", ROOT / "scripts" / "heldout_analysis.py")
    ha = importlib.util.module_from_spec(spec); spec.loader.exec_module(ha)

    for ds in SETS:
        shutil.copyfile(ROOT / "docs/track3" / ds / "tradeoff.svg", OUT / f"{ds}.svg")
    runs = []
    for version, group, name, label, kind in RUNS:
        e = {x["name"]: x for x in json.loads((RES / group / "analysis.json").read_text())}[name]
        runs.append({"version": version, "group": group, "name": name, "label": label, "kind": kind, "N": e["N"],
                     "kinds": e["kinds"],
                     "variants": {v: {k: x.get(k) for k in ("accepted", "wrong_accepted", "review", "abstain",
                                                           "coverage", "accepted_accuracy", "accepted_accuracy_ci95",
                                                           "silent_error_rate", "silent_error_ci95")}
                                  for v, x in e["variants"].items()},
                     "paired": e["paired_wrong_accept_tests"]})

    cases = []
    for ds, rdir in SETS.items():
        base = RES / "v4_fresh" / rdir
        gold = {g["id"]: g for g in load(DATA / ds / "gold.jsonl")}
        dec = {v: {d["id"]: d for d in load(base / "decisions_v4" / f"decisions_{v}.jsonl")} for v in VARIANTS}
        v3c = {d["id"]: d for d in load(base / "decisions_v3code" / "decisions_V3.jsonl")}
        reads: dict[str, list] = {}
        for r in load(base / "decisions_v4" / "raw.jsonl"):
            reads.setdefault(r["id"], []).append(r)
        inputs = {r["id"]: r for r in load(DATA / ds / "inputs.jsonl")}
        for pid, g in gold.items():
            rr = reads.get(pid, [])
            by = {r["prompt_id"].split(".")[0].split("_")[0]: r for r in rr}
            d4 = dec["V3"][pid]
            o4, o3 = outcome(d4, g), outcome(v3c[pid], g)
            page_image(DATA / ds / inputs[pid]["path"], OUT / "pages" / f"{pid}.jpg")
            src = DATA / ds / inputs[pid]["path"]
            with Image.open(src) as im:
                dimensions = im.size
            original = None
            if pid in {"012c1816ba5c", "227072b66671", "114dc10c5a3e", *FEATURED.values()} or any(r["crop"] for r in rr):
                shutil.copyfile(src, OUT / "pages" / f"{pid}.png")
                original = f"data/pages/{pid}.png"
            cases.append({
                "dimensions": dimensions, "original": original,
                "id": pid, "set": ds, "image": f"data/pages/{pid}.jpg", "page_sha256": inputs[pid]["file_sha256"],
                "answer_key": {k: g.get(k) for k in ("kind", "minor", "unit", "scenario", "corruption", "family", "locale")},
                "decisions": {v: {k: dec[v][pid].get(k) for k in ("status", "minor", "unit", "reason_codes", "risk", "candidates")}
                              for v in VARIANTS},
                "v3code": {k: v3c[pid].get(k) for k in ("status", "minor", "unit", "reason_codes", "risk", "candidates")},
                "outcome": o4, "outcome_v3code": o3,
                "caught_by_v4": o3 == "wrong_accept" and o4 != "wrong_accept",
                "needless_review": g["kind"] == "answerable" and o4 in ("review", "abstain")
                                   and dec["B0"][pid]["status"] == "accept" and dec["B0"][pid].get("minor") == g["minor"],
                "reads": [{"prompt": r["prompt_id"], "crop": r["crop"], "output": r["output"], "error": r["error"],
                           "elapsed_s": round(r["elapsed_s"], 2) if r.get("elapsed_s") else None,
                           "new_tokens": r.get("new_tokens"), "truncated": r.get("truncated")} for r in rr],
                "arithmetic": {"B1": arithmetic(by["B1"]["output"]) if "B1" in by else None,
                               "A2": arithmetic(by["A2"]["output"]) if "A2" in by else None},
            })
    first = load(RES / "v4_fresh" / "v4-stress_fresh" / "decisions_v4" / "raw.jsonl")[0]
    pol = json.loads((ROOT / "policies" / "policy-v4.json").read_text())
    bundle = {
        "label": "Genuine stored Patram 1.5 outputs, replayed through frozen v4 code. Synthetic invoices. Not a live model.",
        "provenance": {"model": first["model"], "revision": first["revision"], "decoding": first["decoding"],
                       "gpu": first["versions"].get("gpu"), "torch": first["versions"].get("torch"),
                       "transformers": first["versions"].get("transformers"),
                       "policy": "policy-v4", "policy_sha256": sha(ROOT / "policies" / "policy-v4.json"),
                       "threshold": pol.get("threshold"), "calibration_accepted": pol.get("accepted_at_threshold"),
                       "spend_usd_total": 7.67, "spend_note": "Total Modal spend for all Patram runs (v1–v4), credits only."},
        "featured": FEATURED, "runs": runs, "cases": sorted(cases, key=lambda c: (c["set"], c["id"])),
    }
    (OUT / "bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")))
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"{len(cases)} cases, {len(runs)} runs, bundle {size / 1e6:.1f} MB -> {OUT}")
    for k, pid in FEATURED.items():
        c = next(c for c in cases if c["id"] == pid)
        print(k, pid, c["outcome_v3code"], "->", c["outcome"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
