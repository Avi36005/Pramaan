#!/usr/bin/env python3
"""Create 4 synthetic demo pages + TEST FIXTURE replies (not Patram output) for UI tests only."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pramaan.data import synth
from pramaan.render import render_bytes

out = ROOT / "fixtures" / "demo"; out.mkdir(parents=True, exist_ok=True)
def struct(rows, state="present", blank=False):
    rr = []
    for role, label, m in rows:
        amt = synth.inr_str(m, "indian")
        if role in ("advance", "payment", "credit"): amt = f"({amt})"
        if role == "payable_now" and blank: amt = None
        rr.append({"label": label, "amount": amt, "role": role})
    return json.dumps({"rows": rr, "state": state})
cases = [("correct", "famD", "advance", None), ("zero_due", "famD", "paid_full", None),
         ("disputed", "famD", "prior", "conflict"), ("missing", "famD", "multi", "blank_payable")]
replies = {}
for i, (name, fam, scen, vb) in enumerate(cases):
    b = synth.make_base(900000 + i, fam, scen)
    rows, note, blank = b.rows, None, False
    if vb:
        rows, note, blank, _, _ = synth.variant_b(b, vb, random.Random(i))
    img = synth.render(b, rows, note, blank)
    data = synth.png_bytes(img)
    (out / f"{name}.png").write_bytes(data)
    pay = [m for r, _, m in rows if r == "payable_now"]
    b0 = "UNKNOWN" if blank else ("CONFLICT" if len(pay) > 1 else "Rs. " + synth.inr_str(pay[0], "indian"))
    state = "missing" if blank else ("conflict" if len(pay) > 1 else "present")
    replies[render_bytes(data).pixel_sha256] = {"B0": b0, "B1": struct(rows, state, blank),
                                                "R1": "[]", "_label": "TEST FIXTURE (hand-built, not Patram)"}
(out / "replies.json").write_text(json.dumps(replies, indent=1))
print("wrote", len(replies), "fixture pages to", out)
