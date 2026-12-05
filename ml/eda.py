"""Exploratory Data Analysis (EDA) script generating statistics and charts for NDI-CRP."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from ml.config import DATA_REPORTS_DIR, FIGURES_DIR, PROCESSED_DATA_DIR, ensure_directories


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ndi_crp.eda")

PALETTE = {
    "Landslide": "#d97706",
    "Flood": "#0284c7",
    "Heavy Rainfall": "#4f46e5",
}


def run_eda(
    processed_dir: Path = PROCESSED_DATA_DIR,
    reports_dir: Path = DATA_REPORTS_DIR,
    figures_dir: Path = FIGURES_DIR,
) -> dict[str, Any]:
    """Generate EDA summary metrics and save 5 visual figures."""
    ensure_directories()
    figures_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid", context="notebook")

    inc = pd.read_csv(processed_dir / "incidents_cleaned.csv")
    stations = pd.read_csv(processed_dir / "environmental_stations.csv")
    districts = pd.read_csv(processed_dir / "districts.csv")

    inc["event_date"] = pd.to_datetime(inc["event_date"])
    inc["year"] = inc["event_date"].dt.year
    inc["month"] = inc["event_date"].dt.month

    # 1. Disaster type frequency chart
    fig, ax = plt.subplots(figsize=(8, 4.8))
    type_counts = inc["disaster_type"].value_counts()
    colors = [PALETTE.get(k, "#64748b") for k in type_counts.index]
    bars = ax.bar(type_counts.index, type_counts.values, color=colors, width=0.55)
    ax.set_title("Historical Disaster Incident Counts by Type (Nepal, BIPAD 2011-2026)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Number of Reported Incidents")
    ax.set_xlabel("Disaster Type")
    for bar in bars:
        height = int(bar.get_height())
        ax.text(bar.get_x() + bar.get_width() / 2.0, height + 90, f"{height:,}", ha="center", va="bottom", fontweight="bold")
    ax.set_ylim(0, type_counts.max() * 1.15)
    fig.tight_layout()
    fig.savefig(figures_dir / "01_disaster_type_distribution.png", dpi=150)
    plt.close(fig)

    # 2. Yearly and Monthly trends
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    yearly = inc.groupby(["year", "disaster_type"]).size().unstack(fill_value=0)
    for col in yearly.columns:
        ax1.plot(yearly.index, yearly[col], marker="o", linewidth=2, label=col, color=PALETTE.get(col))
    ax1.set_title("Yearly Reported Incidents by Hazard (2011-2026)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Incidents")
    ax1.legend()

    monthly = inc.groupby(["month", "disaster_type"]).size().unstack(fill_value=0).reindex(range(1, 13), fill_value=0)
    monthly.plot(kind="bar", stacked=True, ax=ax2, color=[PALETTE.get(c, "#64748b") for c in monthly.columns])
    ax2.set_title("Monthly Seasonality (Monsoon Peak: Jun-Sep)", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Month (1=Jan ... 12=Dec)")
    ax2.set_ylabel("Incidents")
    ax2.tick_params(axis="x", rotation=0)
    fig.tight_layout()
    fig.savefig(figures_dir / "02_yearly_and_monthly_trends.png", dpi=150)
    plt.close(fig)

    # 3. Top 15 districts & Province totals
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    top15_names = inc["district"].value_counts().head(15).index
    top15 = inc[inc["district"].isin(top15_names)].groupby(["district", "disaster_type"]).size().unstack(fill_value=0)
    top15 = top15.loc[top15.sum(axis=1).sort_values(ascending=True).index]
    top15.plot(kind="barh", stacked=True, ax=ax1, color=[PALETTE.get(c, "#64748b") for c in top15.columns])
    ax1.set_title("Top 15 Districts by Reported Incidents", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Reported Incidents")
    ax1.set_ylabel("District")

    prov = inc.groupby(["province", "disaster_type"]).size().unstack(fill_value=0)
    prov = prov.loc[prov.sum(axis=1).sort_values(ascending=True).index]
    prov.plot(kind="barh", stacked=True, ax=ax2, color=[PALETTE.get(c, "#64748b") for c in prov.columns])
    ax2.set_title("Province-Wise Incident Breakdown", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Reported Incidents")
    ax2.set_ylabel("Province")
    fig.tight_layout()
    fig.savefig(figures_dir / "03_top_districts_and_provinces.png", dpi=150)
    plt.close(fig)

    # 4. Geographic scatter plot across Nepal
    fig, ax = plt.subplots(figsize=(11, 6))
    for dtype in ["Heavy Rainfall", "Landslide", "Flood"]:
        sub = inc[inc["disaster_type"] == dtype].dropna(subset=["latitude", "longitude"])
        ax.scatter(
            sub["longitude"],
            sub["latitude"],
            s=10,
            alpha=0.45,
            label=f"{dtype} (n={len(sub):,})",
            color=PALETTE.get(dtype),
        )
    ax.set_title("Spatial Distribution of Historical Incidents Across Nepal", fontsize=12, fontweight="bold")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_xlim(79.9, 88.35)
    ax.set_ylim(26.25, 30.55)
    ax.legend(markerscale=2)
    fig.tight_layout()
    fig.savefig(figures_dir / "04_nepal_incident_spatial_map.png", dpi=150)
    plt.close(fig)

    # 5. Numeric correlation heatmap
    corr_cols = [
        "month",
        "latitude",
        "longitude",
        "deaths",
        "missing",
        "injured",
        "affected_families",
        "houses_destroyed",
        "historical_event_count",
        "nearest_rain_station_km",
    ]
    corr_matrix = inc[corr_cols].corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(9.5, 7.5))
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="RdBu_r", center=0, square=True, ax=ax)
    ax.set_title("Correlation Matrix of Incident Numerical Indicators", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(figures_dir / "05_feature_correlation_heatmap.png", dpi=150)
    plt.close(fig)

    monsoon_count = int(inc["month"].isin([6, 7, 8, 9]).sum())
    summary: dict[str, Any] = {
        "total_incidents": int(len(inc)),
        "total_districts": int(districts["district_id"].nunique()),
        "districts_with_incidents": int(inc["district_id"].nunique()),
        "total_stations": int(len(stations)),
        "date_min": str(inc["event_date"].min().date()),
        "date_max": str(inc["event_date"].max().date()),
        "monsoon_incidents_jun_sep": monsoon_count,
        "monsoon_share_pct": round(monsoon_count / len(inc) * 100.0, 2),
        "disaster_type_counts": {str(k): int(v) for k, v in type_counts.items()},
        "loss_totals": {
            "deaths": int(inc["deaths"].sum()),
            "missing": int(inc["missing"].sum()),
            "injured": int(inc["injured"].sum()),
            "affected_families": int(inc["affected_families"].sum()),
            "houses_destroyed": int(inc["houses_destroyed"].sum()),
        },
        "top_10_districts": {str(k): int(v) for k, v in inc["district"].value_counts().head(10).items()},
        "figures_generated": [
            "01_disaster_type_distribution.png",
            "02_yearly_and_monthly_trends.png",
            "03_top_districts_and_provinces.png",
            "04_nepal_incident_spatial_map.png",
            "05_feature_correlation_heatmap.png",
        ],
    }

    (reports_dir / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info("EDA complete. Saved %d figures to %s", len(summary["figures_generated"]), figures_dir)
    return summary


if __name__ == "__main__":
    out = run_eda()
    print(json.dumps(out, indent=2))
