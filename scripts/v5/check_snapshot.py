"""Verify the published dashboard numbers against the frozen v4 rows and v5 changes."""
import json
from pathlib import Path

from pramaan.score import load_jsonl, outcomes, rates

ROOT = Path(__file__).resolve().parents[2]


def verify(name, study):
    gold = load_jsonl(ROOT / "data/built" / name / "gold.jsonl")
    baseline = ROOT / "results/v4_fresh" / f"v4-{name}" / "decisions_v4/decisions_V3.jsonl"
    rows = {p["id"]: p for p in load_jsonl(baseline)}
    changed = set()
    for version in ("v4", "v5"):
        if version == "v5":
            for change in study["changes"]:
                pid = change["id"]
                if pid in changed or pid not in rows:
                    raise ValueError("duplicate or unknown changed page")
                changed.add(pid)
                rows[pid].update({k: change[k] for k in ("status", "minor", "unit")})
        actual = rates(outcomes(gold, list(rows.values())))
        for key, value in actual.items():
            if study[version][key] != value:
                raise ValueError(f"{name} {version} mismatch for {key}")
    return len(changed)


if __name__ == "__main__":
    snapshot = json.loads((ROOT / "dashboard/src/v5.json").read_text())
    for dataset in ("stress_fresh", "intl_fresh"):
        print(dataset, verify(dataset, snapshot[dataset]), "changed pages verified")
