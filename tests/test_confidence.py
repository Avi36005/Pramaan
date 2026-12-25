import importlib.util, json, math
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("conf_score", ROOT / "scripts/confidence/score.py"); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)


def test_confidence_uses_only_the_tokens_of_the_value():
    text = '{"a": "12", "b": null, "cgst": "9.50"}'; ends = list(range(1, len(text) + 1)); logp = [-9.0] * len(text)
    a, b = S.span(text, "cgst"); assert text[a:b] == "9.50"
    for i in range(a, b): logp[i] = -0.5
    logp[a] = -1.5; r = {"text": text, "ends": ends, "logp": logp}
    assert S.conf(r, a, b) == (-1.5, -0.75) and S.conf(r)[0] == -9.0 and S.span(text, "igst") is None


def test_same_share_and_cut_off():
    rows = [(-0.1, 0, False), (-0.2, 0, True), (-0.2, 0, False), (-0.9, 0, True)]
    assert S.same_share(rows, 1, 0) == 0 and S.same_share(rows, 2, 0) == 0.5 and S.same_share(rows, 4, 0) == 2
    assert S.practice_cut(rows, 0) == -0.1 and S.practice_cut([(-0.1, 0, True)], 0) is None and S.practice_cut([(-math.inf, 0, False)], 0) is None


@pytest.mark.skipif(not (S.C / "score.json").exists(), reason="confidence reads not stored yet")
def test_published_confidence_numbers_recompute(monkeypatch):
    monkeypatch.setattr(S.sys, "argv", ["score.py"]); assert S.main() == 0
