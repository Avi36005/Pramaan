import json

import pytest

from scripts.v5.check_snapshot import ROOT, verify


def snapshot():
    return json.loads((ROOT / "dashboard/src/v5.json").read_text())


@pytest.mark.parametrize("name", ["stress_fresh", "intl_fresh"])
def test_candidate_snapshot(name):
    study = snapshot()[name]
    assert verify(name, study) == len(study["changes"])


def test_reject_repeated_page():
    study = snapshot()["intl_fresh"]
    study["changes"].append(study["changes"][0])
    with pytest.raises(ValueError, match="duplicate"):
        verify("intl_fresh", study)


def test_reject_inflated_coverage():
    study = snapshot()["stress_fresh"]
    study["v5"]["coverage"] = 1
    with pytest.raises(ValueError, match="coverage"):
        verify("stress_fresh", study)
