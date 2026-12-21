"""Export candidate metrics and changed IDs only after the historical replay."""

import json
import sys
from pathlib import Path

from pramaan.score import load_jsonl, outcomes, rates

root = Path(__file__).resolve().parents[2]
out = {}
for name in ("stress_fresh", "intl_fresh"):
    folder = Path(sys.argv[1]) / name
    summary = json.loads((folder / "comparison.json").read_text())
    gold = load_jsonl(root / "data/built" / name / "gold.jsonl")
    groups = {p["id"]: p["group"] for p in gold}
    versions = {}
    for method, suffix in [("v4", "V3"), ("v5", "v5")]:
        decisions = load_jsonl(folder / f"decisions_{suffix}.jsonl")
        metrics = rates(outcomes(gold, decisions))
        assert all(summary[method][k] == v for k, v in metrics.items())
        versions[method] = {p["id"]: p for p in decisions}
    changes = []
    sources = set()
    for pid, row in versions["v5"].items():
        old = versions["v4"][pid]
        if (old["status"], old["minor"]) == (row["status"], row["minor"]):
            continue
        if row["status"] == "accept":
            sources.add(groups[pid])
        changes.append(
            {
                "id": pid,
                "status": row["status"],
                "minor": row["minor"],
                "unit": row["unit"],
                "reason": row["reason_codes"][-1],
            }
        )
    out[name] = {**summary, "changes": changes, "recoveredSources": len(sources)}
(root / "dashboard/src/v5.json").write_text(json.dumps(out, indent=2) + "\n")
