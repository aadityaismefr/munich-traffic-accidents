"""Build a fixture CSV that mirrors the published file's exact quirks.

Used by the tests so the cleaning logic is verified without hitting the network:
quoted fields, 'Summe' rows, NA values for future months, German category
names, and the YYYYMM month key.
"""
from __future__ import annotations

import csv
import math
import random
from pathlib import Path

HEADER = ["MONATSZAHL", "AUSPRAEGUNG", "JAHR", "MONAT", "WERT", "VORJAHRESWERT",
          "VERAEND_VORMONAT_PROZENT", "VERAEND_VORJAHRESMONAT_PROZENT",
          "ZWOELF_MONATE_MITTELWERT"]

CATEGORIES = {"Verkehrsunfälle": 3800, "Alkoholunfälle": 42, "Fluchtunfälle": 1100}
MEASURES = ["insgesamt", "Verletzte und Getötete", "mit Personenschäden"]
SEASON = [0.86, 0.84, 0.96, 1.02, 1.09, 1.10, 1.08, 1.00, 1.06, 1.05, 0.98, 0.96]

OUT = Path(__file__).resolve().parent / "verkehrsunfaelle_sample.csv"


def main(seed: int = 7) -> Path:
    random.seed(seed)
    rows = []
    for cat, base in CATEGORIES.items():
        for measure in MEASURES:
            scale = {"insgesamt": 1.0, "Verletzte und Getötete": 0.22,
                     "mit Personenschäden": 0.31}[measure]
            for year in range(2000, 2027):
                trend = 0.985 ** (year - 2000)          # slow long-run decline
                if cat == "Alkoholunfälle":
                    trend = 0.955 ** (year - 2000)      # declines faster
                total = 0
                for month in range(1, 13):
                    future = year >= 2026 and month > 6
                    if future:
                        rows.append([cat, measure, year, f"{year}{month:02d}", "NA",
                                     "", "", "", ""])
                        continue
                    v = base * scale * trend * SEASON[month - 1] * random.uniform(0.9, 1.1)
                    v = max(1, int(round(v)))
                    total += v
                    rows.append([cat, measure, year, f"{year}{month:02d}", v,
                                 "", "", "", ""])
                rows.append([cat, measure, year, "Summe", total, "", "", "", ""])

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, quoting=csv.QUOTE_NONNUMERIC)
        w.writerow(HEADER)
        w.writerows(rows)
    return OUT


if __name__ == "__main__":
    p = main()
    print(f"wrote {p} ({p.stat().st_size:,} bytes)")
