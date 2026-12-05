"""ML model loading, experimental inference, and prediction logging service."""

from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, get_settings
from app.db.models import District, EnvironmentalMeasurement, ModelPrediction
from app.schemas.api_schemas import (
    ContributingFactor,
    PredictionRequest,
    PredictionResponse,
    StationIndicatorOutput,
)

# Ensure ml/ package is importable even when uvicorn runs from inside backend/
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.explain import (
    build_feature_row,
    evaluate_station_indicators,
    explain_prediction,
    load_model_bundle,
)


@lru_cache(maxsize=1)
def get_cached_model_bundle() -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """Load and cache the trained ML pipeline, metadata, and district baselines."""
    settings = get_settings()
    artifacts_dir = Path(settings.model_artifacts_dir)
    if not artifacts_dir.is_absolute():
        artifacts_dir = PROJECT_ROOT / artifacts_dir
    return load_model_bundle(
        artifacts_dir=artifacts_dir,
        model_version=settings.active_model_version,
    )


def is_model_ready() -> bool:
    """Check whether trained model artifacts load cleanly."""
    try:
        get_cached_model_bundle()
        return True
    except Exception:
        return False


def get_model_metadata() -> dict[str, Any]:
    """Return full model card metadata and validation metrics."""
    _, metadata, _ = get_cached_model_bundle()
    return metadata


def run_experimental_prediction(db: Session, req: PredictionRequest) -> PredictionResponse | None:
    """Execute experimental historical activity classification, station check, and audit log."""
    district = db.scalar(select(District).where(District.id == req.district_id))
    if district is None:
        return None

    pipeline, metadata, baselines = get_cached_model_bundle()
    feature_row = build_feature_row(
        district_id=req.district_id,
        month=req.month,
        baselines=baselines,
    )
    explanation = explain_prediction(pipeline, feature_row, baselines, top_k=5)

    # Optionally fall back to latest district station reading if user omitted rainfall/river inputs
    rain_val = req.rainfall_24h_mm
    river_val = req.river_water_level_m
    river_warn = req.river_warning_level_m
    river_danger = req.river_danger_level_m
    station_context: dict[str, Any] = {}

    if req.use_latest_station_if_omitted:
        if rain_val is None:
            latest_rain = db.scalar(
                select(EnvironmentalMeasurement)
                .where(
                    EnvironmentalMeasurement.district_id == req.district_id,
                    EnvironmentalMeasurement.measurement_type == "rain_station",
                    EnvironmentalMeasurement.rainfall_24h_mm.is_not(None),
                )
                .order_by(EnvironmentalMeasurement.measured_at.desc())
                .limit(1)
            )
            if latest_rain is not None:
                rain_val = latest_rain.rainfall_24h_mm
                station_context["rain_station"] = latest_rain.station_name
                station_context["rainfall_24h_mm"] = rain_val

        if river_val is None:
            latest_river = db.scalar(
                select(EnvironmentalMeasurement)
                .where(
                    EnvironmentalMeasurement.district_id == req.district_id,
                    EnvironmentalMeasurement.measurement_type == "river_station",
                    EnvironmentalMeasurement.river_water_level_m.is_not(None),
                )
                .order_by(EnvironmentalMeasurement.measured_at.desc())
                .limit(1)
            )
            if latest_river is not None:
                river_val = latest_river.river_water_level_m
                if river_warn is None:
                    river_warn = latest_river.river_warning_level_m
                if river_danger is None:
                    river_danger = latest_river.river_danger_level_m
                station_context["river_station"] = latest_river.station_name
                station_context["river_water_level_m"] = river_val

    station_eval = evaluate_station_indicators(
        rainfall_24h_mm=rain_val,
        river_water_level_m=river_val,
        river_warning_level_m=river_warn,
        river_danger_level_m=river_danger,
    )

    log_entry = ModelPrediction(
        district_id=req.district_id,
        municipality_id=req.municipality_id,
        model_name=str(metadata["selected_model"]),
        model_version=str(metadata["model_version"]),
        input_payload_json=json.dumps(req.model_dump()),
        predicted_class=explanation["predicted_tier"],
        class_probabilities_json=json.dumps(explanation["class_probabilities"]),
        top_factors_json=json.dumps(explanation["top_contributing_factors"]),
        disclaimer=explanation["disclaimer"],
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)

    return PredictionResponse(
        prediction_id=log_entry.id,
        district_id=district.id,
        district_name=district.name_en,
        province_name=district.province_name,
        month=req.month,
        model_name=str(metadata["selected_model"]),
        model_version=str(metadata["model_version"]),
        predicted_tier=explanation["predicted_tier"],
        class_probabilities=explanation["class_probabilities"],
        top_contributing_factors=[ContributingFactor(**f) for f in explanation["top_contributing_factors"]],
        input_features=explanation["input_features"],
        station_indicator=StationIndicatorOutput(
            **station_eval,
            station_context_used=station_context,
        ),
        limitations=list(metadata.get("limitations", [])),
        disclaimer=explanation["disclaimer"],
        created_at=log_entry.created_at,
    )
