"""Decide receipts from recorded reads, write decisions, then open the key and score.

  python scripts/receipts/evaluate.py READS.jsonl GOLD.jsonl OUT_DIR
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

from rules import decide, rupiah


def wilson(k, n, z=1.959964):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def main():
    reads, gold, out = map(Path, sys.argv[1:4])
    out.mkdir(parents=True)
    pages = [json.loads(x) for x in reads.read_text().splitlines()]
    rows = [{"id": p["id"], **decide(p["reads"])} for p in pages]
    (out / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    key = {}
    for line in gold.read_text().splitlines():
        g = json.loads(line)
        key[g["id"]] = g["total_price"]
    if set(key) != {r["id"] for r in rows}:
        raise SystemExit("every receipt must be decided exactly once")
    labelled = [r for r in rows if rupiah(key[r["id"]]) is not None]
    report = {"receipts": len(rows), "with_usable_label": len(labelled),
              "without_usable_label": {r["id"]: [key[r["id"]], r["status"], r["value"]] for r in rows if r not in labelled}}
    for name, take in (("Direct Patram", lambda r: r["direct"]), ("Pramaan receipts", lambda r: r["value"])):
        accepted = [r for r in labelled if take(r) is not None]
        wrong = [r for r in accepted if take(r) != rupiah(key[r["id"]])]
        a, w, n = len(accepted), len(wrong), len(labelled)
        report[name] = {"N": n, "accept": a, "wrong": w, "coverage": a / n, "accuracy": (a - w) / a if a else None,
                        "accuracy_ci95": wilson(a - w, a) if a else None, "silent_error_ci95": wilson(w, n),
                        "wrong_list": {r["id"]: [take(r), key[r["id"]]] for r in wrong}}
        print(f"{name:17} accept {a}/{n} ({a / n:.1%})  wrong {w}  accuracy {(a - w) / max(a, 1):.1%}  {report[name]['wrong_list']}")
    held = [r for r in labelled if r["status"] != "accept"]
    report["status"] = dict(Counter(r["status"] for r in labelled))
    report["withheld_reasons"] = dict(Counter("+".join(r["reasons"]) for r in held).most_common())
    report["proofs"] = dict(Counter(x for r in labelled if r["status"] == "accept" for x in r["reasons"]).most_common())
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(report["status"], report["withheld_reasons"], report["proofs"], report["without_usable_label"], sep="\n")


if __name__ == "__main__":
    main()
