"""Automated tests for ML pipeline: anti-leakage, missing features, reproducibility, and explanations."""

import numpy as np
import pandas as pd

from ml.explain import (
    build_feature_row,
    evaluate_station_indicators,
    explain_prediction,
    load_model_bundle,
)
from ml.train import ALL_FEATURES, build_district_month_panel


def test_panel_prevents_temporal_leakage() -> None:
    """Verify future spikes never leak into target or prior-month lagged features."""
    districts_df = pd.DataFrame(
        [
            {
                "district_id": 27,
                "name_en": "Kathmandu",
                "province_name": "Bagmati",
                "centroid_lat": 27.71,
                "centroid_lon": 85.32,
            }
        ]
    )
    stations_df = pd.DataFrame(columns=["district_id", "elevation_m", "measurement_type"])
    incidents_df = pd.DataFrame(
        [
            {"district_id": 27, "event_date": "2024-07-15"}
            for _ in range(10)
        ]
    )

    panel = build_district_month_panel(
        incidents_df, districts_df, stations_df, start_ym="2024-01", end_ym="2024-09", min_year=2024
    )
    jul_row = panel[panel["month"] == 7].iloc[0]
    aug_row = panel[panel["month"] == 8].iloc[0]

    assert jul_row["incident_count"] == 10
    assert jul_row["prev_1m"] == 0.0
    assert jul_row["prev_3m"] == 0.0
    assert aug_row["prev_1m"] == 10.0
    assert aug_row["prev_3m"] == 10.0


def test_model_bundle_prediction_missing_features_and_reproducibility() -> None:
    """Verify model loads, handles missing features gracefully, and gives reproducible outputs."""
    pipeline, metadata, baselines = load_model_bundle()
    assert metadata["selected_model"] in ("RandomForestClassifier", "DecisionTreeClassifier")

    row = build_feature_row(district_id=40, month=7, baselines=baselines)
    exp1 = explain_prediction(pipeline, row, baselines)
    exp2 = explain_prediction(pipeline, row, baselines)

    assert exp1["predicted_tier"] in ("Low", "Moderate", "Elevated")
    assert abs(sum(exp1["class_probabilities"].values()) - 1.0) < 1e-3
    assert exp1["class_probabilities"] == exp2["class_probabilities"]
    assert len(exp1["top_contributing_factors"]) == 5
    assert "EXPERIMENTAL EDUCATIONAL OUTPUT" in exp1["disclaimer"]

    # Missing values in numeric & categorical fields should be imputed cleanly
    missing_row = row.copy()
    missing_row["mean_elev"] = np.nan
    missing_row["prev_1m"] = np.nan
    missing_row["province_name"] = None
    assert list(missing_row.columns) == ALL_FEATURES

    exp_missing = explain_prediction(pipeline, missing_row, baselines)
    assert exp_missing["predicted_tier"] in ("Low", "Moderate", "Elevated")


def test_station_rule_based_indicators() -> None:
    """Verify deterministic hydro-met threshold evaluation."""
    res_high = evaluate_station_indicators(
        rainfall_24h_mm=155.0,
        river_water_level_m=8.5,
        river_warning_level_m=7.0,
        river_danger_level_m=8.0,
    )
    assert "High Threshold" in res_high["rule_based_status"]
    assert len(res_high["notes"]) == 2

    res_none = evaluate_station_indicators()
    assert res_none["rule_based_status"] == "Not Provided"
