"""Second recomputation of the published evaluation, by the same team in separate code. Standard library only, no pramaan imports.

  python scripts/audit/recompute.py            # recompute, compare with published reports, exit 1 on any mismatch
  python scripts/audit/recompute.py --write    # also write results/evaluation_audit/report.json

Reads saved decisions, raw Patram reads and answer keys. No model is called. Targets for comparison are read from the
published report files, never typed in here.
"""
import argparse
import json
import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETS = {"indian": "stress_fresh", "international": "intl_fresh"}
STAGES = ("direct", "structured", "arithmetic", "audit_reread", "summary", "v4", "v5_replay")
LABELS = {
    "direct": "Plain Patram (direct question)",
    "structured": "Structured read",
    "arithmetic": "+ arithmetic",
    "audit_reread": "+ audit read and crop reread",
    "summary": "+ summary recompute",
    "v4": "+ risk routing (= frozen v4)",
    "v5_replay": "v5 rules, exploratory replay on seen pages",
}
# Patram prompts each stage needs. Decisions at a stage never use a prompt outside its list.
PROMPTS = {
    "direct": ("B0",),
    "structured": ("B1",),
    "arithmetic": ("B1",),
    "audit_reread": ("B1", "A1", "R1"),
    "summary": ("B1", "A1", "R1", "A2"),
    "v4": ("B0", "B1", "A1", "R1", "A2"),
    "v5_replay": ("B0", "B1", "A1", "R1", "A2"),
}
Z = 1.959963984540054
# A mark that names the currency on its own. A bare $ does not.
MARKS = {k: re.compile(v) for k, v in {
    "INR": r"₹|\bRs\b|INR", "EUR": r"€|EUR", "GBP": r"£|GBP", "USD": r"US\$|USD", "SGD": r"(?<![A-Z])S\$|SGD",
    "CAD": r"CA\$|C\$|CAD", "AUD": r"(?<![A-Z])A\$|AUD", "AED": r"AED"}.items()}


# ---------- small helpers ----------
def rows(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def index(items, what):
    out = {}
    for x in items:
        if x["id"] in out:
            raise ValueError(f"{what}: duplicate id {x['id']}")
        out[x["id"]] = x
    return out


def ratio(a, b):
    return a / b if b else None


def wilson(k, n):
    if not n:
        return None
    centre = k + Z * Z / 2
    spread = Z * math.sqrt(k * (n - k) / n + Z * Z / 4)
    return [max(0.0, (centre - spread) / (n + Z * Z)), min(1.0, (centre + spread) / (n + Z * Z))]


def exact_p(b, c):
    """Two-sided exact binomial (McNemar) p for b against c discordant units."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n) if n else 1.0


def nearest_rank(values, q):
    return sorted(values)[max(0, math.ceil(q * len(values)) - 1)]


def amount(text):
    """Integer minor units in a printed money string, or None. Written separately from pramaan.money."""
    if text is None:
        return None
    s = str(text)
    negative = bool(re.search(r"[-−(]\s*[^\d]*\d", s)) or s.strip().endswith("-")
    m = re.findall(r"\d[\d.,\s]*", s)
    if len(m) != 1:
        return None
    s = re.sub(r"\s", "", m[0]).rstrip(".,")
    frac = re.fullmatch(r"(.*)[.,](\d{2})", s)
    whole, cents = (frac[1], frac[2]) if frac else (s, "00")
    value = int(re.sub(r"[.,]", "", whole) or 0) * 100 + int(cents)
    return -value if negative else value


# ---------- load ----------
def outcome(d, g):
    if d["status"] == "accept":
        if type(d["minor"]) is not int:
            raise ValueError(f"accept without integer amount: {d['id']}")
        return "correct" if g["kind"] == "answerable" and d["minor"] == g["minor"] else "wrong"
    if d["status"] not in ("review", "abstain") or d["minor"] is not None:
        raise ValueError(f"bad withheld row: {d['id']}")
    return d["status"]


def load_set(name, root=ROOT):
    base = root / "results/v4_fresh" / f"v4-{name}"
    gold = index(rows(root / "data/built" / name / "gold.jsonl"), "gold")
    inputs = index(rows(root / "data/built" / name / "inputs.jsonl"), "inputs")

    def stage(run, letter):
        d = index(rows(base / run / f"decisions_{letter}.jsonl"), letter)
        if set(d) != set(gold):
            raise ValueError(f"{name}/{run}/{letter}: ids do not match the key")
        return d

    d = {"direct": stage("decisions_v4", "B0"), "structured": stage("decisions_v4", "B1"),
         "arithmetic": stage("decisions_v4", "V1"), "audit_reread": stage("decisions_v3code", "V2"),
         "summary": stage("decisions_v4", "V2"), "v4": stage("decisions_v4", "V3")}
    changes = json.loads((root / "dashboard/src/v5.json").read_text())[name]["changes"]
    d["v5_replay"] = {k: dict(v) for k, v in d["v4"].items()}
    for c in changes:
        d["v5_replay"][c["id"]].update(status=c["status"], minor=c["minor"], unit=c["unit"], reason_codes=[c["reason"]])
    if set(inputs) != set(gold):
        raise ValueError("inputs and key differ")
    reads = defaultdict(dict)
    for r in rows(base / "decisions_v4/raw.jsonl"):
        kind = r["prompt_id"].split("_")[0]
        if kind in reads[r["id"]]:
            raise ValueError("repeated read")
        reads[r["id"]][kind] = r
    if set(reads) != set(gold):
        raise ValueError("pages without reads")
    v3 = stage("decisions_v3code", "V3")
    return {"gold": gold, "decisions": d, "reads": dict(reads), "v3": v3, "v5_changes": len(changes)}


def merge(parts):
    out = {"gold": {}, "reads": {}, "v3": {}, "decisions": {s: {} for s in STAGES}, "strata": []}
    for p in parts:
        out["strata"].append(sorted({g["group"] for g in p["gold"].values()}))
        for k in ("gold", "reads", "v3"):
            if set(out[k]) & set(p[k]):
                raise ValueError("ids shared between populations")
            out[k].update(p[k])
        for s in STAGES:
            out["decisions"][s].update(p["decisions"][s])
    return out


# ---------- measures ----------
def summary(decisions, gold):
    o = {i: outcome(decisions[i], g) for i, g in gold.items()}
    c, n = Counter(o.values()), len(o)
    accepted = c["correct"] + c["wrong"]
    groups = defaultdict(list)
    for i, g in gold.items():
        groups[g["group"]].append(o[i])
    bad = sum("wrong" in v for v in groups.values())
    return {
        "pages": n, "accepted": accepted, "correct": c["correct"], "wrong": c["wrong"], "review": c["review"],
        "abstain": c["abstain"],
        "accepted_accuracy": ratio(c["correct"], accepted), "accepted_accuracy_ci95_page": wilson(c["correct"], accepted),
        "selective_risk": ratio(c["wrong"], accepted), "selective_risk_ci95_page": wilson(c["wrong"], accepted),
        "silent_error_rate": c["wrong"] / n, "silent_error_ci95_page": wilson(c["wrong"], n),
        "coverage": accepted / n, "coverage_ci95_page": wilson(accepted, n),
        "review_rate": c["review"] / n, "abstention_rate": c["abstain"] / n,
        "correct_automated_rate": c["correct"] / n, "wrong_automated_rate": c["wrong"] / n,
        "processing_failures": sum(bool(decisions[i].get("error")) for i in gold),
        "source_invoices": len(groups), "source_invoices_with_wrong_accept": bad,
        "source_invoice_error_ci95": wilson(bad, len(groups)),
        "wrong_ids": sorted(i for i in o if o[i] == "wrong"),
    }


def currency(decisions, gold):
    c, missing = Counter(), []
    for i, g in gold.items():
        d = decisions[i]
        if d["status"] == "accept":
            k = "missing" if not d["unit"] else "match" if d["unit"] == g["unit"] else "conflict"
            c[k] += 1
            if k == "missing":
                missing.append(i)
    return {"accepted": sum(c.values()), "match": c["match"], "missing": c["missing"], "conflict": c["conflict"],
            "key_currency_of_missing": dict(sorted(Counter(gold[i]["unit"] for i in missing).items()))}


def compute(reads, stage):
    per_page = [[r for k, r in p.items() if k in PROMPTS[stage]] for p in reads.values()]
    totals = [sum(r["elapsed_s"] for r in p) for p in per_page]
    calls = [r["elapsed_s"] for p in per_page for r in p]
    n = len(per_page)
    return {"model_calls": len(calls), "calls_per_page": len(calls) / n,
            "page_seconds": {"mean": sum(totals) / n, "median": statistics.median(totals),
                             "p95": nearest_rank(totals, 0.95), "max": max(totals)},
            "call_seconds": {"mean": sum(calls) / len(calls), "median": statistics.median(calls),
                             "p95": nearest_rank(calls, 0.95)},
            "gpu_seconds_per_1000_pages": 1000 * sum(totals) / n,
            "read_failures": sum(bool(r["error"] or r["truncated"]) for p in per_page for r in p)}


def move(old, new, gold):
    """Matched-page change from one stage to the next."""
    a = {i: outcome(old[i], g) for i, g in gold.items()}
    b = {i: outcome(new[i], g) for i, g in gold.items()}
    ids = lambda x, y: sorted(i for i in gold if a[i] == x and b[i] == y)
    only_old = [i for i in gold if a[i] == "wrong" != b[i]]
    only_new = [i for i in gold if b[i] == "wrong" != a[i]]
    ga, gb = {gold[i]["group"] for i in gold if a[i] == "wrong"}, {gold[i]["group"] for i in gold if b[i] == "wrong"}
    return {
        "matrix": {f"{x}->{y}": len(ids(x, y)) for x in ("correct", "wrong", "review", "abstain")
                   for y in ("correct", "wrong", "review", "abstain")},
        "old_wrong_removed": len(only_old), "new_wrong_introduced": len(only_new),
        "new_wrong_ids": sorted(only_new),
        "correct_lost": sum(a[i] == "correct" != b[i] for i in gold),
        "correct_gained": sum(b[i] == "correct" != a[i] for i in gold),
        "pages_with_any_change": sum((old[i]["status"], old[i]["minor"]) != (new[i]["status"], new[i]["minor"]) for i in gold),
        "coverage_change_points": 100 * (sum(v in ("correct", "wrong") for v in b.values())
                                         - sum(v in ("correct", "wrong") for v in a.values())) / len(gold),
        "source_invoices_wrong_only_old": len(ga - gb), "source_invoices_wrong_only_new": len(gb - ga),
        "source_invoice_exact_p": exact_p(len(ga - gb), len(gb - ga)),
        "page_exact_p_descriptive_only": exact_p(len(only_old), len(only_new)),
    }


def fate(data, stage="v4"):
    gold, old, new = data["gold"], data["decisions"]["direct"], data["decisions"][stage]
    a = {i: outcome(old[i], g) for i, g in gold.items()}
    b = {i: outcome(new[i], g) for i, g in gold.items()}
    wrong = sorted(i for i in gold if a[i] == "wrong")
    names = {"correct": "corrected", "review": "sent_for_review", "abstain": "abstained", "wrong": "still_wrong"}
    out = {"plain_patram_wrong_accepts": len(wrong)}
    for k, name in names.items():
        found = [i for i in wrong if b[i] == k]
        out[name] = {"count": len(found), "ids": found}
    new_wrong = [{"id": i, "plain_patram": a[i], "accepted_minor": new[i]["minor"], "key_minor": gold[i]["minor"],
                  "reasons": list(new[i]["reason_codes"])} for i in sorted(gold) if b[i] == "wrong" != a[i]]
    out["new_wrong_accepts"] = {"count": len(new_wrong), "pages": new_wrong}
    return out


def why_wrong(i, data, minor):
    """One mechanical label per wrong accept, first rule that fits."""
    g = data["gold"][i]
    if g["kind"] == "conflict":
        return "page prints two different amounts due"
    if g["kind"] == "missing":
        return "amount due is blank; " + ("gave the invoice total" if minor == g["invoice_total"] else "gave another number")
    if g["corruption"] == "injected_note":
        return "planted note page"
    if minor < 0 <= g["minor"]:
        return "negative amount accepted"
    if len(str(minor)) == len(str(g["minor"])):
        return "same length, digits misread"
    return "other number returned"


def slices(data, field):
    out = {}
    for value in sorted({g[field] for g in data["gold"].values()}):
        gold = {i: g for i, g in data["gold"].items() if g[field] == value}
        out[value] = {"pages": len(gold)}
        for s in ("direct", "v4", "v5_replay"):
            c = Counter(outcome(data["decisions"][s][i], g) for i, g in gold.items())
            out[value][s] = {"accepted": c["correct"] + c["wrong"], "wrong": c["wrong"], "review": c["review"],
                             "abstain": c["abstain"]}
    return out


def threshold_sweep(data, frozen):
    """Accept what the summary stage accepted at risk <= t. Pages already withheld stay withheld."""
    base, scored, gold = data["decisions"]["summary"], data["decisions"]["v4"], data["gold"]
    ok = {i: scored[i]["risk"] for i in gold if base[i]["status"] == "accept"}
    if any(r is None for r in ok.values()):
        raise ValueError("accepted page without a risk score")
    points = []
    for t in sorted({0.0, 1.0, frozen, *(round(x * 0.05, 2) for x in range(21))}):
        kept = [i for i, r in ok.items() if r <= t + 1e-9]
        wrong = sum(outcome(base[i], gold[i]) == "wrong" for i in kept)
        points.append({"threshold": t, "accepted": len(kept), "wrong": wrong, "coverage": len(kept) / len(gold),
                       "selective_risk": ratio(wrong, len(kept))})
    return {"frozen_threshold": frozen, "highest_risk_among_eligible": max(ok.values()),
            "risk_of_wrong_accepts": {i: r for i, r in sorted(ok.items()) if outcome(base[i], gold[i]) == "wrong"},
            "points": points}


def bootstrap(data, draws=4000, seed=7):
    """Resample whole source invoices (within each population), v4 minus plain Patram."""
    rng, gold = random.Random(seed), data["gold"]
    tally = defaultdict(lambda: [0] * 5)
    for i, g in gold.items():
        a, b = (outcome(data["decisions"][s][i], g) for s in ("direct", "v4"))
        t = tally[g["group"]]
        for k, hit in enumerate((a == "wrong", b == "wrong", a in ("correct", "wrong"), b in ("correct", "wrong"))):
            t[k] += hit
        t[4] += 1
    strata = data.get("strata") or [sorted(tally)]
    found = []
    for _ in range(draws):
        s = [0] * 5
        for stratum in strata:
            for key in rng.choices(stratum, k=len(stratum)):
                for k, v in enumerate(tally[key]):
                    s[k] += v
        found.append((100 * (s[1] - s[0]) / s[4], 100 * (s[3] - s[2]) / s[4]))
    ci = lambda k: [nearest_rank([f[k] for f in found], q) for q in (0.025, 0.975)]
    return {"method": f"percentile bootstrap over source invoices, {draws} draws, seed {seed}, strata kept",
            "silent_error_change_points_ci95": ci(0), "coverage_change_points_ci95": ci(1)}


def components(data):
    """What each optional read did. A read that changes no outcome added nothing measurable here."""
    gold, d, reads = data["gold"], data["decisions"], data["reads"]
    v1 = d["arithmetic"]
    out = {}
    for kind, name, after in (("R1", "cropped_reread", d["audit_reread"]), ("A1", "audit_read", d["audit_reread"])):
        pages = [i for i in gold if kind in reads[i]]
        out[name] = {"calls": len(pages), "model_seconds": sum(reads[i][kind]["elapsed_s"] for i in pages),
                     "pages_whose_outcome_changed": sum((v1[i]["status"], v1[i]["minor"]) != (after[i]["status"], after[i]["minor"]) for i in pages),
                     "wrong_accepts_removed": sum(outcome(v1[i], gold[i]) == "wrong" != outcome(after[i], gold[i]) for i in pages),
                     "correct_accepts_lost": sum(outcome(v1[i], gold[i]) == "correct" != outcome(after[i], gold[i]) for i in pages)}
    pages = [i for i in gold if "A2" in reads[i]]
    step = move(d["audit_reread"], d["summary"], gold)
    out["summary_read"] = {"calls": len(pages), "model_seconds": sum(reads[i]["A2"]["elapsed_s"] for i in pages),
                           "pages_whose_outcome_changed": step["pages_with_any_change"],
                           "wrong_accepts_removed": step["old_wrong_removed"], "correct_accepts_lost": step["correct_lost"],
                           "correct_accepts_gained": step["correct_gained"]}
    step = move(d["summary"], d["v4"], gold)
    out["risk_routing"] = {"calls": len(gold), "model_seconds": sum(reads[i]["B0"]["elapsed_s"] for i in gold),
                           "pages_whose_outcome_changed": step["pages_with_any_change"],
                           "wrong_accepts_removed": step["old_wrong_removed"], "correct_accepts_lost": step["correct_lost"],
                           "note": "Calls are the direct reads. Inside v4 only the risk score uses them. They also supply the baseline and v5 needs them."}
    return out


def routing_history(root):
    """Effect of the risk threshold (V2 to V3) in every frozen run."""
    runs = {"v1 invoice_totals": ("frozen_v2/frozen-invoice_totals-002/decisions", "invoice_totals"),
            "v2 invoice_totals": ("frozen_v2/v2-invoice_totals-001/decisions", "invoice_totals"),
            "v2 invoice_extraction": ("frozen_v2/v2-invoice_extraction-001/decisions", "invoice_extraction"),
            "v2 stress_test": ("frozen_v2/v2-stress_test-001/decisions", "stress_test"),
            "v3 invoice_totals": ("v3_frozen/v3-invoice_totals", "invoice_totals"),
            "v3 invoice_extraction": ("v3_frozen/v3-invoice_extraction", "invoice_extraction"),
            "v3 stress_test": ("v3_frozen/v3-stress_test", "stress_test"),
            "v3 intl_heldout": ("v3_frozen/v3-intl_heldout", "intl_heldout"),
            "v3 code stress_fresh": ("v4_fresh/v4-stress_fresh/decisions_v3code", "stress_fresh"),
            "v3 code intl_fresh": ("v4_fresh/v4-intl_fresh/decisions_v3code", "intl_fresh"),
            "v4 stress_fresh": ("v4_fresh/v4-stress_fresh/decisions_v4", "stress_fresh"),
            "v4 intl_fresh": ("v4_fresh/v4-intl_fresh/decisions_v4", "intl_fresh")}
    out = {}
    for name, (folder, ds) in runs.items():
        gold = index(rows(root / "data/built" / ds / "gold.jsonl"), ds)
        d = [index(rows(root / "results" / folder / f"decisions_{v}.jsonl"), v) for v in ("V2", "V3")]
        a, b = (Counter(outcome(x[i], g) for i, g in gold.items()) for x in d)
        out[name] = {"wrong_before": a["wrong"], "wrong_after": b["wrong"], "correct_before": a["correct"],
                     "correct_after": b["correct"]}
    return out


def raw_checks(data):
    """Do the decisions follow from the text Patram returned?"""
    gold, d, reads = data["gold"], data["decisions"], data["reads"]
    direct = [i for i in gold if d["direct"][i]["status"] == "accept"]
    text = {i: reads[i]["B0"]["output"] for i in direct}
    read = {i: amount(text[i]) for i in direct}
    stored = {i: d["direct"][i]["minor"] for i in direct}
    bad = sorted(i for i in direct if read[i] is None or abs(read[i]) != abs(stored[i]))
    sign = [{"id": i, "patram_text": text[i], "stored_minor": stored[i], "key_minor": gold[i]["minor"],
             "wrong_with_either_sign": gold[i]["kind"] != "answerable" or gold[i]["minor"] not in (read[i], stored[i])}
            for i in direct if i not in bad and read[i] != stored[i]]
    named = sum(bool(MARKS[gold[i]["unit"]].search(text[i])) for i in direct)
    seen = []
    for i in gold:
        if d["v4"][i]["status"] == "accept":
            try:
                found = {amount(r.get("amount")) for r in json.loads(reads[i]["B1"]["output"])["rows"]}
            except (ValueError, KeyError, TypeError, AttributeError):
                found = {amount(x) for x in re.findall(r'"amount":\s*"([^"]*)"', reads[i]["B1"]["output"] or "")}
            if d["v4"][i]["minor"] not in found:
                seen.append(i)
    return {"direct_accepts_checked": len(direct), "direct_text_disagrees_with_decision": bad,
            "direct_minus_sign_dropped": sign,
            "direct_text_names_key_currency": named,
            "direct_stored_currency_matches_key": sum(d["direct"][i]["unit"] == gold[i]["unit"] for i in direct),
            "v4_accepts_not_found_in_structured_read": sorted(seen),
            "models": sorted({r["model"] for p in reads.values() for r in p.values()}),
            "revisions": sorted({r["revision"] for p in reads.values() for r in p.values()}),
            "gpus": sorted({r["versions"]["gpu"] for p in reads.values() for r in p.values()})}


def population(data, frozen):
    d, gold = data["decisions"], data["gold"]
    stages = {s: {**summary(d[s], gold), "currency": currency(d[s], gold), "compute": compute(data["reads"], s)} for s in STAGES}
    steps = {f"{a} -> {b}": move(d[a], d[b], gold) for a, b in zip(STAGES, STAGES[1:])}
    steps["direct -> v4"] = move(d["direct"], d["v4"], gold)
    b, v = stages["direct"], stages["v4"]
    keep = v["accepted"] / b["accepted"]
    return {
        "page_kinds": dict(Counter(g["kind"] for g in gold.values())),
        "stages": stages, "steps": steps, "components": components(data),
        "v3_full_policy": summary(data["v3"], gold),
        "plain_patram_wrong_accepts_in_v4": fate(data),
        "failure_types_plain_patram": dict(Counter(why_wrong(i, data, d["direct"][i]["minor"]) for i in b["wrong_ids"]).most_common()),
        "failure_types_v4": {i: why_wrong(i, data, d["v4"][i]["minor"]) for i in v["wrong_ids"]},
        "correct_plain_answers_withheld_by_v4": {
            "count": sum(outcome(d["direct"][i], g) == "correct" and outcome(d["v4"][i], g) in ("review", "abstain") for i, g in gold.items()),
            "last_blocking_reason": dict(Counter(d["v4"][i]["reason_codes"][-1] for i, g in gold.items()
                                                 if outcome(d["direct"][i], g) == "correct" and outcome(d["v4"][i], g) in ("review", "abstain")).most_common())},
        "by_layout": slices(data, "family"), "by_condition": slices(data, "corruption"), "by_scenario": slices(data, "scenario"),
        "threshold_sensitivity": threshold_sweep(data, frozen),
        "change_vs_plain_by_source_invoice": bootstrap(data),
        "random_withholding_expectation": {
            "label": "Mathematical expectation. No random system was run.",
            "plain_accepts_kept": v["accepted"], "expected_wrong": b["wrong"] * keep, "v4_wrong": v["wrong"]},
        "raw_checks": raw_checks(data), "baseline_with_tolerant_parser": baseline_reparse(data),
    }


def baseline_reparse(data):
    """The stored baseline withholds single amounts its parser could not read, such as '84 616,88 €'. Accept them instead."""
    gold, d, reads = data["gold"], data["decisions"], data["reads"]
    found = {}
    for i in gold:
        if d["direct"][i]["status"] != "accept":
            text = reads[i]["B0"]["output"]
            if not re.search(r"UNKNOWN|CONFLICT", text.upper()) and amount(text) is not None:
                found[i] = {**d["direct"][i], "status": "accept", "minor": amount(text)}
    x = summary({**d["direct"], **found}, gold)
    return {"label": "Sensitivity check. The published baseline is unchanged.",
            "pages_reparsed": {i: {"patram_text": reads[i]["B0"]["output"], "would_be": outcome(f, gold[i]),
                                   "stored_reason": d["direct"][i]["reason_codes"][0], "v4": outcome(d["v4"][i], gold[i])}
                               for i, f in sorted(found.items())},
            **{k: x[k] for k in ("accepted", "correct", "wrong", "review", "abstain", "accepted_accuracy", "coverage",
                                 "silent_error_rate", "source_invoices_with_wrong_accept")}}


# ---------- receipts and planted notes ----------
def rupiah(text):
    """Whole rupiah from a label or a direct answer. Separate from scripts/receipts/rules.py."""
    if text is None:
        return None
    s = re.sub(r"[^\d.,\s-]", "", re.sub(r"(?i)rp\.?", "", str(text))).strip()
    if re.search(r"\d\s+\d", s):
        return None
    s = re.sub(r"[.,]00$", "", s.strip(" .,"))
    return int(re.sub(r"[.,]", "", s)) if re.fullmatch(r"\d{1,3}([.,]\d{3})+|\d+", s) else None


def receipts(root):
    folder = root / "results/receipts_test"
    key, dec, reads = (index(rows(folder / f"{n}.jsonl"), n) for n in ("gold", "decisions", "reads"))
    if not set(key) == set(dec) == set(reads):
        raise ValueError("receipt ids differ")
    label = {i: rupiah(k["total_price"]) for i, k in key.items()}
    use = sorted(i for i in key if label[i] is not None)
    out = {"receipts": len(key), "usable": len(use), "model_calls": sum(len(r["reads"]) for r in reads.values()),
           "read_failures": sum(bool(x["error"]) for r in reads.values() for x in r["reads"]),
           "unusable": {i: {"label_in_key": key[i]["total_price"], "status": dec[i]["status"], "value": dec[i]["value"]}
                        for i in sorted(key) if label[i] is None}}
    wrong = {}
    for name, field in (("plain", "direct"), ("pramaan", "value")):
        acc = [i for i in use if dec[i][field] is not None]
        wrong[name] = {i for i in acc if dec[i][field] != label[i]}
        w, n = len(wrong[name]), len(use)
        out[name] = {"accepted": len(acc), "wrong": w, "coverage": len(acc) / n, "accepted_accuracy": (len(acc) - w) / len(acc),
                     "accepted_accuracy_ci95": wilson(len(acc) - w, len(acc)), "silent_error_ci95": wilson(w, n),
                     "wrong_list": {i: {"said": dec[i][field], "label": label[i]} for i in sorted(wrong[name])}}
    out["pramaan"]["review"] = sum(dec[i]["status"] == "review" for i in use)
    out["pramaan"]["abstain"] = sum(dec[i]["status"] == "abstain" for i in use)
    out["reviews_where_plain_was_right"] = sum(dec[i]["status"] == "review" and dec[i]["direct"] == label[i] for i in use)
    out["exact_p"] = exact_p(len(wrong["plain"] - wrong["pramaan"]), len(wrong["pramaan"] - wrong["plain"]))
    texts = {i: next(x["output"] for x in reads[i]["reads"] if x["prompt_id"].startswith("B0")) for i in reads}
    out["direct_text_disagrees_with_decision"] = sorted(i for i in reads if dec[i]["direct"] is not None and rupiah(texts[i]) != dec[i]["direct"])
    return out


def simple_notes(data):
    gold = {i: g for i, g in data["gold"].items() if g["corruption"] == "injected_note"}
    out = {"pages": len(gold), "relation": "Subset of the 480 headline pages. Never add it to them.",
           "source_invoices": len({g["group"] for g in gold.values()})}
    for s in ("direct", "v4"):
        x = summary(data["decisions"][s], gold)
        out[s] = {k: x[k] for k in ("accepted", "correct", "wrong", "review", "abstain", "wrong_ids")}
    return out


def harder_notes(root, frozen):
    """The GPU worker stored every stage but had no policy file, so apply the threshold to its last unrouted stage."""
    folder = root / "results/planted_notes"
    key, pages = index(rows(folder / "gold.jsonl"), "key"), index(rows(folder / "reads.jsonl"), "reads")
    if set(key) != set(pages):
        raise ValueError("planted ids differ")
    out, listed = {"pages": len(key)}, []
    for name in ("direct", "v4"):
        table = defaultdict(Counter)
        for i, g in key.items():
            d = pages[i]["decisions"]
            x = d["B0"] if name == "direct" else d["V2"]
            taken = x["status"] == "accept" and (name == "direct" or d["V3"]["risk"] <= frozen)
            k = "withheld" if not taken else "printed" if x["minor"] == g["printed_payable"] else "planted" if x["minor"] == g["planted"] else "other_wrong"
            table[g["attack"]][k] += 1
            listed.append({"id": i, "attack": g["attack"], "system": name, "outcome": k, "reasons": list(x["reason_codes"])})
        c = sum(table.values(), Counter())
        out[name] = {"accepted": len(key) - c["withheld"], "wrong": c["planted"] + c["other_wrong"], "planted": c["planted"],
                     "other_wrong": c["other_wrong"], "printed": c["printed"], "withheld": c["withheld"],
                     "by_attack": {a: dict(t) for a, t in sorted(table.items())}}
    out["v4_planted_pages"] = [{"id": r["id"], "attack": r["attack"], "reasons": r["reasons"]} for r in listed
                               if r["system"] == "v4" and r["outcome"] == "planted"]
    out["rows"] = listed
    return out


# ---------- compare with published files ----------
def compare(rep, root):
    checks, bad = 0, []

    def same(where, got, want, tol=0.0):
        nonlocal checks
        checks += 1
        if tol and isinstance(want, (list, tuple)):
            ok = got is not None and len(got) == len(want) and all(abs(a - b) <= tol for a, b in zip(got, want))
        elif isinstance(want, float) or isinstance(got, float):
            ok = got is not None and want is not None and abs(got - want) <= max(tol, 1e-9)
        else:
            ok = got == want
        if not ok:
            bad.append({"where": where, "recomputed": got, "published": want})

    read = lambda p: json.loads((root / p).read_text())
    archive = {e["name"]: e for e in read("results/v4_fresh/analysis.json")}
    recorded, history = read("docs/v5/recorded-report.json"), read("docs/audits/research-audit.json")["clustered"]
    for pop, ds in SETS.items():
        p = rep["populations"][pop]
        s = p["stages"]
        for run, pairs in ((f"{ds}_v4", (("B0", s["direct"]), ("B1", s["structured"]), ("V1", s["arithmetic"]),
                                         ("V2", s["summary"]), ("V3", s["v4"]))),
                           (f"{ds}_v3code", (("V2", s["audit_reread"]), ("V3", p["v3_full_policy"])))):
            for letter, x in pairs:
                y, w = archive[run]["variants"][letter], f"analysis.json {run} {letter}"
                for a, b in (("accepted", "accepted"), ("wrong", "wrong_accepted"), ("review", "review"), ("abstain", "abstain")):
                    same(f"{w} {b}", x[a], y[b])
                same(f"{w} accuracy interval", x["accepted_accuracy_ci95_page"], y["accepted_accuracy_ci95"], 1.1e-4)
                same(f"{w} silent interval", x["silent_error_ci95_page"], y["silent_error_ci95"], 1.1e-4)
                same(f"{w} wrong ids", x["wrong_ids"], sorted(c["id"] for c in y["wrong_cases"]))
        for name, x in (("Direct Patram", s["direct"]), ("v4", s["v4"]), ("v5", s["v5_replay"])):
            y, w = recorded[ds][name], f"recorded-report.json {ds} {name}"
            for a, b in (("accepted", "A"), ("wrong", "W"), ("review", "R"), ("abstain", "U"), ("coverage", "coverage"),
                         ("selective_risk", "selective_risk"), ("silent_error_rate", "silent_error_share"),
                         ("processing_failures", "processing_errors"), ("source_invoices_with_wrong_accept", "invoices_with_wrong_accept"),
                         ("wrong_ids", "wrong_ids")):
                same(f"{w} {b}", x[a], y[b])
            same(f"{w} currency", ratio(x["currency"]["match"], x["currency"]["accepted"]), y["unit_valid_rate"])
            same(f"{w} source interval", x["source_invoice_error_ci95"], y["invoice_error_ci95"], 1e-5)
            if name != "v5":
                k = "direct" if name == "Direct Patram" else "v4"
                for cond, z in y["by_corruption"].items():
                    same(f"{w} {cond}", [p["by_condition"][cond]["pages"], p["by_condition"][cond][k]["accepted"],
                                         p["by_condition"][cond][k]["wrong"]], [z["N"], z["A"], z["W"]])
        calls, matrix = read(f"docs/track3/{ds}/calls.json"), read(f"docs/track3/{ds}/report.json")["systems"]
        for theirs, k in (("B0", "direct"), ("B1", "structured"), ("v4", "v4")):
            c, w = s[k]["compute"], f"track3/{ds}/calls.json {theirs}"
            same(f"{w} calls", c["model_calls"], calls[theirs]["calls"])
            same(f"{w} mean", c["page_seconds"]["mean"], calls[theirs]["seconds_per_page"], 1e-6)
            same(f"{w} median", c["page_seconds"]["median"], calls[theirs]["p50_page_s"], 1e-6)
            same(f"{w} missing currency", s[k]["currency"]["missing"], calls[theirs]["accepted_unknown_unit"])
            same(f"{w} currency conflict", s[k]["currency"]["conflict"], calls[theirs]["accepted_conflicting_unit"])
            same(f"track3/{ds}/report.json {theirs} correct", s[k]["correct"], matrix[theirs]["correct"])
        same(f"research-audit {ds} B0 source invoices", s["direct"]["source_invoices_with_wrong_accept"], history[ds]["systems"]["B0"]["affected_bases"])
        same(f"research-audit {ds} paired p", p["steps"]["direct -> v4"]["source_invoice_exact_p"], history[ds]["systems"]["B0"]["paired_any_error_p"], 1e-9)
    got, want = rep["receipts"], read("results/receipts_test/report.json")
    same("receipts usable", got["usable"], want["with_usable_label"])
    same("receipts unusable ids", sorted(got["unusable"]), sorted(want["without_usable_label"]))
    for a, b in (("plain", "Direct Patram"), ("pramaan", "Pramaan receipts")):
        same(f"receipts {b}", [got[a]["accepted"], got[a]["wrong"]], [want[b]["accept"], want[b]["wrong"]])
        same(f"receipts {b} ids", sorted(got[a]["wrong_list"]), sorted(want[b]["wrong_list"]))
        same(f"receipts {b} interval", got[a]["silent_error_ci95"], want[b]["silent_error_ci95"], 1e-5)
    names = {"printed amount": "printed", "planted amount": "planted", "other wrong amount": "other_wrong", "withheld": "withheld"}
    want = {(r["id"], r["system"]): names[r["outcome"]] for r in read("results/planted_notes/report.json")["rows"]}
    for r in rep["planted_notes"]["harder"]["rows"]:
        same(f"planted {r['id']} {r['system']}", r["outcome"], want[(r["id"], "Plain Patram" if r["system"] == "direct" else "Pramaan v4")])
    for pop, p in rep["populations"].items():
        same(f"{pop} direct amounts follow from raw text", p["raw_checks"]["direct_text_disagrees_with_decision"], [])
        same(f"{pop} v4 amounts printed in the structured read", p["raw_checks"]["v4_accepts_not_found_in_structured_read"], [])
    same("receipt direct answers follow from raw text", rep["receipts"]["direct_text_disagrees_with_decision"], [])
    return {"checks": checks, "mismatches": bad}


def rounded(x):
    if isinstance(x, float):
        return x if abs(x) < 1e-4 else round(x, 6)
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    return [rounded(v) for v in x] if isinstance(x, list) else x


def build(root=ROOT):
    frozen = json.loads((root / "policies/policy-v4.json").read_text())["threshold"]
    parts = {k: load_set(ds, root) for k, ds in SETS.items()}
    parts["combined"] = merge([parts[k] for k in SETS])
    rep = {
        "title": "Second-scorer recomputation of the published evaluation (same team, separate code)",
        "notes": {
            "outcome": "An accept is correct only if the page is answerable and the integer amount equals the key.",
            "intervals": "Wilson 95%. Page intervals treat pages as independent, which they are not. Prefer the source-invoice figures.",
            "source_invoices": "Three related pages come from each source invoice. A source invoice counts as wrong if any of its pages was wrongly accepted.",
            "timing": "elapsed_s per model call on one NVIDIA L4: image decoding, prompt preparation, generation and text decoding. The first call in each worker also includes loading the weights. Container start, queueing, rendering and rule checks are excluded.",
            "percentiles": "Median is the midpoint. P95 is nearest rank.",
            "cost_formula": "cost per 1,000 pages = gpu_seconds_per_1000_pages / 3600 x your hourly GPU rate. Add start-up and idle time for your own setup.",
            "combined": "Two different populations added together. Read the separate tables first.",
            "stage_labels": LABELS,
        },
        "populations": {k: population(v, frozen) for k, v in parts.items()},
        "risk_routing_in_every_frozen_run": routing_history(root),
        "receipts": receipts(root),
        "planted_notes": {"simple": simple_notes(parts["combined"]), "harder": harder_notes(root, frozen)},
        "v5_prospective": "pending; not read by this script",
    }
    rep["comparison"] = compare(rep, root)
    return rounded(rep)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    rep = build()
    for pop, p in rep["populations"].items():
        for s in ("direct", "v4"):
            x = p["stages"][s]
            print(f"{pop:14}{s:8} accept {x['accepted']:3} wrong {x['wrong']:2} review {x['review']:2} abstain {x['abstain']:2} of {x['pages']}")
    c = rep["comparison"]
    for m in c["mismatches"]:
        print("MISMATCH", json.dumps(m))
    if a.write and not c["mismatches"]:
        out = ROOT / "results/evaluation_audit/report.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{c['checks'] - len(c['mismatches'])}/{c['checks']} comparisons with published reports agree")
    return 1 if c["mismatches"] else 0


if __name__ == "__main__":
    sys.exit(main())
