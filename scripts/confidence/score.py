#!/usr/bin/env python3
"""Patram's own confidence against Pramaan, from stored reads. No GPU.   python scripts/confidence/score.py [--write]

Follows results/confidence/PLAN.md, which was written before any page was read."""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from pramaan.fields import FIELDS, decide, norm, parse
from pramaan.parse import ParseError, parse_direct
from pramaan.verify import verify_direct

C = ROOT / "results/confidence"; MAX_WRONG = 0.01
load = lambda p: [json.loads(l) for l in Path(p).read_text().splitlines()]


def conf(r, a=0, b=None):
    """(lowest token probability, average log probability) of the tokens that overlap characters a..b."""
    b = len(r["text"]) if b is None else b; start = [0] + r["ends"][:-1]
    p = [l for s, e, l in zip(start, r["ends"], r["logp"]) if e > a and s < b]
    return (min(p), sum(p) / len(p)) if p else (-math.inf, -math.inf)


def payable(reads, gold):
    """One row per answer plain Patram gives: (lowest, average, wrong)."""
    out = []
    for r in reads:
        try: v = verify_direct(parse_direct(r["read"]["output"]), "payable_now") if not r["read"]["error"] else None
        except ParseError: v = None
        if v and v.status == "accept":
            g = gold[r["id"]]; out.append((*conf(r), not (g["kind"] == "answerable" and v.minor == g["minor"])))
    return out


def span(text, key):
    """Where the value of `key` sits in the JSON text."""
    i = text.find(f'"{key}"')
    if i < 0: return None
    i = text.find(":", i + len(key) + 2) + 1
    while i < len(text) and text[i].isspace(): i += 1
    try: _, e = json.JSONDecoder().raw_decode(text, i)
    except json.JSONDecodeError: return None
    q = text[i] == '"'
    return i + q, e - q


def fields(reads, gold):
    out = []
    for r in reads:
        d = parse(r["read"]["output"] if not r["read"]["error"] else None)
        for k, t in FIELDS.items():
            v = norm(t, d.get(k))
            if v is not None:
                s = span(r["text"], k); out.append((*(conf(r, *s) if s else (-math.inf, -math.inf)), v != gold[r["id"]]["gold"][k]))
    return out


def same_share(rows, n, j):
    """Wrong answers among the n most confident; ties at the edge count as an average."""
    s = sorted(rows, key=lambda r: -r[j]); cut = s[min(n, len(s)) - 1][j]
    sure = [r for r in s if r[j] > cut]; tie = [r for r in s if r[j] == cut]
    return sum(r[2] for r in sure) + sum(r[2] for r in tie) * (min(n, len(s)) - len(sure)) / len(tie)


def practice_cut(rows, j):
    """Loosest cut-off with at most 1% wrong among accepted, or None."""
    best = None; w = n = 0; s = sorted(rows, key=lambda r: -r[j])
    for i, r in enumerate(s):
        n += 1; w += r[2]
        if (i + 1 == len(s) or s[i + 1][j] < r[j]) and r[j] > -math.inf and w <= MAX_WRONG * n: best = r[j]
    return best


def compare(name, practice, test, ours_n, ours_w, total):
    res = {"pages_or_fields": total, "plain": {"accepted": len(test), "wrong": sum(r[2] for r in test)}, "pramaan": {"accepted": ours_n, "wrong": ours_w}, "confidence": {}}
    for j, how in enumerate(("lowest", "average")):
        c = practice_cut(practice, j); a = [r for r in test if c is not None and r[j] >= c]
        res["confidence"][how] = {"same_number_accepted_wrong": round(same_share(test, ours_n, j), 1),
                                  "practice_cut": None if c is None else {"probability": round(math.exp(c), 6), "log": c}, "accepted": len(a), "wrong": sum(r[2] for r in a)}
    print(f"\n{name}\n  plain Patram: {res['plain']['wrong']} wrong of {len(test)}\n  Pramaan: {ours_w} wrong of {ours_n}")
    for how, x in res["confidence"].items():
        print(f"  confidence ({how}): same number accepted, {x['same_number_accepted_wrong']} wrong of {ours_n}; practice cut-off, {x['wrong']} wrong of {x['accepted']}")
    return res


def main():
    D = ROOT / "data/built"; gold = lambda *s: {g["id"]: g for x in s for g in load(D / x / "gold.jsonl")}; rep = {}
    G = gold("stress_fresh", "intl_fresh"); GC = gold("stress_calibration", "intl_calib")
    T, P = (sum((load(C / f"payable_{s}.jsonl") for s in ss), []) for ss in (("stress_fresh", "intl_fresh"), ("stress_calibration", "intl_calib")))
    assert {r["id"] for r in T} == set(G) and len(T) == 480 and {r["id"] for r in P} == set(GC) and len(P) == 300
    V = ROOT / "results/v4_fresh"; ours = load(V / "v4-stress_fresh/decisions_v4/decisions_V3.jsonl") + load(V / "v4-intl_fresh/decisions_v4/decisions_V3.jsonl")
    acc = [d for d in ours if d["status"] == "accept"]; wrong = sum(not (G[d["id"]]["kind"] == "answerable" and G[d["id"]]["minor"] == d["minor"]) for d in acc)
    old = {r["id"]: r["output"] for x in ("stress", "intl") for r in load(V / f"v4-{x}_fresh/decisions_v4/raw.jsonl") if r["prompt_id"].startswith("B0")}
    rep["amount_payable"] = compare("Amount payable, 480 pages", payable(P, GC), payable(T, G), len(acc), wrong, 480)
    rep["amount_payable"]["answers_that_differ_from_the_stored_run"] = sum(old[r["id"]] != r["read"]["output"] for r in T)
    F = ROOT / "results/fields20"; g = {s: {x["id"]: x for x in load(F / s / "gold.jsonl")} for s in ("practice", "test")}
    R = {s: load(C / f"fields_{s}.jsonl") for s in g}; assert all({r["id"] for r in R[s]} == set(g[s]) for s in g)
    st = load(F / "test/reads.jsonl"); n = w = 0
    for r in st:
        for k, x in decide({v: (q["output"] if not q["error"] else None) for v, q in zip(r["views"], r["reads"])}, good_page=not r["quality"]["flags"], use=("agree", "checks")).items():
            if x["status"] == "accept": n += 1; w += x["value"] != g["test"][r["id"]]["gold"][k]
    rep["fields20"] = compare("20 GST fields, 4,000 fields", fields(R["practice"], g["practice"]), fields(R["test"], g["test"]), n, w, 4000)
    old = {r["id"]: r["reads"][0]["output"] for r in st}; rep["fields20"]["answers_that_differ_from_the_stored_run"] = sum(old[r["id"]] != r["read"]["output"] for r in R["test"])
    print("\nPages whose new text differs from the stored run:", rep["amount_payable"]["answers_that_differ_from_the_stored_run"], "of 480 and", rep["fields20"]["answers_that_differ_from_the_stored_run"], "of 200")
    f = C / "score.json"; text = json.dumps(rep, indent=1) + "\n"
    if "--write" in sys.argv: f.write_text(text)
    elif f.exists(): print("matches the published score.json:", f.read_text() == text); return int(f.read_text() != text)
    return 0


if __name__ == "__main__": raise SystemExit(main())
