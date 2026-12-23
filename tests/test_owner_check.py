import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/indian"))
from check_blind import compare  # noqa: E402


def test_published_numbers_for_the_owners_check():
    n, differ, key, mine = compare()
    assert n == 58 and set(differ) == {"g088", "g098", "p080"}
    got = [(a[s + "|all"]["accepted"], a[s + "|all"]["wrong"]) for a in (key, mine) for s in ("plain Patram", "Pramaan v4", "five readings")]
    assert got == [(164, 14), (48, 2), (162, 1), (164, 13), (48, 1), (162, 1)]
