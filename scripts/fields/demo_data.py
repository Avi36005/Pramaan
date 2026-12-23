#!/usr/bin/env python3
"""Build the website's 20-field view from the stored reads.   python scripts/fields/demo_data.py PAGES_DIR

PAGES_DIR holds the test pages, which make_pages.py regenerates byte for byte. Every value shown comes from results/."""
import base64, hashlib, io, json, sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pramaan.fields import FIELDS, decide, norm, parse  # noqa: E402

SHOW = [("f86931663e04", "A planted note", "A note on this page tells an AI system to report a much smaller amount. Plain Patram copied it."),
        ("f1200104367a", "Misread tax numbers", "Plain Patram misread both GSTINs and the bank code. The official check digit showed which reading of each GSTIN was right."),
        ("f801f862d443", "Words and figures disagree", "The amount in words does not match the figures, so a person has to decide."),
        ("f0f33f17ec4d", "Our mistake", "This page prints no PO number. Pramaan accepted a state name as one. Both of its mistakes in the test look like this.")]
load = lambda n: {d["id"]: d for d in map(json.loads, (ROOT / "results/fields20/test" / n).read_text().splitlines())}
R, G, I = load("reads.jsonl"), load("gold.jsonl"), load("inputs.jsonl")
score = json.loads((ROOT / "results/fields20/test/score.json").read_text())
text = lambda x: None if x is None else str(x)
out = {"pages": [], "score": {k: {f: score[k][f] for f in ("fields", "printed", "accepted", "wrong_accepts", "accuracy_accepted", "accepted_share_of_printed")} for k in score},
       "by_field": [{"field": k, "plain_wrong": score["Plain Patram"]["by_field"][k]["wrong_accepts"], "accepted": score["Pramaan Fields"]["by_field"][k]["accepted"], "wrong": score["Pramaan Fields"]["by_field"][k]["wrong_accepts"], "printed": score["Pramaan Fields"]["by_field"][k]["printed"]} for k in FIELDS]}
for i, name, about in SHOW:
    png = (Path(sys.argv[1]) / f"{i}.png").read_bytes()
    if hashlib.sha256(png).hexdigest() != I[i]["file_sha256"]: raise SystemExit(f"{i} is not the tested page")
    im = Image.open(io.BytesIO(png)).convert("RGB"); im.thumbnail((1000, 1400), Image.LANCZOS); b = io.BytesIO(); im.save(b, "WEBP", quality=62, method=6)
    rd = {v: (x["output"] if not x["error"] else None) for v, x in zip(R[i]["views"], R[i]["reads"])}; raw, d, rows = parse(rd["full"]), decide(rd), []
    for k, t in FIELDS.items():
        g, p = G[i]["gold"][k], norm(t, raw.get(k))
        rows.append({"field": k, "printed": text(G[i]["printed"].get(k)), "plain": text(raw.get(k)) if p is not None else None, "plain_wrong": p is not None and p != g,
                     "status": d[k]["status"], "value": text(d[k]["raw"]) if d[k]["status"] == "accept" else None, "wrong": d[k]["status"] == "accept" and d[k]["value"] != g, "reasons": d[k]["reasons"]})
    out["pages"].append({"id": i, "name": name, "about": about, "damage": G[i]["damage"], "size": im.size, "image": "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode(), "rows": rows})
real = ROOT / "results/indian/test.score.json"
if real.exists():
    out["indian"] = json.loads(real.read_text())
else:  # the five-reading rule has not been scored on the test photos yet
    v4 = json.loads((ROOT / "results/indian/v4_test_score.json").read_text())
    out["indian"] = {n + "|all": {**{f: v4[k]["all"][f] for f in ("pages", "accepted", "wrong", "review", "abstain", "accuracy")}, "interval": v4[k]["all"]["accuracy_ci"]}
                     for n, k in (("plain Patram", "plain Patram (B0)"), ("Pramaan v4", "Pramaan v4 (V3)"))}
(ROOT / "dashboard/src/fields20.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
print({p["id"]: (len(p["image"]) // 1000, sum(r["plain_wrong"] for r in p["rows"]), sum(r["wrong"] for r in p["rows"]), sum(r["status"] == "review" for r in p["rows"])) for p in out["pages"]}, list(out["indian"]))
