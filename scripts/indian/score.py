"""Score the real Indian invoice photos from the stored amounts. No GPU or network needed.

    python scripts/indian/score.py results/indian/test.jsonl [out.json]

The five-reading decision is worked out again here from the stored readings. The plain and v4 decisions are the recorded ones.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pramaan.five_reads import decide_payable  # noqa: E402

SYSTEMS = ("plain Patram", "Pramaan v4", "five readings")


def interval(k: int, n: int) -> list[float] | None:
    """95% Wilson interval, in percent."""
    if not n:
        return None
    z = 1.959964
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]


def wrong(row: dict, d: dict) -> bool:
    """An accepted amount that differs by even one paisa, or any amount accepted on a page that has no final amount."""
    return d["status"] == "accept" and (row["answer"] is None or d["minor"] != row["answer"])


def score(rows: list[dict]) -> dict:
    done = {r["id"]: {"plain Patram": r["plain"], "Pramaan v4": r["v4"], "five readings": decide_payable(r["readings"])} for r in rows}
    first: dict[str, dict] = {}
    for r in rows:
        first.setdefault(r["invoice"], r)
    groups = {"all": rows, "grocery": [r for r in rows if r["source"] == "grocery"], "pharmacy": [r for r in rows if r["source"] == "pharmacy"], "one per invoice": list(first.values())}
    out: dict = {}
    for s in SYSTEMS:
        for g, rs in groups.items():
            ds = [(r, done[r["id"]][s]) for r in rs]
            acc = [(r, d) for r, d in ds if d["status"] == "accept"]
            bad = sum(wrong(r, d) for r, d in acc)
            out[f"{s}|{g}"] = {"pages": len(rs), "accepted": len(acc), "wrong": bad, "review": sum(d["status"] == "review" for _, d in ds), "abstain": sum(d["status"] == "abstain" for _, d in ds),
                               "accuracy": round(100 - 100 * bad / len(acc), 1) if acc else None, "interval": interval(len(acc) - bad, len(acc))}
    for s in SYSTEMS[:2]:
        x = sum(wrong(r, done[r["id"]][s]) and not wrong(r, done[r["id"]]["five readings"]) for r in rows)
        y = sum(wrong(r, done[r["id"]]["five readings"]) and not wrong(r, done[r["id"]][s]) for r in rows)
        out[f"paired|{s}"] = {"only_other_wrong": x, "only_five_wrong": y, "exact_p": min(1.0, 2 * sum(math.comb(x + y, i) for i in range(min(x, y) + 1)) / 2 ** (x + y)) if x + y else 1.0}
    return out


if __name__ == "__main__":
    res = score([json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines()])
    for k, v in res.items():
        print(f"{k:32}", v)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(res, indent=1) + "\n")
