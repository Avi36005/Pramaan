#!/usr/bin/env python3
"""Score stored reads. No GPU.   python scripts/fields/score.py READS.jsonl GOLD.jsonl [OUT.json]"""
import json, random, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pramaan.fields import FIELDS, decide, norm, parse

load = lambda p: {d["id"]: d for d in map(json.loads, Path(p).read_text().splitlines())}
R, G = load(sys.argv[1]), load(sys.argv[2])
if set(R) != set(G): raise SystemExit(f"reads and answers differ: {len(set(G) - set(R))} pages missing, {len(set(R) - set(G))} extra")


def plain(rd):
    d = parse(rd["full"]); return {k: {"status": "accept" if (v := norm(t, d.get(k))) is not None else "abstain", "value": v, "reasons": []} for k, t in FIELDS.items()}


SYS = {"Plain Patram": None, "Pramaan Fields": ("agree", "checks"), "without second reads": ("checks",), "without printed checks": ("agree",), "with page-quality rule": ("agree", "checks", "quality")}
rep = {}
for name, use in SYS.items():
    rec = []
    for i, r in R.items():
        rd = {v: (x["output"] if not x["error"] else None) for v, x in zip(r["views"], r["reads"])}
        for k, x in (plain(rd) if use is None else decide(rd, good_page=not r["quality"]["flags"], use=use)).items():
            g = G[i]["gold"][k]; rec.append((i, k, G[i].get("damage"), x["status"], x["status"] == "accept" and x["value"] != g, g, x["value"], x["reasons"], g is None))
    def summ(z):
        printed = [q for q in z if not q[8]]; acc = [q for q in z if q[3] == "accept"]; w = sum(q[4] for q in z)
        return {"fields": len(z), "printed": len(printed), "accepted": len(acc), "wrong_accepts": w, "accuracy_accepted": round(1 - w / len(acc), 5) if acc else None,
                "accepted_share_of_printed": round(sum(q[3] == "accept" for q in printed) / len(printed), 4) if printed else None, "wrong_per_1000_fields": round(1000 * w / len(z), 2)}
    s = summ(rec); by = defaultdict(list); [by[q[0]].append(q[4]) for q in rec]; ids = sorted(by); rng = random.Random(0)
    b = sorted(1000 * sum(sum(by[rng.choice(ids)]) for _ in ids) / len(rec) for _ in range(2000)); s["wrong_per_1000_ci95_pages"] = [round(b[49], 2), round(b[1949], 2)]
    s["pages"] = len(ids); s["pages_with_a_wrong_accept"] = sum(any(v) for v in by.values())
    if name in ("Plain Patram", "Pramaan Fields"):
        s["by_field"] = {k: summ([q for q in rec if q[1] == k]) for k in FIELDS}; s["by_damage"] = {d: summ([q for q in rec if q[2] == d]) for d in sorted({q[2] for q in rec if q[2]})}
        s["wrong"] = [{"id": q[0], "field": q[1], "damage": q[2], "printed": q[5], "accepted": q[6]} for q in rec if q[4]]
        why = defaultdict(int); [why.__setitem__("+".join(q[7]), why["+".join(q[7])] + 1) for q in rec if q[3] == "review"]; s["review_reasons"] = dict(sorted(why.items(), key=lambda x: -x[1])[:15])
    rep[name] = s
    print(f"{name:24} accepted {s['accepted']:5} ({100 * s['accepted_share_of_printed']:.1f}% of printed)  wrong {s['wrong_accepts']:3}  accuracy {100 * (s['accuracy_accepted'] or 0):.2f}%  wrong/1000 {s['wrong_per_1000_fields']} {s['wrong_per_1000_ci95_pages']}")
if len(sys.argv) > 3: Path(sys.argv[3]).write_text(json.dumps(rep, indent=1, ensure_ascii=False))
