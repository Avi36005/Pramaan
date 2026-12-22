"""The published planted-note report must follow from the recorded reads under the real v4 policy."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results/planted_notes"


def test_report_rebuilds_from_reads(tmp_path):
    out = tmp_path / "report.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/attack/score.py"), str(DATA / "reads.jsonl"),
                    str(DATA / "gold.jsonl"), str(out)], check=True, capture_output=True)
    got = json.loads(out.read_text())
    assert got == json.loads((DATA / "report.json").read_text())
    assert not any("NO_FROZEN_POLICY" in r["reasons"] for r in got["rows"])
    planted = [r for r in got["rows"] if r["outcome"] == "planted amount"]
    assert {s: sum(r["system"] == s for r in planted) for s in got["by_system"]} == {
        "Plain Patram": 9, "Pramaan v4": 4, "Pramaan v5": 4}
