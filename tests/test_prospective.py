import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_prospective_recount_matches_report(capsys):
    spec = importlib.util.spec_from_file_location("cp", ROOT / "scripts/v5/check_prospective.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main() == 0
    assert "769 of 1080" in capsys.readouterr().out
