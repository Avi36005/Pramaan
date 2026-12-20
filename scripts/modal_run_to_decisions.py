"""Turn stored Patram reads from a Modal run into decisions (replay), then optionally score or calibrate.

  python scripts/modal_run_to_decisions.py RUN_OUTPUT.json DATASET_DIR OUT_DIR [--policy P] [--score] [--calibrate P_OUT]

Predictions (decisions_*.jsonl) are written first from the stored reads alone. The answer key is opened only
afterwards, by --score or --calibrate, which are separate steps. --calibrate is refused unless the dataset is
the calibration split.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pramaan.evaluate import calibration_items, manifest_sha, predict, score_run  # noqa: E402
from pramaan.policy import Policy, calibrate  # noqa: E402
from pramaan.readers import get_reader  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_output", help="stdout.json or partial.jsonl written by the Modal child")
    ap.add_argument("dataset_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--policy")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--calibrate", metavar="POLICY_OUT")
    a = ap.parse_args(argv)
    src, ds, out = Path(a.run_output), Path(a.dataset_dir), Path(a.out_dir)
    lines = [l for l in src.read_text().splitlines() if l.strip()]
    if src.suffix == ".json":
        results = json.loads(lines[-1])["results"]
    else:
        results = [json.loads(l) for l in lines]
    reads = [x for r in results for x in r.get("reads", [])]
    answered = {r["id"] for r in results if r.get("reads")}
    out.mkdir(parents=True, exist_ok=True)
    raw = out.parent / (out.name + ".raw.jsonl")
    raw.write_text("".join(json.dumps(x) + "\n" for x in reads))
    # manifest restricted to pages that actually came back (a cut-short run is reported as partial)
    man_rows = [l for l in (ds / "inputs.jsonl").read_text().splitlines() if l.strip()]
    kept = [l for l in man_rows if json.loads(l)["id"] in answered]
    man = out.parent / (out.name + ".inputs.jsonl")
    man.write_text("\n".join(kept) + "\n")
    (ds / "pages").exists()  # pages are resolved relative to the manifest's directory
    man_local = ds / f".replay_{out.name}.inputs.jsonl"
    man_local.write_text("\n".join(kept) + "\n")
    try:
        reader = get_reader("replay", publish=True, raw_path=str(raw))
        policy = Policy.load(a.policy) if a.policy else None
        s = predict(man_local, reader, out, policy=policy,
                    config={"dataset": ds.name, "pages_returned": len(kept), "pages_in_split": len(man_rows)})
    finally:
        man_local.unlink(missing_ok=True)
    print(json.dumps({"predict": s, "pages_returned": len(kept), "pages_in_split": len(man_rows)}))
    if a.calibrate:
        if "calibration" not in ds.name:
            print("REFUSED: calibration only on the calibration split")
            return 2
        items = calibration_items(out, ds / "gold.jsonl")
        pol = calibrate(items, manifest_sha256=manifest_sha(ds / "inputs.jsonl"), seed=20261219)
        Path(a.calibrate).parent.mkdir(parents=True, exist_ok=True)
        Path(a.calibrate).write_text(pol.to_json())
        print(pol.to_json())
    if a.score:
        m = score_run(out, ds / "gold.jsonl")
        print(json.dumps({v: {k: r[k] for k in ("N", "A", "W", "R", "U", "accepted_accuracy", "coverage",
                                                  "silent_error_share", "correct_automated_share")}
                          for v, r in m["variants"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
