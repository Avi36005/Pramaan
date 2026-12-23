"""Add up GPU jobs, Patram calls and cost from the published files. Standard library only, no project code.

python scripts/audit/compute.py            print the totals and compare with the saved summary
python scripts/audit/compute.py --write    rewrite the saved summary (also used by the website)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES, OUT = ROOT / "results", ROOT / "dashboard/src/compute.json"


def summary():
    log = json.loads((RES / "compute/runs.json").read_text())
    phases = {}
    for r in log["runs"]:
        p = phases.setdefault(r["phase"], {"phase": r["phase"], "jobs": 0, "wall_seconds": 0, "cents": 0})
        p["jobs"] += 1
        p["wall_seconds"] += r["wall_seconds"]
        p["cents"] += round(r["counted_usd"] * 100)
    calls = {}
    for f in sorted(RES.rglob("raw.jsonl")):
        if "colab_notebook_check" in f.parts:  # ran on Colab, not Modal
            continue
        for line in f.read_text().splitlines():
            d = json.loads(line)
            # Later versions reuse stored reads, so the same read can sit in two files. Count it once.
            calls[d["page_sha256"], d["prompt_sha256"], json.dumps(d["crop"]), d["output"], d["elapsed_s"]] = d["elapsed_s"]
    seconds = list(calls.values())
    for name in ("v5_prospective", "planted_notes", "receipts_dev", "receipts_test"):
        for line in (RES / name / "reads.jsonl").read_text().splitlines():
            seconds += [r["elapsed_s"] for r in json.loads(line)["reads"]]
    later = sum(round(r["counted_usd"] * 100) for r in log["runs"] if r["date_ist"] >= "2026-12-22")
    return {"gpu": log["gpu"], "jobs": len(log["runs"]), "wall_seconds": sum(r["wall_seconds"] for r in log["runs"]),
            "calls": len(seconds), "model_seconds": round(sum(seconds)), "billed_cents": round(log["billed_usd"]["amount"] * 100),
            "estimated_cents": later, "guard_cents": sum(p["cents"] for p in phases.values()), "phases": list(phases.values())}


if __name__ == "__main__":
    s = summary()
    if "--write" in sys.argv:
        OUT.write_text(json.dumps(s, indent=1) + "\n")
    for p in s["phases"]:
        print(f"{p['phase']:<52}{p['jobs']:>3} jobs {p['wall_seconds'] / 3600:>6.2f} h  ${p['cents'] / 100:.2f}")
    print(f"{s['jobs']} jobs, {s['wall_seconds'] / 3600:.1f} hours of job time, {s['calls']:,} published Patram calls, "
          f"{s['model_seconds'] / 3600:.1f} hours of model time, ${s['guard_cents'] / 100:.2f} counted")
    same = json.loads(OUT.read_text()) == s
    print("MATCHES THE SAVED SUMMARY" if same else "DIFFERS FROM THE SAVED SUMMARY")
    sys.exit(not same)
