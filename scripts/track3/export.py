"""Validate recorded inputs and compare observed operating points. No model calls."""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from compare import index, read, require

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from pramaan import prompts
from pramaan.score import outcomes, rates


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def write(file, data):
    file.write_text("".join(json.dumps(x) + "\n" for x in data), encoding="utf-8")


def extract(ds, expected, dest):
    data = ROOT / "data/built" / ds
    src = ROOT / "results/v4_fresh" / ("v4-" + ds)
    out = dest / "export" / ds
    out.mkdir(parents=True)
    manifest = index(read(data / "inputs.jsonl"), "manifest")
    require(len(manifest) == expected, "unexpected manifest count")
    for row in manifest.values():
        require(digest(data / row["path"]) == row["file_sha256"], row["id"])
    gold = read(data / "gold.jsonl")
    labels = index(gold, "gold")
    require(labels.keys() == manifest.keys(), "gold differs from manifest")
    write(out / "gold.jsonl", [{k: g[k] for k in ("id", "task", "kind", "minor")} for g in gold])
    raw = {}
    for version in ("v4", "v3"):
        folder = src / ("decisions_v4" if version == "v4" else "decisions_v3code")
        cfg = json.loads((folder / "config.json").read_text())
        require(cfg["manifest_sha256"] == digest(data / "inputs.jsonl"), f"{version} manifest mismatch")
        require(cfg["policy_sha256"] == digest(ROOT / f"policies/policy-{version}.json"), "policy mismatch")
        raw[version] = read(folder / "raw.jsonl")
        # Frozen config omits A2. Check against the actual versioned prompt without altering it.
        task = "payable_now"
        expected_prompts = {
            p.id: p.sha256 for p in [prompts.b0(task), prompts.b1(task), prompts.audit(task), prompts.reread()]
        }
        require(set(expected_prompts.values()) <= set(cfg["prompts"].values()), "frozen prompt mismatch")
        if version == "v4":
            summary = prompts.summary(task)
            expected_prompts[summary.id] = summary.sha256
        for r in raw[version]:
            require(
                r["reader_kind"] in {"patram-modal", "patram-cuda"}
                and r["id"] in manifest
                and r["revision"] == "02bef1fe7f87ee19288aacca852a7314567e3d96"
                and r["prompt_sha256"] == expected_prompts.get(r["prompt_id"]),
                "unverified read",
            )
    require(
        [r for r in raw["v4"] if not r["prompt_id"].startswith("A2_")] == raw["v3"],
        "v3 evidence differs from the shared reads",
    )
    original, performance, cli, states = {}, {}, [], {}
    for method, stage in [("B0", "B0"), ("B1", "B1"), ("V1", "V1"), ("v3", "V3"), ("v4", "V3")]:
        run = "decisions_v3code" if method == "v3" else "decisions_v4"
        file = src / run / f"decisions_{stage}.jsonl"
        pred = read(file)
        require(index(pred, method).keys() == manifest.keys(), f"{method} ID mismatch")
        require(all(r["variant"] == stage and not r["test_fixture"] for r in pred), "stage or fixture mismatch")
        joined = outcomes(gold, pred)
        original[method] = rates(joined)
        states[method] = {
            r["id"]: ("correct" if r["correct"] else "wrong" if r["wrong_accept"] else r["status"]) for r in joined
        }
        export = out / f"{method}.jsonl"
        write(export, [{k: r[k] for k in ("id", "task", "status", "minor", "variant", "error")} for r in pred])
        cli += ["--system", f"{method}={export}"]
        source = raw["v3" if method == "v3" else "v4"]
        if method in ("B0", "B1", "V1"):
            prefix = "B0_" if method == "B0" else "B1_"
            source = [r for r in source if r["prompt_id"].startswith(prefix)]
        times = defaultdict(float)
        for r in source:
            times[r["id"]] += r["elapsed_s"]
        require(times.keys() == manifest.keys(), "read IDs differ")
        performance[method] = {
            "calls": len(source),
            "calls_per_page": len(source) / expected,
            "prompts": Counter(r["prompt_id"] for r in source),
            "seconds_per_page": sum(times.values()) / expected,
            "p50_page_s": median(times.values()),
            "total_model_s": sum(times.values()),
            "accepted_unknown_unit": sum(r["status"] == "accept" and not r.get("unit") for r in pred),
            "accepted_conflicting_unit": sum(
                r["status"] == "accept" and bool(r.get("unit")) and r["unit"] != labels[r["id"]]["unit"] for r in pred
            ),
        }
    reports = dest / "reports" / ds
    subprocess.run(
        [
            sys.executable,
            "-B",
            str(Path(__file__).with_name("compare.py")),
            "--expected",
            str(expected),
            "--gold",
            str(out / "gold.jsonl"),
            *cli,
            "--target",
            "v4",
            "--out",
            str(reports),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    result = json.loads((reports / "report.json").read_text())
    for method, s in result["systems"].items():
        r = original[method]
        for k, key in {
            "accepted": "A",
            "wrong": "W",
            "review": "R",
            "abstain": "U",
            "processing_errors_in_review": "processing_errors",
            "accepted_accuracy": "accepted_accuracy",
            "coverage": "coverage",
            "silent_error_share": "silent_error_share",
        }.items():
            require(s[k] == r[key], f"{method} differs on {k}")
        if method != "v4":
            pairs = Counter((states[method][i], states["v4"][i]) for i in manifest)
            matrix = result["comparisons"][method]["from_rows_to_target_columns"]
            require(all(matrix[a][b] == n for (a, b), n in pairs.items()), "transition mismatch")
        print(
            ds,
            method,
            *(s[k] for k in ("accepted", "wrong", "review", "abstain")),
            round(s["accepted_accuracy"] * 100, 2),
            performance[method]["calls"],
            round(performance[method]["seconds_per_page"], 2),
        )
    write(
        reports / "transitions.jsonl",
        [{"id": i, "group": labels[i]["group"], **{m: s[i] for m, s in states.items()}} for i in sorted(manifest)],
    )
    (reports / "calls.json").write_text(json.dumps(performance, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    dest = parser.parse_args().destination
    dest.mkdir(parents=True, exist_ok=False)
    for name, n in (("stress_fresh", 300), ("intl_fresh", 180)):
        extract(name, n, dest)
