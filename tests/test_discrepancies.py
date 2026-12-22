import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_subgroups_and_discrepancies_match_raw_files(capsys):
    spec = importlib.util.spec_from_file_location("dis", ROOT / "scripts/audit/discrepancies.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main([]) == 0
    r = mod.build()
    g, photo = r["groups"], r["discrepancies"]["indian_photocopies"]["direct"]["INR"]
    assert (g["answerable"]["direct"]["wrong"], g["answerable"]["v4"]["wrong"]) == (14, 1)
    assert (g["payable_differs_from_total"]["direct"]["pages"], g["payable_differs_from_total"]["v4"]["wrong"]) == (328, 1)
    assert (g["indian_photocopies"]["direct"]["wrong"], g["indian_photocopies"]["v4"]["wrong"]) == (5, 0)
    assert photo["overstated_minor"] + photo["understated_minor"] == 41_026_600
    assert next(e for e in photo["entries"] if e["id"] == "3e940d4e338e")["gap_minor"] == 20_000_000
