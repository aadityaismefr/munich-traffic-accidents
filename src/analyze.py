"""Turn the tidy accident table into the four charts and the findings file."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "output"

PALETTE = {"All accidents": "#1f4e79", "Alcohol-related": "#c1121f", "Hit-and-run": "#e08a00"}
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _style(ax, title: str, subtitle: str = "") -> None:
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left",
                 pad=20 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.04, subtitle, transform=ax.transAxes, fontsize=9.5, color="#555")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25, linewidth=0.7)
    ax.set_axisbelow(True)


def chart_trend(tot: pd.DataFrame) -> None:
    """Small multiples: one panel per category, each on its own scale.

    A single shared axis would flatten alcohol-related accidents (tens per
    month) against the overall count (thousands) into a straight line, which
    hides the thing the chart exists to show.
    """
    cats = ["All accidents", "Hit-and-run", "Alcohol-related"]
    cats = [c for c in cats if c in set(tot["category_en"])]
    fig, axes = plt.subplots(len(cats), 1, figsize=(11, 2.5 * len(cats)),
                             sharex=True)
    axes = [axes] if len(cats) == 1 else list(axes)

    for ax, cat in zip(axes, cats):
        g = tot[tot["category_en"] == cat].sort_values("date")
        colour = PALETTE.get(cat, "#666")
        ax.plot(g["date"], g["value"], color=colour, alpha=0.25, linewidth=0.9)
        ax.plot(g["date"], g["value"].rolling(12, min_periods=6).mean(),
                color=colour, linewidth=2.2)
        ax.set_ylabel(cat, fontsize=9.5)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25, linewidth=0.7)
        ax.set_axisbelow(True)
        ax.set_ylim(bottom=0)

    axes[0].set_title("Munich road accidents per month", fontsize=13,
                      fontweight="bold", loc="left", pad=20)
    axes[0].text(0, 1.04, "Faint = raw monthly count · bold = 12-month rolling average",
                 transform=axes[0].transAxes, fontsize=9.5, color="#555")
    fig.tight_layout()
    fig.savefig(OUT / "01_trend.png", dpi=150)
    plt.close(fig)


def chart_seasonality(tot: pd.DataFrame) -> pd.DataFrame:
    """Average count by calendar month, indexed against each category's own mean."""
    seas = (tot.groupby(["category_en", "month"])["value"].mean().reset_index())
    seas["index"] = seas.groupby("category_en")["value"].transform(lambda s: 100 * s / s.mean())

    fig, ax = plt.subplots(figsize=(10, 5))
    width = 0.27
    cats = sorted(seas["category_en"].unique())
    for i, cat in enumerate(cats):
        g = seas[seas["category_en"] == cat].sort_values("month")
        ax.bar(g["month"] + (i - (len(cats) - 1) / 2) * width, g["index"],
               width=width, label=cat, color=PALETTE.get(cat, "#666"))
    ax.axhline(100, color="#333", linewidth=1, linestyle="--")
    ax.set_xticks(range(1, 13), MONTH_LABELS)
    ax.set_ylabel("index (100 = category average month)")
    _style(ax, "Seasonality by accident type",
           "Above 100 = that month is worse than the category's own average")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "02_seasonality.png", dpi=150)
    plt.close(fig)
    return seas


def chart_annual(tot: pd.DataFrame) -> pd.DataFrame:
    """Yearly totals - complete years only, so a partial current year can't mislead."""
    counts = tot.groupby(["category_en", "year"])["month"].nunique().rename("months")
    annual = (tot.groupby(["category_en", "year"])["value"].sum().rename("value")
              .to_frame().join(counts).reset_index())
    full = annual[annual["months"] == 12]

    fig, ax = plt.subplots(figsize=(11, 5))
    for cat, g in full.groupby("category_en"):
        ax.plot(g["year"], g["value"], marker="o", markersize=3.5,
                color=PALETTE.get(cat, "#666"), label=cat, linewidth=2)
    ax.set_ylabel("accidents per year")
    _style(ax, "Annual totals", "Complete calendar years only")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "03_annual.png", dpi=150)
    plt.close(fig)
    return full


def chart_indexed(full: pd.DataFrame) -> pd.DataFrame:
    """Rebase every category to 100 in the first complete year, to compare shapes."""
    base_year = int(full["year"].min())
    idx = full.copy()
    base = idx[idx["year"] == base_year].set_index("category_en")["value"]
    idx["indexed"] = idx.apply(lambda r: 100 * r["value"] / base[r["category_en"]], axis=1)

    fig, ax = plt.subplots(figsize=(11, 5))
    for cat, g in idx.groupby("category_en"):
        ax.plot(g["year"], g["indexed"], marker="o", markersize=3.5,
                color=PALETTE.get(cat, "#666"), label=cat, linewidth=2)
    ax.axhline(100, color="#333", linewidth=1, linestyle="--")
    ax.set_ylabel(f"index ({base_year} = 100)")
    _style(ax, "Which accident type improved fastest?",
           f"Each category rebased to 100 in {base_year}")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "04_indexed.png", dpi=150)
    plt.close(fig)
    return idx


def findings(tot: pd.DataFrame, seas: pd.DataFrame, full: pd.DataFrame,
             idx: pd.DataFrame) -> dict:
    out: dict = {
        "coverage": {
            "from": f"{tot['date'].min():%Y-%m}",
            "to": f"{tot['date'].max():%Y-%m}",
            "monthly_observations": int(len(tot)),
            "categories": sorted(tot["category_en"].unique()),
        },
        "seasonality": {},
        "trend": {},
    }
    for cat, g in seas.groupby("category_en"):
        hi = g.loc[g["index"].idxmax()]
        lo = g.loc[g["index"].idxmin()]
        out["seasonality"][cat] = {
            "worst_month": MONTH_LABELS[int(hi["month"]) - 1],
            "worst_index": round(float(hi["index"]), 1),
            "best_month": MONTH_LABELS[int(lo["month"]) - 1],
            "best_index": round(float(lo["index"]), 1),
            "peak_to_trough_pct": round(float(hi["index"] - lo["index"]), 1),
        }
    for cat, g in idx.groupby("category_en"):
        g = g.sort_values("year")
        first, last = g.iloc[0], g.iloc[-1]
        out["trend"][cat] = {
            "first_year": int(first["year"]), "first_value": int(first["value"]),
            "last_year": int(last["year"]), "last_value": int(last["value"]),
            "change_pct": round(100 * (last["value"] / first["value"] - 1), 1),
        }
    return out


def run(tidy: pd.DataFrame) -> dict:
    OUT.mkdir(exist_ok=True)
    from .clean import totals
    tot = totals(tidy)
    if tot.empty:
        raise ValueError("no rows with measure 'insgesamt' - check AUSPRAEGUNG values")

    chart_trend(tot)
    seas = chart_seasonality(tot)
    full = chart_annual(tot)
    idx = chart_indexed(full)

    result = findings(tot, seas, full, idx)
    (OUT / "findings.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
    tot.to_csv(OUT / "monthly_totals.csv", index=False)
    return result
