"""Compare the owner's blind answers with the answer key, and score again with the owner's answers.

    python scripts/indian/check_blind.py
"""
import json
from pathlib import Path

from score import score

D = Path(__file__).resolve().parents[2] / "results/indian"


def compare():
    rows = [json.loads(x) for x in (D / "test.jsonl").read_text().splitlines()]
    mine = json.loads((D / "owner_check.json").read_text())["answers"]
    key = {r["id"]: r["answer"] for r in rows}
    differ = {k: {"key": key[k], "owner": v["owner"]} for k, v in mine.items() if v["owner"] != key[k]}
    return len(mine), differ, score(rows), score([{**r, "answer": mine[r["id"]]["owner"]} if r["id"] in mine else r for r in rows])


if __name__ == "__main__":
    n, differ, a, b = compare()
    print(f"{n - len(differ)} of {n} blind answers match the key. Different: {differ}")
    for s in ("plain Patram", "Pramaan v4", "five readings"):
        x, y = a[s + "|all"], b[s + "|all"]
        print(f"{s:14} accepted {x['accepted']}, wrong with our key {x['wrong']}, wrong with the owner's answers {y['wrong']}")
