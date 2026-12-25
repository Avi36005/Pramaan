#!/usr/bin/env python3
"""Try Pramaan on your own invoices: the amount payable (frozen policy v4) and 20 fields, with a picture report.

  python scripts/try_it.py path/to/invoices [--model-path DIR] [--payable-only]

Works on one 24 GB GPU (the published setup) or two 16 GB GPUs such as Kaggle's free 2x T4. Without them it stops; nothing is simulated.
"""
import argparse, base64, html, io, json, re, sys, time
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


CLASH = {"TAX_DOES_NOT_ADD_UP": "the tax rows and total do not add up", "BALANCE_DOES_NOT_ADD_UP": "the total, advance and old balance do not lead to the amount payable",
         "BOTH_TAX_TYPES": "it shows both IGST and CGST/SGST", "WORDS_DIFFER_FROM_FIGURES": "the amount in words does not match the figures"}
NAMES = {"plain": "Plain question", "structured": "Structured question", "page": "Whole-page read", "bottom": "Enlarged bottom part", "words": "Amount in words"}
HEAD = {"accept": "Accepted", "review": "Send to a person", "abstain": "No answer"}
SYMBOL = re.compile(r"₹|\brs\b|\binr\b|rupee|[$€£¥]|\b[A-Z]{3}\b", re.I)


def notes(fields):
    """Conflicts in the 20 fields. A note only: on 209 real photos such conflicts were common on correct amounts, because of discounts and misread tax rows."""
    seen = {r for x in fields.values() for r in x["reasons"]}
    return [text for code, text in CLASH.items() if code in seen]


def plain(minor, indian=False):
    return format_inr(minor).replace("₹", "") if indian else money_plain(minor, "").replace("(unit unclear)", "").strip()


def words_state_the_total_before_an_advance(v4, five, fields, got):
    """True when the words name the invoice total, and total - advance + old balance is exactly the amount that v4 and all four figure readings gave."""
    from pramaan.fields import norm
    if five["reasons"] != ["WORDS_DIFFER_FROM_FIGURES"] or five["agree"] != 4 or v4["status"] != "accept" or not fields:
        return False
    pay, total = fields["amount_payable"], fields["invoice_total"]
    return (pay["status"] == total["status"] == "accept" and "BALANCE_ADDS_UP" in pay["reasons"] and all(got[k] == v4["minor"] for k in ("plain", "structured", "page", "bottom"))
            and norm(FIELDS["amount_payable"], pay["raw"]) == v4["minor"] and norm(FIELDS["invoice_total"], total["raw"]) == got["words"])


def verdict(v4, five, fields=None, got=None):
    """One answer for the page. Five readings decide when the fields were read, otherwise v4. The other check can only hold an amount back."""
    main = five or v4
    status, minor = main["status"], main["minor"]
    if five:
        why = {"accept": f"{five['agree']} of 5 readings agree on this amount.", "abstain": "No reading found an amount."}.get(status) or {
            "NOT_A_POSITIVE_AMOUNT": "The amount is zero or negative.", "WORDS_DIFFER_FROM_FIGURES": "The amount in words differs from the figures.",
            "FEWER_THAN_3_READINGS_AGREE": f"Only {five['agree']} of 5 readings agree."}[five["reasons"][-1]]
    else:
        why = {"accept": "The readings and the printed sums agree.", "review": "The readings or the sums do not settle the amount.", "abstain": "No usable amount was found."}[status]
    if five and v4["minor"] and v4["minor"] > 0 and words_state_the_total_before_an_advance(v4, five, fields, got):
        status, minor, why = "accept", v4["minor"], "All 4 readings in figures agree, and the total, advance and old balance lead to this amount. The words state the total before that."
    if status == "accept" and minor < 0:
        status, why = "review", "The amount is negative."
    elif status == "accept" and v4["status"] == "accept" and v4["minor"] != minor:
        status, why = "review", "Our two checks accepted different amounts."
    elif status == "abstain" and v4["status"] == "accept":
        status, why = "review", "Only one of our two checks found an amount."
    return {"status": status, "minor": minor if status == "accept" else None, "why": why}


def as_printed(minor, fields, evidence):
    """The amount as Patram copied it from the page, if that text equals the accepted amount. Otherwise the plain number."""
    from pramaan.fields import norm
    raws = [x["raw"] for k in ("amount_payable", "invoice_total") if (x := fields.get(k))] + [e.get("raw") for e in evidence]
    text = next((str(r).strip() for r in raws if r and norm(FIELDS["amount_payable"], str(r)) == minor), None) or plain(minor)
    return text, bool(SYMBOL.search(text))


def shown(kind, x):
    return x["raw"] if x["raw"] not in (None, "") else ""


def words(codes):
    return ", ".join(codes).replace("_", " ").lower()


def report(rows, reader):
    """One self-contained HTML page. Everything Patram returned is escaped."""
    e, out = html.escape, []
    for r in rows:
        v = r["verdict"]
        trs = "".join(f"<tr class={x['status']}><td>{e(k.replace('_', ' '))}<td>{e(str(shown(FIELDS[k], x)))}<td>{WORD[x['status']]}<td>{e(words(x['reasons']))}" for k, x in r["fields"].items())
        n = notes(r["fields"]); lakh = bool(re.search(r"\d,\d\d,\d{3}", " ".join(str(x["raw"]) for x in r["fields"].values())))
        lines = [f"<li>{e(k)}: {e(plain(m, lakh)) if m is not None else 'nothing found'}" for k, m in r["readings"].items()]
        lines.append(f"<li>Main system, v4: {WORD[r['v4']['status']]}{' ' + e(plain(r['v4']['minor'], lakh)) if r['v4']['minor'] is not None else ''} <small>({e(words(r['v4']['reasons']))})</small>")
        out.append(f"<section><h2>{e(r['name'])}</h2><div class='v {v['status']}'><span>Amount payable</span><b>{e(r['value']) if v['status'] == 'accept' else HEAD[v['status']]}</b>"
                   f"<em>{HEAD['accept'] + '. ' if v['status'] == 'accept' else ''}{e(v['why'])}{'' if v['status'] != 'accept' or r['symbol'] else ' No currency sign was read.'}</em></div>"
                   + (f"<p class=note><b>Also look at the other figures:</b> {e('; '.join(n))}. This does not change the amount above. The invoice may be wrong, it may include a discount, or a number was misread.</p>" if n else "")
                   + f"<details><summary>How the amount was checked</summary><ul>{''.join(lines)}</ul></details>"
                   f"<div class=g><img src='data:image/jpeg;base64,{r['img']}' alt='page'>" + (f"<table><tr><th>Field<th>Patram read<th>Decision<th>Why</tr>{trs}</table>" if trs else "") + "</div></section>")
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Pramaan report</title><style>body{font:15px system-ui;margin:24px;color:#111;background:#fff}section{border-top:1px solid #ccc;padding:16px 0}"
            ".g{display:flex;flex-wrap:wrap;gap:20px;margin-top:14px}img{width:420px;max-width:100%;align-self:flex-start;border:1px solid #ccc}table{border-collapse:collapse;flex:1 1 320px;min-width:0;max-width:100%}td{overflow-wrap:anywhere}@media(max-width:600px){body{margin:12px}td,th{padding:4px;font-size:13px}}td,th{text-align:left;padding:5px 9px;border-bottom:1px solid #ddd}"
            ".accept td:nth-child(3){color:#17663a}.review td:nth-child(3){color:#9a4a00}.abstain td:nth-child(3){color:#555}"
            ".v{border-left:6px solid;padding:12px 16px;margin:10px 0;max-width:760px}.v span,.v b,.v em{display:block;font-style:normal}.v b{font-size:30px;line-height:1.25;overflow-wrap:anywhere}.v em,.v span{color:#333}.v.accept{border-color:#17663a;background:#eef7f1}.v.accept b{color:#17663a}.v.review{border-color:#9a4a00;background:#fff4e6}.v.review b{color:#9a4a00}.v.abstain{border-color:#777;background:#f3f3f3}"
            ".note{max-width:760px}details{max-width:760px}summary{cursor:pointer}</style>"
            f"<h1>Pramaan report</h1><p>Read by Patram 1.5 ({e(reader.kind)}). <b>Send to a person</b> means nobody should pay from this page before checking it. The 20 fields are a newer, separate check.</p>" + "".join(out) + "</html>")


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
            d, x, five, img, seen, got, failed = dec[r["id"]], {}, None, "", {}, {}, False
            try:
                pg = render_file(man.parent / r["path"])
                t = Image.open(io.BytesIO(pg.png)).convert("RGB"); t.thumbnail((900, 1300)); b = io.BytesIO(); t.save(b, "JPEG", quality=70); img = base64.b64encode(b.getvalue()).decode()
                if not a.payable_only:
                    reads = [reader.read(id=r["id"], png=view_png(pg.png, v), page_sha256=pg.pixel_sha256, prompt=prompt(v)) for v in VIEWS]
                    raw = {v: None if q.error else q.output for v, q in zip(VIEWS, reads)}; x = decide(raw)
                    got = readings(*[both[r["id"]][s]["minor"] if both[r["id"]][s]["status"] == "accept" else None for s in ("B0", "B1")], raw); five = decide_payable(got)
                    seen = {NAMES[k]: m for k, m in got.items()}
                    f.write(json.dumps({"id": r["id"], "reads": [q.model_dump(mode="json") for q in reads], "fields": x, "five_readings": five, "quality": assess(pg.png)}, ensure_ascii=False) + "\n"); f.flush()
            except (RenderError, ValueError, OSError) as err:  # one bad page must not lose the others
                failed, x, five, seen = True, {}, None, {}
                print(names[r["id"]], "could not be read fully:", err)
            v4 = {"status": d["status"], "minor": d["minor"], "reasons": d["reason_codes"]}; v = {"status": "review", "minor": None, "why": "This page could not be read fully."} if failed else verdict(v4, five, x, got)
            val, symbol = as_printed(v["minor"], x, d["evidence"]) if v["status"] == "accept" else ("", True)
            rows.append({"name": names[r["id"]], "verdict": v, "value": val, "symbol": symbol, "v4": v4, "readings": seen, "fields": x, "img": img})
            n = [sum(q["status"] == s for q in x.values()) for s in WORD]
            print(f"{names[r['id']][:36]:36} {HEAD[v['status']] + (': ' + val if val else ''):30}" + (f" 20 fields: {n[0]} accepted, {n[1]} for review, {n[2]} not found" if x else "") + f"\n{'':36} {v['why']}", flush=True)
    (base / "report.html").write_text(report(rows, reader), encoding="utf-8"); print("Report:", base / "report.html"); return 0


if __name__ == "__main__":
    raise SystemExit(main())
