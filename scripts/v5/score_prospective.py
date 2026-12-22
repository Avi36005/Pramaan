"""Score the prospective cohort from recorded Patram reads. No GPU, account or network needed.

  python scripts/v5/score_prospective.py READS.jsonl GOLD_DIR OUT_DIR

READS holds one JSON object per page: {"id", "reads": [...]}. GOLD_DIR has <population>/{inputs,gold}.jsonl and
pages/. v4 and v5 decisions are written for every read page first. Answer keys are opened only after that.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts/v5")]

from evaluate_candidate import transform  # noqa: E402

from pramaan.evaluate import predict  # noqa: E402
from pramaan.policy import Policy  # noqa: E402
from pramaan.readers import get_reader  # noqa: E402
from pramaan.score import load_jsonl, outcomes, rates  # noqa: E402

SYSTEMS = {"Direct Patram": "B0", "v4": "V3", "v5": "v5"}


def wilson(k, n, z=1.959964):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def mcnemar(b, c):
    n = b + c
    return 1.0 if not n else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def decide_all(reads_file, cohort, out):
    pages = {r["id"]: r["reads"] for r in load_jsonl(reads_file) if r.get("reads")}
    policy = Policy.load(ROOT / "policies/policy-v4.json")
    folders = {}
    for data in sorted(p for p in cohort.iterdir() if (p / "inputs.jsonl").exists()):
        rows = [r for r in load_jsonl(data / "inputs.jsonl") if r["id"] in pages]
        if not rows:
            continue
        work = out / data.name
        out.mkdir(parents=True, exist_ok=True)
        manifest = data / f".read_{out.name}.jsonl"
        raw = out / f"{data.name}.reads.jsonl"
        raw.write_text("".join(json.dumps(x) + "\n" for r in rows for x in pages[r["id"]]))
        manifest.write_text("".join(json.dumps(r) + "\n" for r in rows))
        try:
            predict(manifest, get_reader("replay", publish=True, raw_path=str(raw)), work, policy=policy)
        finally:
            manifest.unlink()
        transform(work)
        folders[data] = work
    return folders


def summarise(gold_rows, work):
    ids = {json.loads(line)["id"] for line in (work / "checkpoint.jsonl").read_text().splitlines()}
    gold = [g for g in gold_rows if g["id"] in ids]
    result, kept = {"pages_in_population": len(gold_rows), "pages_read": len(gold)}, {}
    for name, stage in SYSTEMS.items():
        rows = kept[name] = outcomes(gold, load_jsonl(work / f"decisions_{stage}.jsonl"))
        m = rates(rows)
        groups = defaultdict(bool)
        for r in rows:
            groups[r["group"]] |= r["wrong_accept"]
        m["silent_error_ci95"] = wilson(m["W"], m["N"])
        m["accepted_accuracy_ci95"] = wilson(m["A"] - m["W"], m["A"])
        m["invoices"], m["invoices_with_wrong_accept"] = len(groups), sum(groups.values())
        m["invoice_error_ci95"] = wilson(sum(groups.values()), len(groups))
        m["wrong_ids"] = [r["id"] for r in rows if r["wrong_accept"]]
        cuts = defaultdict(Counter)
        for r in rows:
            c = cuts[r["slice"].get("corruption", "none")]
            c["N"] += 1
            c["A"] += r["status"] == "accept"
            c["W"] += r["wrong_accept"]
        m["by_corruption"] = {k: dict(v) for k, v in sorted(cuts.items())}
        result[name] = m
    for old, new in (("Direct Patram", "v4"), ("v4", "v5"), ("Direct Patram", "v5")):
        kind = [("wrong" if a["wrong_accept"] else "correct" if a["correct"] else a["status"],
                 "wrong" if b["wrong_accept"] else "correct" if b["correct"] else b["status"])
                for a, b in zip(kept[old], kept[new], strict=True)]
        fixed = sum(a == "wrong" != b for a, b in kind)
        added = sum(b == "wrong" != a for a, b in kind)
        result[f"{old} to {new}"] = {"transitions": {f"{a}->{b}": n for (a, b), n in sorted(Counter(kind).items())},
                                     "wrong_removed": fixed, "wrong_added": added, "mcnemar_p": mcnemar(fixed, added)}
    return result


def main():
    reads, cohort, out = map(Path, sys.argv[1:4])
    folders = decide_all(reads, cohort, out)
    report = {data.name: summarise(load_jsonl(data / "gold.jsonl"), work) for data, work in folders.items()}
    (out / "report.json").write_text(json.dumps(report, indent=1))
    for pop, r in report.items():
        print(f"{pop}: {r['pages_read']} of {r['pages_in_population']} pages read")
        for s in SYSTEMS:
            m = r[s]
            print(f"  {s:14} accept {m['A']:4} wrong {m['W']:3} review {m['R']:4} abstain {m['U']:3} "
                  f"coverage {m['coverage']:.1%} silent {m['silent_error_share']:.2%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
