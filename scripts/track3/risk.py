"""Resample whole source invoices, keeping all methods and variants paired."""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "docs/track3"


def interval(values):
    ordered = sorted(values)
    return f"{ordered[50]:.1f}–{ordered[1949]:.1f}"


def report(folder):
    rows = [json.loads(line) for line in (folder / "transitions.jsonl").read_text().splitlines()]
    calls = json.loads((folder / "calls.json").read_text())
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row)
    assert all(len(group) == 3 for group in groups.values())
    n = len(rows)
    rng = random.Random(42)
    draws = [rng.choices(list(groups), k=len(groups)) for _ in range(2000)]
    print(f"\n## {folder.name} · {n} pages from {len(groups)} sources\n")
    print("|Method|Coverage|Accepted accuracy|Review|Abstain|Wrong|Errors/1k (95%)|Fewer/1k vs B0 (95%)|Calls/page|Mean s/page|")
    print("|---|" + "---:|" * 9)
    for method, cost in calls.items():
        counts = Counter(row[method] for row in rows)
        wrong = counts["wrong"]
        accepted = counts["correct"] + wrong
        errors = {k: sum(r[method] == "wrong" for r in g) for k, g in groups.items()}
        rates = [1000 * sum(errors[k] for k in sample) / n for sample in draws]
        rate = 1000 * wrong / n
        if method == "B0":
            base, baseline = rate, rates
        diff = interval([x - y for x, y in zip(baseline, rates)])
        print(f"|{method}|{accepted/n:.2%}|{counts['correct']/accepted:.2%}|"
              f"{counts['review']/n:.2%}|{counts['abstain']/n:.2%}|{wrong}|"
              f"{rate:.1f} ({interval(rates)})|{base-rate:.1f} ({diff})|"
              f"{cost['calls_per_page']:.2f}|{cost['seconds_per_page']:.2f}|")


if __name__ == "__main__":
    print("# Recorded payable decisions\n")
    print("Each page has one target. Rates per 1,000 use all pages. Intervals use 2,000 "
          "paired source bootstrap draws with seed 42. A zero-error sample has a degenerate "
          "bootstrap interval and cannot establish zero future risk. Timings sum recorded "
          "model calls. Methods differ in coverage and compute.")
    for name in ("stress_fresh", "intl_fresh"):
        report(ROOT / name)
