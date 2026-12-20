"""Per-obstruction and per-scenario breakdown of one variant's decisions (run AFTER predictions exist).

  python scripts/breakdown.py DECISIONS_DIR GOLD.jsonl [--variant V3] [--by corruption|scenario|kind]
"""
import argparse
import collections
import json


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("decisions_dir")
    ap.add_argument("gold")
    ap.add_argument("--variant", default="V3")
    ap.add_argument("--by", default="corruption")
    a = ap.parse_args(argv)
    gold = {json.loads(l)["id"]: json.loads(l) for l in open(a.gold) if l.strip()}
    dec = {json.loads(l)["id"]: json.loads(l) for l in open(f"{a.decisions_dir}/decisions_{a.variant}.jsonl")
           if l.strip()}
    agg = collections.defaultdict(lambda: collections.Counter())
    for i, d in dec.items():
        g = gold[i]
        key = str(g.get(a.by) or "none")
        c = agg[key]
        c["n"] += 1
        if d["status"] == "accept":
            c["accepted"] += 1
            if g["kind"] == "answerable" and d.get("minor") == g.get("minor"):
                c["right"] += 1
            else:
                c["wrong"] += 1
        elif d["status"] == "review":
            c["review"] += 1
        else:
            c["abstain"] += 1
    print(f"{a.by:<16} {'n':>4} {'accept':>6} {'wrong':>5} {'acc_among_accepted':>18} {'to_person':>9}")
    for k in sorted(agg):
        c = agg[k]
        acc = f"{c['right'] / c['accepted']:.3f}" if c["accepted"] else "-"
        print(f"{k:<16} {c['n']:>4} {c['accepted']:>6} {c['wrong']:>5} {acc:>18} {(c['review'] + c['abstain']) / c['n']:>9.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
