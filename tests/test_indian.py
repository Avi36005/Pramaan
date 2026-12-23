"""The published real-photo numbers must follow from the stored amounts, and nothing personal may be stored."""
import json
import re
from pathlib import Path

import pytest

from scripts.indian.score import score

D = Path(__file__).resolve().parents[1] / "results/indian"
PARTS = [p.stem for p in sorted(D.glob("*.jsonl"))]


@pytest.mark.parametrize("part", PARTS)
def test_scores_are_rederived(part):
    rows = [json.loads(x) for x in (D / f"{part}.jsonl").read_text().splitlines()]
    assert len(rows) == {"practice": 94, "test": 209}[part]
    assert score(rows) == json.loads((D / f"{part}.score.json").read_text())


@pytest.mark.parametrize("part", PARTS)
def test_rows_hold_amounts_only(part):
    keys = {"id", "source", "file", "covered_sha256", "invoice", "answer", "plain", "v4", "readings"}
    for x in (D / f"{part}.jsonl").read_text().splitlines():
        r = json.loads(x)
        assert set(r) == keys and re.fullmatch(r"[\w.-]+", r["file"])
        assert all(v is None or isinstance(v, int) for v in r["readings"].values())


def test_published_v4_numbers():
    t = json.loads((D / "v4_test_score.json").read_text())
    p, v = t["plain Patram (B0)"]["all"], t["Pramaan v4 (V3)"]["all"]
    assert (p["pages"], p["accepted"], p["wrong"], v["accepted"], v["wrong"]) == (209, 164, 14, 48, 2)


def test_published_five_reading_numbers():
    s = json.loads((D / "test.score.json").read_text())
    got = {k: (s[k + "|all"]["accepted"], s[k + "|all"]["wrong"]) for k in ("plain Patram", "Pramaan v4", "five readings")}
    assert got == {"plain Patram": (164, 14), "Pramaan v4": (48, 2), "five readings": (162, 1)}
