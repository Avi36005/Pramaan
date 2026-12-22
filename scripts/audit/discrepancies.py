"""Exploratory subgroup recount of the frozen 480-page test. Standard library only, no project imports.

  python scripts/audit/discrepancies.py           # recount and compare with the saved report; exit 1 on any difference
  python scripts/audit/discrepancies.py --write   # save results/evaluation_audit/discrepancies.json

These questions were asked after the results were known. They explain the result; they are not a planned test.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/evaluation_audit/discrepancies.json"
SETS = {"indian": "stress_fresh", "international": "intl_fresh"}
STAGES = {"direct": ("v4", "B0"), "structured": ("v4", "B1"), "arithmetic": ("v4", "V1"), "audit_v3": ("v3code", "V3"), "v4": ("v4", "V3")}


def rows(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def wrong(d, g):
    return d["status"] == "accept" and (g["kind"] != "answerable" or d["minor"] != g["minor"])


def count(pages, decisions):
    ds = [(decisions[g["id"]], g) for g in pages]
    acc, bad = sum(d["status"] == "accept" for d, _ in ds), sum(wrong(d, g) for d, g in ds)
    return {"pages": len(ds), "accepted": acc, "correct": acc - bad, "wrong": bad,
            "review": sum(d["status"] == "review" for d, _ in ds), "abstain": sum(d["status"] == "abstain" for d, _ in ds)}


def money(pages, decisions):
    """Signed gaps on pages with one valid answer, by currency, in minor units. Currencies are never added together."""
    out = {}
    for g in pages:
        d = decisions[g["id"]]
        if g["kind"] == "answerable" and wrong(d, g):
            c = out.setdefault(g["unit"], {"overstated_pages": 0, "overstated_minor": 0, "understated_pages": 0, "understated_minor": 0, "entries": []})
            gap = d["minor"] - g["minor"]
            k = "overstated" if gap > 0 else "understated"
            c[k + "_pages"] += 1
            c[k + "_minor"] += abs(gap)
            c["entries"].append({"id": g["id"], "condition": g["corruption"], "printed_minor": g["minor"], "accepted_minor": d["minor"], "gap_minor": gap})
    return out


def build():
    gold, dec = [], {s: {} for s in STAGES}
    for name, ds in SETS.items():
        gold += [{**g, "set": name} for g in rows(ROOT / f"data/built/{ds}/gold.jsonl")]
        for s, (code, stage) in STAGES.items():
            dec[s].update({d["id"]: d for d in rows(ROOT / f"results/v4_fresh/v4-{ds}/decisions_{code}/decisions_{stage}.jsonl")})
    answerable = [g for g in gold if g["kind"] == "answerable"]
    groups = {
        "all": gold,
        "answerable": answerable,
        "payable_differs_from_total": [g for g in answerable if g["minor"] != g["invoice_total"]],
        "indian_photocopies": [g for g in gold if g["set"] == "indian" and g["corruption"] == "photocopy"],
        "indian_answerable": [g for g in answerable if g["set"] == "indian"],
        "international_answerable": [g for g in answerable if g["set"] == "international"],
    }
    return {"label": "Exploratory subgroup analysis, chosen after the results were known. Synthetic invoices. Not money saved.",
            "groups": {k: {s: count(v, dec[s]) for s in STAGES} for k, v in groups.items()},
            "discrepancies": {k: {s: money(groups[k], dec[s]) for s in ("direct", "v4")}
                              for k in ("indian_photocopies", "indian_answerable", "international_answerable")}}


def main(argv=None):
    r = build()
    if "--write" in (sys.argv[1:] if argv is None else argv):
        OUT.write_text(json.dumps(r, indent=1) + "\n")
    for k, v in r["groups"].items():
        print(f"{k:28} {v['direct']['pages']:3} pages · " + " · ".join(f"{s} {c['accepted']}/{c['wrong']}" for s, c in v.items()))
    print("(accepted/wrong)\n")
    for k, v in r["discrepancies"].items():
        for s, by in v.items():
            for unit, c in by.items():
                print(f"{k:26} {s:7} {unit}  over {c['overstated_pages']} pages {c['overstated_minor'] / 100:,.2f}  under {c['understated_pages']} pages {c['understated_minor'] / 100:,.2f}")
    ok = OUT.exists() and json.loads(OUT.read_text()) == r
    print("\nMATCHES THE SAVED REPORT" if ok else "\nDIFFERS FROM THE SAVED REPORT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
