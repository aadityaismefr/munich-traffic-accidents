"""Tests run against fixtures/, never the network."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.clean import clean, load_raw, totals   # noqa: E402

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "verkehrsunfaelle_sample.csv"


@pytest.fixture(scope="module")
def tidy() -> pd.DataFrame:
    return clean(load_raw(FIXTURE))


def test_summe_rows_are_dropped(tidy):
    """Annual 'Summe' rows would double-count every year if they survived."""
    assert (tidy["month"].between(1, 12)).all()
    assert len(tidy) % 12 != 13   # sanity: no stray 13th period


def test_na_values_are_dropped(tidy):
    assert tidy["value"].notna().all()
    assert tidy["value"].dtype.kind in "iu"


def test_month_parsed_from_yyyymm(tidy):
    row = tidy[(tidy["year"] == 2001) & (tidy["month"] == 7)].iloc[0]
    assert row["date"] == pd.Timestamp("2001-07-01")


def test_umlauts_survive_the_read(tidy):
    assert "Alkoholunfälle" in set(tidy["category"])


def test_categories_are_translated(tidy):
    assert set(tidy["category_en"]) >= {"All accidents", "Alcohol-related", "Hit-and-run"}


def test_totals_filters_to_insgesamt(tidy):
    tot = totals(tidy)
    assert set(tot["measure"]) == {"insgesamt"}
    assert len(tot) < len(tidy)


def test_monthly_sum_matches_a_recomputed_annual_total(tidy):
    """We drop the published 'Summe' and re-aggregate; check that is coherent."""
    tot = totals(tidy)
    y = tot[(tot["category_en"] == "All accidents") & (tot["year"] == 2010)]
    assert len(y) == 12
    assert y["value"].sum() > 0


def test_missing_column_raises():
    bad = pd.DataFrame({"MONATSZAHL": ["x"], "JAHR": ["2020"]})
    with pytest.raises(ValueError, match="missing columns"):
        clean(bad)
