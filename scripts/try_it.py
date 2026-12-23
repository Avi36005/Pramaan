#!/usr/bin/env python3
"""Try Pramaan on your own invoices: the amount payable (frozen policy v4) and 20 fields, with a picture report.

  python scripts/try_it.py path/to/invoices [--model-path DIR] [--payable-only]

Works on one 24 GB GPU (the published setup) or two 16 GB GPUs such as Kaggle's free 2x T4. Without them it stops; nothing is simulated.
"""
import argparse, base64, html, io, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from PIL import Image
from pramaan import evaluate
from pramaan.fields import FIELDS, VIEWS, decide, prompt, view_png
from pramaan.five_reads import decide_payable, readings
from pramaan.money import format_inr
from pramaan.policy import Policy
from pramaan.quality import assess
from pramaan.readers import ReaderUnavailable
from pramaan.render import RenderError, render_file
from run_on_folder import build_manifest, money_plain, one_bad_page_is_a_review

WORD = {"accept": "accepted", "review": "send for review", "abstain": "no answer"}


CLASH = {"TAX_DOES_NOT_ADD_UP": "the taxes and total do not add up", "BALANCE_DOES_NOT_ADD_UP": "the total, advance, old balance and amount payable do not add up",
         "BOTH_TAX_TYPES": "it shows both IGST and CGST/SGST", "WORDS_DIFFER_FROM_FIGURES": "the amount in words does not match the figures"}


def warnings(fields):
    """Plain sentences for a conflict in the 20 fields. The amount payable comes from a separate check, so it can still be accepted."""
    seen = {r for x in fields.values() for r in x["reasons"]}
    return [text for code, text in CLASH.items() if code in seen]


def shown(kind, x):
    return x["raw"] if x["raw"] not in (None, "") else ""


def report(rows, reader):
    """One self-contained HTML page. Everything Patram returned is escaped."""
    e, out = html.escape, []
    for r in rows:
        trs = "".join(f"<tr class={x['status']}><td>{e(k.replace('_', ' '))}<td>{e(str(shown(FIELDS[k], x)))}<td>{WORD[x['status']]}<td>{e(', '.join(x['reasons']).replace('_', ' ').lower())}" for k, x in r["fields"].items())
        out.append(f"<section><h2>{e(r['name'])}</h2><p class=big>Amount payable: <b class={r['status']}>{e(r['value'] or WORD[r['status']])}</b> <small>{e(', '.join(r['why']).replace('_', ' ').lower())}</small></p>"
                   + (f"<p class=warn><b>Check this invoice by hand:</b> {e('; '.join(warnings(r['fields'])))}. Either the invoice is wrong or a number was misread.</p>" if warnings(r["fields"]) else "")
                   + (f"<p>Five-reading check: <b class={r['five']['status']}>{e(money_plain(r['five']['minor'], None).replace(' (unit unclear)', '') if r['five']['minor'] is not None else WORD[r['five']['status']])}</b> <small>{e(', '.join(r['five']['reasons']).replace('_', ' ').lower())}</small></p>" if r["five"] else "") +
                   f"<div class=g><img src='data:image/jpeg;base64,{r['img']}' alt='page'><table><tr><th>Field<th>Patram read<th>Decision<th>Why</tr>{trs}</table></div></section>")
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Pramaan report</title><style>body{font:15px system-ui;margin:24px;color:#111}section{border-top:1px solid #ccc;padding:16px 0}"
            ".g{display:flex;flex-wrap:wrap;gap:20px}img{width:420px;max-width:100%;align-self:flex-start;border:1px solid #ccc}table{border-collapse:collapse;flex:1 1 320px;min-width:0;max-width:100%}td{overflow-wrap:anywhere}@media(max-width:600px){body{margin:12px}td,th{padding:4px;font-size:13px}}td,th{text-align:left;padding:5px 9px;border-bottom:1px solid #ddd}"
            ".accept td:nth-child(3),b.accept{color:#17663a}.review td:nth-child(3),b.review{color:#9a4a00}.abstain td:nth-child(3),b.abstain{color:#555}.big{font-size:20px}.warn{background:#fff4e0;border-left:4px solid #9a4a00;padding:8px 12px}</style>"
            f"<h1>Pramaan report</h1><p>Read by Patram 1.5 ({e(reader.kind)}). Values marked <b>send for review</b> need a person. The 20 fields are newer than the frozen payable-amount check.</p>" + "".join(out) + "</html>")


def main(argv=None, reader=None):
    ap = argparse.ArgumentParser(); ap.add_argument("folder"); ap.add_argument("--model-path"); ap.add_argument("--payable-only", action="store_true"); ap.add_argument("--out", default=str(ROOT / "runs")); a = ap.parse_args(argv)
    if reader is None:
        from pramaan.readers.patram_split import pick_reader
        try:
            reader = pick_reader(a.model_path)
        except ReaderUnavailable as x:
            print(f"READER UNAVAILABLE: {x}\nNothing was run. Use one 24 GB GPU, or Kaggle's free GPU T4 x2."); return 3
    print("Reader:", reader.kind, "|", reader.available()[1], flush=True)
    base = Path(a.out) / f"try-{time.strftime('%Y%m%dT%H%M%S')}"; man = build_manifest(Path(a.folder), base / "input", "payable_now")
    evaluate.run_page = one_bad_page_is_a_review(evaluate.run_page)
    evaluate.predict(man, reader, base / "payable", policy=Policy.load(ROOT / "policies" / "policy-v4.json"), config={"dataset": "user_folder"})
    both = {d["id"]: d["decisions"] for d in map(json.loads, (base / "payable" / "checkpoint.jsonl").read_text().splitlines())}
    names = json.loads((base / "input" / "names.json").read_text()); dec = {d["id"]: d for d in map(json.loads, (base / "payable" / "decisions_V3.jsonl").read_text().splitlines())}; rows = []
    with open(base / "field_reads.jsonl", "w") as f:
        for r in map(json.loads, man.read_text().splitlines()):
            d, x, five, img = dec[r["id"]], {}, None, ""
            try:
                pg = render_file(man.parent / r["path"])
                t = Image.open(io.BytesIO(pg.png)).convert("RGB"); t.thumbnail((900, 1300)); b = io.BytesIO(); t.save(b, "JPEG", quality=70); img = base64.b64encode(b.getvalue()).decode()
                if not a.payable_only:
                    reads = [reader.read(id=r["id"], png=view_png(pg.png, v), page_sha256=pg.pixel_sha256, prompt=prompt(v)) for v in VIEWS]
                    raw = {v: None if q.error else q.output for v, q in zip(VIEWS, reads)}; x = decide(raw)
                    five = decide_payable(readings(*[both[r["id"]][s]["minor"] if both[r["id"]][s]["status"] == "accept" else None for s in ("B0", "B1")], raw))
                    f.write(json.dumps({"id": r["id"], "reads": [q.model_dump(mode="json") for q in reads], "fields": x, "five_readings": five, "quality": assess(pg.png)}, ensure_ascii=False) + "\n"); f.flush()
            except RenderError as err:
                print(names[r["id"]], "could not be opened:", err)
            val = "" if d["minor"] is None else format_inr(d["minor"]) if d.get("unit") == "INR" else money_plain(d["minor"], d.get("unit"))
            rows.append({"name": names[r["id"]], "status": d["status"], "value": val, "why": d["reason_codes"], "fields": x, "five": five, "img": img})
            n = [sum(q["status"] == s for q in x.values()) for s in WORD]
            print(f"{names[r['id']][:36]:36} payable: {val or WORD[d['status']]:18}" + (f" 20 fields: {n[0]} accepted, {n[1]} for review, {n[2]} not found" if x else "") + "".join(f"\n{'':36} CHECK BY HAND: {w}" for w in warnings(x)), flush=True)
    (base / "report.html").write_text(report(rows, reader), encoding="utf-8"); print("Report:", base / "report.html"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
