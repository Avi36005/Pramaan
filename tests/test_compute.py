import subprocess
import sys
from pathlib import Path


def test_compute_summary_matches_the_run_log():
    script = Path(__file__).resolve().parents[1] / "scripts/audit/compute.py"
    r = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert r.returncode == 0 and "MATCHES THE SAVED SUMMARY" in r.stdout, r.stdout + r.stderr
