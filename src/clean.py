"""Load and tidy the raw accident CSV.

The published file has a few sharp edges that have to be handled explicitly:

  * MONAT holds either 'YYYYMM' or the literal 'Summe' (an annual total row).
    Keeping those mixed in would double-count every year.
  * WERT is 'NA' for months that have not happened yet - the file is published
    ahead of time with next year's rows already present.
  * Encoding is not UTF-8 in every published revision; umlauts in
    'Alkoholunfälle' break a naive read. We try UTF-8 then fall back.
  * Numbers are quoted strings, so pandas types the column as object.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CATEGORY_LABELS = {
    "Verkehrsunfälle": "All accidents",
    "Alkoholunfälle": "Alcohol-related",
    "Fluchtunfälle": "Hit-and-run",
}


def load_raw(path: str | Path) -> pd.DataFrame:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, dtype=str)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError("utf-8", b"", 0, 1, f"could not decode {path}")


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Return one tidy row per (category, measure, year, month) with a real date."""
    df = df.rename(columns=str.upper).copy()

    required = {"MONATSZAHL", "AUSPRAEGUNG", "JAHR", "MONAT", "WERT"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"unexpected schema, missing columns: {sorted(missing)}")

    # Drop the annual 'Summe' rows - we re-aggregate ourselves so the totals
    # always match the monthly detail.
    df = df[df["MONAT"].str.strip().str.lower() != "summe"]

    df["year"] = pd.to_numeric(df["JAHR"], errors="coerce").astype("Int64")
    # MONAT is 'YYYYMM'; take the trailing two digits rather than trusting length
    df["month"] = pd.to_numeric(df["MONAT"].str.strip().str[-2:], errors="coerce").astype("Int64")
    df["value"] = pd.to_numeric(df["WERT"], errors="coerce")

    df = df.dropna(subset=["year", "month", "value"])
    df = df[df["month"].between(1, 12)]

    df["date"] = pd.to_datetime(
        dict(year=df["year"].astype(int), month=df["month"].astype(int), day=1)
    )
    df["category"] = df["MONATSZAHL"].str.strip()
    df["category_en"] = df["category"].map(CATEGORY_LABELS).fillna(df["category"])
    df["measure"] = df["AUSPRAEGUNG"].str.strip()

    out = (df[["date", "year", "month", "category", "category_en", "measure", "value"]]
           .sort_values(["category", "measure", "date"])
           .reset_index(drop=True))
    out["value"] = out["value"].astype(int)
    return out


def totals(df: pd.DataFrame) -> pd.DataFrame:
    """Just the headline 'insgesamt' series, one row per category-month."""
    return df[df["measure"].str.lower() == "insgesamt"].copy()


if __name__ == "__main__":
    from .fetch import RAW_PATH

    tidy = clean(load_raw(RAW_PATH))
    print(tidy.head(10).to_string(index=False))
    print(f"\n{len(tidy):,} tidy rows, "
          f"{tidy['date'].min():%Y-%m} to {tidy['date'].max():%Y-%m}")
