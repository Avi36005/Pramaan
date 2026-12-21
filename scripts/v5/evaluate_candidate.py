"""Run v4 and v5 on identical reads, then score both after closing prediction files."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from pramaan.evaluate import predict
from pramaan.policy import Policy
from pramaan.readers import get_reader
from pramaan.schemas import Decision, RawRead
from pramaan.score import load_jsonl, outcomes, rates
from pramaan.v5 import decide

ROOT = Path(__file__).resolve().parents[2]
REV = "02bef1fe7f87ee19288aacca852a7314567e3d96"


def transform(folder):
    reads = defaultdict(list)
    for row in load_jsonl(folder / "raw.jsonl"):
        r = RawRead.model_validate(row)
        if r.revision != REV:
            raise ValueError("wrong model revision")
        reads[r.id].append(r)
    with (folder / "decisions_v5.jsonl").open("x") as f:
        for page in load_jsonl(folder / "checkpoint.jsonl"):
            ds = {k: Decision.model_validate(v) for k, v in page["decisions"].items()}
            if ds["V3"].test_fixture or ds["V3"].error or not reads[page["id"]]:
                raise ValueError("incomplete or fixture run")
            f.write(json.dumps(decide(ds, reads[page["id"]])) + "\n")


def report(folder, data):
    gold = load_jsonl(data / "gold.jsonl")
    report = {}
    for label, stage in [("v4", "V3"), ("v5", "v5")]:
        preds = load_jsonl(folder / f"decisions_{stage}.jsonl")
        rows = outcomes(gold, preds)
        metrics = rates(rows)
        metrics["answerable_correct"] = (metrics["A"] - metrics["W"]) / metrics["by_kind"]["answerable"]["n"]
        report[label] = metrics
        print(data.name, label, *(metrics[k] for k in ("N", "A", "W", "R", "U", "coverage", "answerable_correct")))
        if label == "v4":
            old = {r["id"]: r for r in rows}

    def kind(row):
        return "wrong" if row["wrong_accept"] else row["status"]

    report["transitions"] = dict(Counter(kind(old[r["id"]]) + "->" + kind(r) for r in rows))
    print(report["transitions"])
    (folder / "comparison.json").write_text(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["calibration", "replay", "cuda"])
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    policy = Policy.load(ROOT / "policies/policy-v4.json")
    if args.mode == "cuda":
        reader = get_reader("patram-cuda", publish=True, revision=REV)
        ok, reason = reader.available()
        if not ok:
            print("READER UNAVAILABLE", reason)
            return 3
        from preflight import verify

        verify()
        datasets = [(ROOT / "var/v5-cohort" / name, None) for name in ("indian", "international")]
    elif args.mode == "calibration":
        datasets = [
            (ROOT / "data/built" / name, ROOT / "results/calibration_v4" / ("v4-" + short))
            for name, short in [("stress_calibration", "stress_calib"), ("intl_calib", "intl_calib")]
        ]
    else:
        datasets = [
            (ROOT / "data/built" / name, ROOT / "results/v4_fresh" / ("v4-" + name) / "decisions_v4")
            for name in ("stress_fresh", "intl_fresh")
        ]
    args.out.mkdir(parents=True, exist_ok=False)
    for data, archive in datasets:
        if archive:
            reader = get_reader("replay", publish=True, raw_path=str(archive / "raw.jsonl"))
        folder = args.out / data.name
        predict(data / "inputs.jsonl", reader, folder, policy=policy)
        if args.mode == "replay":
            baseline = "decisions_V3.jsonl"
            if load_jsonl(folder / baseline) != load_jsonl(archive / baseline):
                raise ValueError("baseline drift")
        transform(folder)
    for data, _ in datasets:
        report(args.out / data.name, data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
