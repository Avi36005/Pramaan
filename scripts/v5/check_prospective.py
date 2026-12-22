"""Recount the prospective v5 test from saved decisions and answer keys. Standard library only, no project imports.

  python scripts/v5/check_prospective.py            # exits 1 if anything differs from report.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "results/v5_prospective"
SYSTEMS = {"Direct Patram": "B0", "v4": "V3", "v5": "v5"}


def rows(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def count(pop, stage):
    gold = {g["id"]: g for g in rows(DATA / pop / "gold.jsonl")}
    decisions = rows(DATA / pop / f"decisions_{stage}.jsonl")
    if len(decisions) != len(gold) or {d["id"] for d in decisions} != set(gold):
        raise SystemExit(f"{pop}: decisions and answer keys cover different pages")
    c = dict(pages=0, accept=0, wrong=0, review=0, abstain=0, answerable=0, answerable_correct=0, answerable_wrong=0)
    for d in decisions:
        g, c["pages"] = gold[d["id"]], c["pages"] + 1
        c[d["status"]] += 1
        good = d["status"] == "accept" and g["kind"] == "answerable" and d["minor"] == g["minor"]
        bad = d["status"] == "accept" and not good
        c["wrong"] += bad
        if g["kind"] == "answerable":
            c["answerable"] += 1
            c["answerable_correct"] += good
            c["answerable_wrong"] += bad
    return c


def main():
    report, ok = json.loads((DATA / "report.json").read_text()), True
    order = (ROOT / "docs/v5/prospective-order.txt").read_text().split()
    read = [r["id"] for r in rows(DATA / "reads.jsonl")]
    if read != order[: len(read)]:
        ok = False
        print("FAIL pages were not read in the published order")
    print(f"{len(read)} of {len(order)} planned pages read, in the published order")
    for name, stage in SYSTEMS.items():
        total = {}
        for pop in ("indian", "international"):
            c, m = count(pop, stage), report[pop][name]
            if (c["pages"], c["accept"], c["wrong"], c["review"], c["abstain"]) != (m["N"], m["A"], m["W"], m["R"], m["U"]):
                ok = False
                print("FAIL", pop, name, c)
            total = {k: total.get(k, 0) + v for k, v in c.items()}
        print(f"{name:14} accept {total['accept']:4} wrong {total['wrong']:4} review {total['review']:4} abstain {total['abstain']:3}"
              f" · answerable pages {total['answerable']}: {total['answerable_correct']} correct, {total['answerable_wrong']} wrong")
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
