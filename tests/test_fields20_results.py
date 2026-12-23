"""The published 20-field numbers must follow from the stored reads."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("part,accepted,wrong,plain_wrong", [("test", 3054, 2, 95), ("practice", 1222, 1, 39)])
def test_scores_are_rederived(part, accepted, wrong, plain_wrong, tmp_path):
    d, out = ROOT / "results/fields20" / part, tmp_path / "s.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/fields/score.py"), str(d / "reads.jsonl"), str(d / "gold.jsonl"), str(out)], check=True, capture_output=True)
    s = json.loads(out.read_text()); assert s == json.loads((d / "score.json").read_text())
    assert (s["Pramaan Fields"]["accepted"], s["Pramaan Fields"]["wrong_accepts"], s["Plain Patram"]["wrong_accepts"]) == (accepted, wrong, plain_wrong)


@pytest.mark.parametrize("part", ["test", "practice"])
def test_reads_belong_to_the_listed_pages_and_locked_prompts(part):
    from pramaan.fields import VIEWS, prompt
    d = ROOT / "results/fields20" / part; load = lambda n: [json.loads(x) for x in (d / n).read_text().splitlines()]
    reads = load("reads.jsonl"); assert {r["id"] for r in reads} == {r["id"] for r in load("inputs.jsonl")} == {r["id"] for r in load("gold.jsonl")}
    want = [prompt(v).sha256 for v in VIEWS]
    for r in reads:
        assert [x["prompt_sha256"] for x in r["reads"]] == want and all(x["revision"].startswith("02bef1fe") and x["reader_kind"] == "patram-cuda" for x in r["reads"])


def test_no_answers_in_the_reader_inputs():
    for part in ("test", "practice"):
        for l in (ROOT / "results/fields20" / part / "inputs.jsonl").read_text().splitlines(): assert set(json.loads(l)) == {"id", "path", "file_sha256"}
