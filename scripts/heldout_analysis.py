"""Offline analysis of scored runs (no model calls). Reads stored decisions + gold only.

  python scripts/heldout_analysis.py OUT_DIR NAME=DECISIONS_DIR:GOLD.jsonl [NAME=...]

Writes OUT_DIR/analysis.json, OUT_DIR/analysis.md and PNG charts:
- review and abstain rates reported separately, split by gold kind
- every stage vs V3 at matched coverage (V3 risk sweep); unreachable points stated, not extrapolated
- paired exact McNemar test on wrong-accepted pages between consecutive stages
- every wrong accepted page with reason codes and gold scenario/corruption
- unnecessary reviews: answerable pages that B0 got right but V3 did not accept, by reason code
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

VARIANTS = ("B0", "B1", "V1", "V2", "V3")


def load(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def mcnemar_exact(b, c):
    """Two-sided exact binomial test on discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return round(min(1.0, 2 * p), 6)


def value(d):
    """The value V3 holds: the decided value, else a single unambiguous candidate."""
    if d.get("minor") is not None:
        return d["minor"]
    c = d.get("candidates") or []
    return c[0] if len(set(c)) == 1 else None


def correct(d, g):
    return g["kind"] == "answerable" and d.get("minor") == g["minor"]


def correct_value(d, g):
    return g["kind"] == "answerable" and value(d) == g["minor"]


def analyse(name, ddir, gold_path):
    gold = {(g["id"], g["task"]): g for g in load(gold_path)}
    dec = {}
    for v in VARIANTS:
        p = Path(ddir) / f"decisions_{v}.jsonl"
        if p.exists():
            dec[v] = {(d["id"], d["task"]): d for d in load(p)}
    keys = sorted(next(iter(dec.values())))
    N = len(keys)
    out = {"name": name, "N": N, "kinds": dict(Counter(gold[k]["kind"] for k in keys)), "variants": {}}
    for v, D in dec.items():
        acc = [k for k in keys if D[k]["status"] == "accept"]
        W = [k for k in acc if not correct(D[k], gold[k])]
        rev = [k for k in keys if D[k]["status"] == "review"]
        abst = [k for k in keys if D[k]["status"] == "abstain"]
        out["variants"][v] = {
            "accepted": len(acc), "wrong_accepted": len(W), "coverage": round(len(acc) / N, 4),
            "accepted_accuracy": round(1 - len(W) / len(acc), 4) if acc else None,
            "accepted_accuracy_ci95": wilson(len(acc) - len(W), len(acc)),
            "silent_error_rate": round(len(W) / N, 4), "silent_error_ci95": wilson(len(W), N),
            "review": len(rev), "review_rate": round(len(rev) / N, 4),
            "abstain": len(abst), "abstain_rate": round(len(abst) / N, 4),
            "review_by_kind": dict(Counter(gold[k]["kind"] for k in rev)),
            "abstain_by_kind": dict(Counter(gold[k]["kind"] for k in abst)),
            "correct_automated": round((len(acc) - len(W)) / N, 4),
            "wrong_cases": [{"id": k[0], "pred": D[k].get("minor"), "gold": gold[k]["minor"], "kind": gold[k]["kind"],
                             "scenario": gold[k].get("scenario"), "corruption": gold[k].get("corruption"),
                             "reasons": D[k]["reason_codes"]} for k in W],
        }
    # paired tests between consecutive stages and each stage vs V3
    pairs = []
    order = [v for v in VARIANTS if v in dec]
    for a, b in list(zip(order, order[1:])) + [(v, "V3") for v in order if v not in ("V3",)]:
        wa = {k for k in keys if dec[a][k]["status"] == "accept" and not correct(dec[a][k], gold[k])}
        wb = {k for k in keys if dec[b][k]["status"] == "accept" and not correct(dec[b][k], gold[k])}
        pairs.append({"a": a, "b": b, "wrong_only_a": len(wa - wb), "wrong_only_b": len(wb - wa),
                      "p_exact_mcnemar": mcnemar_exact(len(wa - wb), len(wb - wa))})
    out["paired_wrong_accept_tests"] = [dict(t) for t in {json.dumps(p, sort_keys=True): p for p in pairs}.values()]
    # V3 risk sweep -> matched coverage
    curve = []
    if "V3" in dec:
        V3 = dec["V3"]; elig = [k for k in keys if V3[k].get("risk") is not None and value(V3[k]) is not None]
        # an accept at threshold t needs a value and risk <= t; V3 statuses other than accept with a value are review
        thresholds = sorted({V3[k]["risk"] for k in elig})
        for t in thresholds:
            acc = [k for k in elig if V3[k]["risk"] <= t and V3[k]["status"] in ("accept", "review")
                   and "AUDIT_CONFLICT" not in V3[k]["reason_codes"]]
            w = sum(1 for k in acc if not correct_value(V3[k], gold[k]))
            curve.append({"risk_threshold": t, "accepted": len(acc), "coverage": round(len(acc) / N, 4), "wrong": w})
        frozen = out["variants"]["V3"]
        matched = {}
        for v in order:
            if v == "V3":
                continue
            cov = out["variants"][v]["coverage"]
            pts = [c for c in curve if c["coverage"] <= cov + 1e-9]
            if frozen["coverage"] >= cov - 1e-9:
                pts = pts or [{"coverage": frozen["coverage"], "wrong": frozen["wrong_accepted"]}]
            best = max(pts, key=lambda c: c["coverage"]) if pts else None
            matched[v] = {"stage_coverage": cov, "stage_wrong": out["variants"][v]["wrong_accepted"],
                          "V3_frozen_coverage": frozen["coverage"], "V3_frozen_wrong": frozen["wrong_accepted"],
                          "V3_at_matched": best,
                          "note": None if frozen["coverage"] >= cov - 1e-9 else
                          "V3 frozen coverage is below this stage's; no extrapolation. Compare wrong per correct automated instead."}
        out["matched_coverage"] = matched
    out["risk_curve_note"] = ("Sweep relaxes only the risk threshold over pages V3 holds a value for; "
                              "hard blocks (audit conflict, missing value) never accept. Exploratory, not a frozen policy.")
    out["risk_curve_V3"] = curve
    # unnecessary reviews: answerable, B0 correct, V3 not accepted
    if "B0" in dec and "V3" in dec:
        un = [k for k in keys if gold[k]["kind"] == "answerable" and correct(dec["B0"][k], gold[k])
              and dec["V3"][k]["status"] != "accept"]
        clean = [k for k in un if gold[k].get("corruption", "clean") == "clean"]
        rc = Counter(c for k in un for c in dec["V3"][k]["reason_codes"])
        out["unnecessary_reviews"] = {
            "answerable_B0_correct_V3_not_accepted": len(un), "of_which_clean_corruption": len(clean),
            "status": dict(Counter(dec["V3"][k]["status"] for k in un)),
            "reason_codes": dict(rc.most_common()),
            "by_scenario": dict(Counter(gold[k].get("scenario") for k in un)),
            "by_corruption": dict(Counter(gold[k].get("corruption") for k in un)),
            "V3_value_was_correct": sum(1 for k in un if value(dec["V3"][k]) == gold[k]["minor"]),
            "ids": [k[0] for k in un],
        }
    return out


def charts(results, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for r in results:
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
        vs = list(r["variants"])
        se = [r["variants"][v]["silent_error_rate"] * 100 for v in vs]
        lo = [se[i] - r["variants"][v]["silent_error_ci95"][0] * 100 for i, v in enumerate(vs)]
        hi = [r["variants"][v]["silent_error_ci95"][1] * 100 - se[i] for i, v in enumerate(vs)]
        ax[0].bar(vs, se, yerr=[lo, hi], capsize=4, color="#4a6fa5")
        ax[0].set_ylabel("Wrong accepted, % of all pages (95% Wilson CI)")
        ax[0].set_title(f"{r['name']}: silent error by stage (N={r['N']})")
        for v in vs:
            x = r["variants"][v]
            ax[1].scatter(x["coverage"] * 100, x["silent_error_rate"] * 100, s=40, zorder=3)
            ax[1].annotate(v, (x["coverage"] * 100, x["silent_error_rate"] * 100), xytext=(4, 4), textcoords="offset points")
        if r.get("risk_curve_V3"):
            c = r["risk_curve_V3"]
            ax[1].plot([p["coverage"] * 100 for p in c], [p["wrong"] / r["N"] * 100 for p in c], "-", color="#999",
                       label="V3 risk-threshold sweep (exploratory)")
            ax[1].legend(fontsize=8)
        ax[1].set_xlabel("Coverage: % pages auto-accepted"); ax[1].set_ylabel("Wrong accepted, % of pages")
        ax[1].set_title("Risk vs coverage")
        fig.tight_layout(); fig.savefig(Path(out_dir) / f"{r['name']}_stages.png", dpi=160); plt.close(fig)
        fig, ax = plt.subplots(figsize=(7, 3.6))
        bottom = [0] * len(vs)
        for lab, key, col in (("accept, correct", None, "#3b8f5a"), ("accept, WRONG", "w", "#c0392b"),
                              ("Send for review", "review", "#e1a33b"), ("abstain", "abstain", "#888")):
            vals = []
            for v in vs:
                x = r["variants"][v]
                vals.append({None: x["accepted"] - x["wrong_accepted"], "w": x["wrong_accepted"],
                             "review": x["review"], "abstain": x["abstain"]}[key])
            ax.bar(vs, vals, bottom=bottom, label=lab, color=col)
            bottom = [b + v for b, v in zip(bottom, vals)]
        ax.set_ylabel("Pages"); ax.set_title(f"{r['name']}: outcome per stage"); ax.legend(fontsize=8, loc="lower left")
        fig.tight_layout(); fig.savefig(Path(out_dir) / f"{r['name']}_outcomes.png", dpi=160); plt.close(fig)


def md(results):
    L = []
    for r in results:
        L += [f"## {r['name']} (N={r['N']}, kinds {r['kinds']})", "",
              "| Stage | Accepted | Wrong | Acc. accuracy (95% CI) | Silent error (95% CI) | Review | Abstain |",
              "|---|---|---|---|---|---|---|"]
        for v, x in r["variants"].items():
            ci = x["accepted_accuracy_ci95"]; sc = x["silent_error_ci95"]
            L.append(f"| {v} | {x['accepted']} | {x['wrong_accepted']} | {x['accepted_accuracy']} ({ci[0]}–{ci[1]}) | "
                     f"{x['silent_error_rate']} ({sc[0]}–{sc[1]}) | {x['review']} ({x['review_rate']}) | {x['abstain']} ({x['abstain_rate']}) |")
        L += ["", "Paired exact McNemar on wrong-accepted pages:", ""]
        for t in r["paired_wrong_accept_tests"]:
            L.append(f"- {t['a']} vs {t['b']}: wrong only in {t['a']} {t['wrong_only_a']}, only in {t['b']} {t['wrong_only_b']}, p={t['p_exact_mcnemar']}")
        if r.get("matched_coverage"):
            L += ["", "Matched coverage (V3 risk sweep):", ""]
            for v, m in r["matched_coverage"].items():
                L.append(f"- {v}: coverage {m['stage_coverage']}, wrong {m['stage_wrong']} | V3 at ≤ that coverage: "
                         f"{m['V3_at_matched']} {('— ' + m['note']) if m['note'] else ''}")
        if r.get("unnecessary_reviews"):
            u = r["unnecessary_reviews"]
            L += ["", f"Unnecessary reviews (answerable, B0 right, V3 not accepted): {u['answerable_B0_correct_V3_not_accepted']} "
                  f"(clean scans {u['of_which_clean_corruption']}); V3's own value was right on {u['V3_value_was_correct']}.",
                  f"Reason codes: {u['reason_codes']}", f"By scenario: {u['by_scenario']}"]
        L += ["", "Wrong accepted (V2, V3):", ""]
        for v in ("V2", "V3"):
            for w in r["variants"].get(v, {}).get("wrong_cases", []):
                L.append(f"- {v} {w['id']}: pred {w['pred']} gold {w['gold']} ({w['kind']}, {w['scenario']}, {w['corruption']}) {w['reasons']}")
        L.append("")
    return "\n".join(L)


def main(argv):
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    res = []
    for spec in argv[1:]:
        name, rest = spec.split("=", 1); d, g = rest.split(":", 1)
        res.append(analyse(name, d, g))
    (out / "analysis.json").write_text(json.dumps(res, indent=1))
    (out / "analysis.md").write_text(md(res))
    charts(res, out)
    print(md(res))


if __name__ == "__main__":
    main(sys.argv[1:])
