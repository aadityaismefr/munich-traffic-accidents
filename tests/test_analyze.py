from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.analyze import run                      # noqa: E402
from src.clean import clean, load_raw            # noqa: E402

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "verkehrsunfaelle_sample.csv"


@pytest.fixture(scope="module")
def result():
    return run(clean(load_raw(FIXTURE)))


def test_all_charts_are_written(result):
    out = Path(__file__).resolve().parents[1] / "output"
    for name in ("01_trend.png", "02_seasonality.png",
                 "03_annual.png", "04_indexed.png"):
        assert (out / name).stat().st_size > 5_000


def test_findings_have_every_category(result):
    assert set(result["seasonality"]) == set(result["trend"])
    assert len(result["seasonality"]) == 3


def test_seasonality_index_is_centred(result):
    """An index built against the category's own mean must straddle 100."""
    for stats in result["seasonality"].values():
        assert stats["best_index"] < 100 < stats["worst_index"]


def test_alcohol_declines_faster_than_overall(result):
    """The fixture encodes a steeper decline for alcohol accidents."""
    assert result["trend"]["Alcohol-related"]["change_pct"] < \
           result["trend"]["All accidents"]["change_pct"]
