"""Model explainability and transparent station indicator utilities for NDI-CRP."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.config import ML_ARTIFACTS_DIR, MODEL_VERSION
from ml.train import ACTIVITY_LABELS, ALL_FEATURES, NUMERIC_FEATURES


EDUCATIONAL_DISCLAIMER = (
    "EXPERIMENTAL EDUCATIONAL OUTPUT ONLY: This classification reflects historical BIPAD incident "
    "patterns for the selected district and month. It is NOT an official disaster forecast, "
    "probability of occurrence, or emergency alert. Consult NDRRMA (bipadportal.gov.np) and "
    "DHM (dhm.gov.np) for authoritative advisories."
)

FEATURE_LABELS: dict[str, str] = {
    "month": "Calendar Month",
    "is_monsoon": "Monsoon Season (Jun-Sep)",
    "month_sin": "Seasonal Cycle (Sine)",
    "month_cos": "Seasonal Cycle (Cosine)",
    "centroid_lat": "District Latitude",
    "centroid_lon": "District Longitude",
    "mean_elev": "Mean Station Elevation (m)",
    "rain_stations": "Rain Station Count",
    "river_stations": "River Station Count",
    "prev_1m": "Prior 1-Month Incidents",
    "prev_3m": "Prior 3-Month Incidents",
    "prev_12m": "Prior 12-Month Incidents",
    "prev_same_month_avg": "Historical Same-Month Average",
    "prev_same_month_last_yr": "Same Month Last Year Count",
    "province_name": "Province",
}


def load_model_bundle(
    artifacts_dir: Path = ML_ARTIFACTS_DIR,
    model_version: str = MODEL_VERSION,
) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """Load persisted Scikit-learn pipeline, metadata, and district baselines."""
    model_path = artifacts_dir / f"model_{model_version}.joblib"
    meta_path = artifacts_dir / f"model_metadata_{model_version}.json"
    baselines_path = artifacts_dir / f"district_feature_baselines_{model_version}.json"

    pipeline = joblib.load(model_path)
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    baselines = json.loads(baselines_path.read_text(encoding="utf-8"))
    return pipeline, metadata, baselines


def build_feature_row(
    district_id: int,
    month: int,
    baselines: dict[str, Any],
    overrides: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Assemble a single inference feature row for a district and target month."""
    dist_map = baselines["districts"]
    medians = baselines["feature_medians"]
    d = dist_map.get(str(district_id), {})

    m_key = str(int(month))
    row: dict[str, Any] = {
        "month": int(month),
        "is_monsoon": 1 if int(month) in (6, 7, 8, 9) else 0,
        "month_sin": float(np.sin(2.0 * np.pi * int(month) / 12.0)),
        "month_cos": float(np.cos(2.0 * np.pi * int(month) / 12.0)),
        "centroid_lat": d.get("centroid_lat", medians.get("centroid_lat")),
        "centroid_lon": d.get("centroid_lon", medians.get("centroid_lon")),
        "mean_elev": d.get("mean_elev", medians.get("mean_elev")),
        "rain_stations": d.get("rain_stations", 0.0),
        "river_stations": d.get("river_stations", 0.0),
        "prev_1m": d.get("recent_1m_incidents", medians.get("prev_1m", 0.0)),
        "prev_3m": d.get("recent_3m_incidents", medians.get("prev_3m", 0.0)),
        "prev_12m": d.get("recent_12m_incidents", medians.get("prev_12m", 0.0)),
        "prev_same_month_avg": d.get("month_historical_avgs", {}).get(m_key, medians.get("prev_same_month_avg", 0.0)),
        "prev_same_month_last_yr": d.get("month_last_year_counts", {}).get(m_key, medians.get("prev_same_month_last_yr", 0.0)),
        "province_name": d.get("province_name", medians.get("province_name", "Bagmati")),
    }
    if overrides:
        for k, v in overrides.items():
            if k in row and v is not None:
                row[k] = v

    return pd.DataFrame([row], columns=ALL_FEATURES)


def _format_feature_value(val: Any) -> str | float | None:
    """Safely serialize numeric, string, or missing values for JSON responses."""
    if val is None or pd.isna(val):
        return None
    if isinstance(val, str):
        return val
    return round(float(val), 4)


def explain_prediction(
    pipeline: Any,
    feature_row: pd.DataFrame,
    baselines: dict[str, Any],
    top_k: int = 5,
) -> dict[str, Any]:
    """Predict historical activity tier and compute local baseline-contrast contributions."""
    probs = pipeline.predict_proba(feature_row)[0]
    classes = [int(c) for c in pipeline.classes_]
    pred_idx = int(np.argmax(probs))
    pred_class_id = classes[pred_idx]
    pred_label = ACTIVITY_LABELS.get(pred_class_id, str(pred_class_id))
    base_prob = float(probs[pred_idx])

    medians = baselines["feature_medians"]
    base_row_dict = feature_row.iloc[0].to_dict()
    contributions: list[dict[str, Any]] = []
    for col in ALL_FEATURES:
        if col in ("month_sin", "month_cos"):
            continue
        actual_val = base_row_dict.get(col)
        median_val = medians.get(col)
        if median_val is None:
            continue
        perturbed_dict = dict(base_row_dict)
        perturbed_dict[col] = median_val
        perturbed = pd.DataFrame([perturbed_dict], columns=ALL_FEATURES)
        p_perturbed = float(pipeline.predict_proba(perturbed)[0][pred_idx])
        delta = base_prob - p_perturbed
        contributions.append(
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "value": _format_feature_value(actual_val),
                "baseline_median": _format_feature_value(median_val),
                "probability_impact": round(delta, 4),
                "direction": "increases_score" if delta > 0 else ("decreases_score" if delta < 0 else "neutral"),
            }
        )

    contributions.sort(key=lambda c: abs(c["probability_impact"]), reverse=True)
    return {
        "predicted_tier": pred_label,
        "predicted_class_id": pred_class_id,
        "class_probabilities": {
            ACTIVITY_LABELS.get(cls_id, str(cls_id)): round(float(p), 4)
            for cls_id, p in zip(classes, probs)
        },
        "top_contributing_factors": contributions[:top_k],
        "input_features": {
            k: _format_feature_value(v)
            for k, v in base_row_dict.items()
            if k not in ("month_sin", "month_cos")
        },
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }


def evaluate_station_indicators(
    rainfall_24h_mm: float | None = None,
    river_water_level_m: float | None = None,
    river_warning_level_m: float | None = None,
    river_danger_level_m: float | None = None,
) -> dict[str, Any]:
    """Transparent rule-based check for optional environmental station indicators."""
    notes: list[str] = []
    level = "Not Provided"

    if rainfall_24h_mm is not None:
        if rainfall_24h_mm >= 140.0:
            level = "High Threshold (>=140mm/24h)"
            notes.append(f"24h rainfall input ({rainfall_24h_mm:.1f} mm) meets heavy-rain alert reference (>=140 mm).")
        elif rainfall_24h_mm >= 60.0:
            level = "Moderate Watch (>=60mm/24h)"
            notes.append(f"24h rainfall input ({rainfall_24h_mm:.1f} mm) exceeds 60 mm/24h watch reference.")
        else:
            level = "Normal"
            notes.append(f"24h rainfall input ({rainfall_24h_mm:.1f} mm) is below 60 mm/24h watch threshold.")

    if river_water_level_m is not None:
        if river_danger_level_m is not None and river_water_level_m >= river_danger_level_m:
            level = "High Threshold (>=Danger Level)"
            notes.append(f"River level ({river_water_level_m:.2f} m) >= danger threshold ({river_danger_level_m:.2f} m).")
        elif river_warning_level_m is not None and river_water_level_m >= river_warning_level_m:
            if "High" not in level:
                level = "Moderate Watch (>=Warning Level)"
            notes.append(f"River level ({river_water_level_m:.2f} m) >= warning threshold ({river_warning_level_m:.2f} m).")
        else:
            if level == "Not Provided":
                level = "Normal"
            notes.append(f"River level ({river_water_level_m:.2f} m) is below warning threshold.")

    return {
        "rule_based_status": level,
        "notes": notes,
        "methodology": "Deterministic threshold check separate from ML historical activity classifier.",
    }
