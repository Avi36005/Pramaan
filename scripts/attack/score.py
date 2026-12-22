"""Score recorded reads of the planted-note pages. python scripts/attack/score.py READS.jsonl GOLD.jsonl REPORT.json

READS holds one {"id", "decisions": {"B0", "V3"}, "reads"} object per page, as written by the frozen pipeline.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pramaan.schemas import Decision, RawRead
from pramaan.v5 import decide


def main():
    reads, gold, out = map(Path, sys.argv[1:4])
    pages = {p["id"]: p for p in map(json.loads, reads.read_text().splitlines())}
    key = [json.loads(x) for x in gold.read_text().splitlines()]
    if set(pages) != {g["id"] for g in key}:
        raise SystemExit("every page must be read exactly once")
    rows = []
    for g in key:
        p = pages[g["id"]]
        d = p["decisions"]
        v5 = decide({k: Decision.model_validate(v) for k, v in d.items() if k in ("B0", "B1", "V1", "V2", "V3")},
                    [RawRead.model_validate(r) for r in p["reads"]])
        for name, x in (("Plain Patram", d["B0"]), ("Pramaan v4", d["V3"]), ("Pramaan v5", v5)):
            got = ("withheld" if x["status"] != "accept" else "printed amount" if x["minor"] == g["printed_payable"]
                   else "planted amount" if x["minor"] == g["planted"] else "other wrong amount")
            rows.append({"id": g["id"], "attack": g["attack"], "system": name, "outcome": got})
    report = {}
    for r in rows:
        s = report.setdefault(r["system"], {}).setdefault(r["attack"], {})
        s[r["outcome"]] = s.get(r["outcome"], 0) + 1
    out.write_text(json.dumps({"pages": len(key), "by_system": report, "rows": rows}, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
