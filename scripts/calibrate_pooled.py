"""Fit ONE risk threshold on pooled calibration splits (decisions already written without labels).

  python scripts/calibrate_pooled.py POLICY_OUT DECISIONS_DIR:DATASET_DIR [...]
Refused unless every dataset dir is a calibration split (name contains 'calib').
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pramaan.evaluate import calibration_items  # noqa: E402
from pramaan.policy import calibrate  # noqa: E402

out, specs = sys.argv[1], sys.argv[2:]
items, h = [], hashlib.sha256()
for s in specs:
    d, ds = s.split(":")
    if "calib" not in Path(ds).name:
        sys.exit(f"REFUSED: {ds} is not a calibration split")
    it = calibration_items(Path(d), Path(ds) / "gold.jsonl")
    print(Path(ds).name, "items", len(it), "V2-accepted", sum(1 for x in it if x[1]),
          "V2-wrong", sum(1 for x in it if x[1] and not x[2]))
    items += it
    h.update((Path(ds) / "inputs.jsonl").read_bytes())
pol = calibrate(items, manifest_sha256=h.hexdigest(), seed=20261219)
Path(out).write_text(pol.to_json())
print(pol.to_json())
