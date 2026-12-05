"""Idempotent database seeding utility loading processed NDI-CRP datasets."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.db.models import (
    DataSource,
    DisasterIncident,
    District,
    EnvironmentalMeasurement,
    Municipality,
)
from app.db.session import SessionLocal


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ndi_crp.seed")


def _clean_val(val: Any) -> Any:
    """Convert Pandas NaN/NaT to Python None."""
    if val is None or pd.isna(val):
        return None
    return val


def _to_int(val: Any, default: int | None = None) -> int | None:
    v = _clean_val(val)
    if v is None:
        return default
    return int(float(v))


def _to_float(val: Any) -> float | None:
    v = _clean_val(val)
    return float(v) if v is not None else None


def _to_datetime(val: Any) -> datetime | None:
    v = _clean_val(val)
    if v is None:
        return None
    parsed = pd.to_datetime(v, errors="coerce", utc=True)
    return parsed.to_pydatetime() if pd.notna(parsed) else None


def _compute_severity_tier(deaths: int, missing: int, injured: int, affected_families: int, houses_destroyed: int) -> str:
    """Compute transparent descriptive historical impact tier from observed loss counts."""
    if deaths > 0 or missing > 0 or houses_destroyed > 0 or affected_families >= 5:
        return "High"
    if injured > 0 or affected_families >= 1:
        return "Moderate"
    return "Low"


def _upsert_data_sources(
    session: Session,
    raw_dir: Path,
    inc_count: int,
    rain_count: int,
    river_count: int,
    weather_count: int,
) -> dict[str, int]:
    """Ensure core provenance records exist and return source_code -> id map."""
    manifest_path = raw_dir / "bipad_retrieval_manifest.json"
    retrieved_at = datetime.now(timezone.utc)
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        ts = _to_datetime(manifest.get("retrieved_at_utc"))
        if ts is not None:
            retrieved_at = ts

    sources_spec = [
        {
            "source_code": "bipad_incident_api",
            "name": "BIPAD Portal Disaster Incidents API v1",
            "organization": "NDRRMA, Government of Nepal",
            "base_url": "https://bipadportal.gov.np/api/v1/incident/",
            "license_info": "Publicly accessible government disaster portal data (attribution required; non-official educational use).",
            "coverage_notes": "Nepal nationwide flood, landslide, and heavy rainfall records (2011-05-10 to 2026-12-03).",
            "record_count": inc_count,
        },
        {
            "source_code": "bipad_rain_stations",
            "name": "BIPAD / DHM Rainfall Monitoring Stations",
            "organization": "DHM & NDRRMA, Government of Nepal",
            "base_url": "https://bipadportal.gov.np/api/v1/rain-stations/",
            "license_info": "Public telemetry syndicated via BIPAD Portal from DHM hydrological stations.",
            "coverage_notes": "Rain gauge stations across Nepal river basins.",
            "record_count": rain_count,
        },
        {
            "source_code": "bipad_river_stations",
            "name": "BIPAD / DHM River Water-Level Stations",
            "organization": "DHM & NDRRMA, Government of Nepal",
            "base_url": "https://bipadportal.gov.np/api/v1/river-stations/",
            "license_info": "Public hydrological telemetry syndicated via BIPAD Portal from DHM.",
            "coverage_notes": "River water-level stations with warning/danger thresholds where available.",
            "record_count": river_count,
        },
        {
            "source_code": "bipad_weather_api",
            "name": "BIPAD Weather Summaries API",
            "organization": "NDRRMA / DHM, Government of Nepal",
            "base_url": "https://bipadportal.gov.np/api/v1/weather/",
            "license_info": "Public portal weather feed.",
            "coverage_notes": "Latest summary weather observations for monitored stations.",
            "record_count": weather_count,
        },
    ]

    existing = {
        row.source_code: row
        for row in session.scalars(select(DataSource)).all()
    }
    for spec in sources_spec:
        obj = existing.get(spec["source_code"])
        if obj is None:
            obj = DataSource(
                source_code=spec["source_code"],
                name=spec["name"],
                organization=spec["organization"],
                base_url=spec["base_url"],
                license_info=spec["license_info"],
                coverage_notes=spec["coverage_notes"],
                last_retrieved_at=retrieved_at,
                record_count=spec["record_count"],
            )
            session.add(obj)
            session.flush()
            existing[spec["source_code"]] = obj
        else:
            obj.last_retrieved_at = retrieved_at
            obj.record_count = spec["record_count"]

    session.commit()
    return {code: obj.id for code, obj in existing.items()}


def seed_database(
    session: Session,
    processed_dir: Path = PROJECT_ROOT / "data" / "processed",
    raw_dir: Path = PROJECT_ROOT / "data" / "raw",
    batch_size: int = 1000,
) -> dict[str, int]:
    """Idempotently seed districts, municipalities, incidents, and environmental stations."""
    dist_df = pd.read_csv(processed_dir / "districts.csv")
    muni_df = pd.read_csv(processed_dir / "municipalities.csv")
    inc_df = pd.read_csv(processed_dir / "incidents_cleaned.csv")
    st_df = pd.read_csv(processed_dir / "environmental_stations.csv")

    rain_cnt = int((st_df["measurement_type"] == "rain_station").sum()) if not st_df.empty else 0
    river_cnt = int((st_df["measurement_type"] == "river_station").sum()) if not st_df.empty else 0
    weather_cnt = int((st_df["measurement_type"] == "weather").sum()) if not st_df.empty else 0
    source_ids = _upsert_data_sources(session, raw_dir, len(inc_df), rain_cnt, river_cnt, weather_cnt)

    # 1. Seed Districts
    existing_dist_ids = set(session.scalars(select(District.id)).all())
    districts_to_add: list[District] = []
    for row in dist_df.to_dict(orient="records"):
        did = int(row["district_id"])
        if did in existing_dist_ids:
            continue
        districts_to_add.append(
            District(
                id=did,
                bipad_id=_to_int(row.get("bipad_id")),
                code=str(row["code"]),
                name_en=str(row["name_en"]),
                name_ne=_clean_val(row.get("name_ne")),
                province_id=_to_int(row.get("province_id")),
                province_name=_clean_val(row.get("province_name")),
                centroid_lat=_to_float(row.get("centroid_lat")),
                centroid_lon=_to_float(row.get("centroid_lon")),
                bbox_json=_clean_val(row.get("bbox_json")),
            )
        )
        existing_dist_ids.add(did)
    if districts_to_add:
        session.add_all(districts_to_add)
        session.commit()

    # 2. Seed Municipalities
    existing_muni_ids = set(session.scalars(select(Municipality.id)).all())
    munis_to_add: list[Municipality] = []
    for row in muni_df.to_dict(orient="records"):
        mid = int(row["municipality_id"])
        did = _to_int(row.get("district_id"))
        if mid in existing_muni_ids or did not in existing_dist_ids:
            continue
        munis_to_add.append(
            Municipality(
                id=mid,
                bipad_id=_to_int(row.get("bipad_id")),
                district_id=did,
                code=str(row["code"]),
                name_en=str(row["name_en"]),
                name_ne=_clean_val(row.get("name_ne")),
                municipality_type=_clean_val(row.get("municipality_type")),
                centroid_lat=_to_float(row.get("centroid_lat")),
                centroid_lon=_to_float(row.get("centroid_lon")),
            )
        )
        existing_muni_ids.add(mid)
    if munis_to_add:
        session.add_all(munis_to_add)
        session.commit()

    # 3. Seed Disaster Incidents in batches
    existing_inc_ids = set(session.scalars(select(DisasterIncident.external_disaster_id)).all())
    inc_source_id = source_ids["bipad_incident_api"]
    inc_batch: list[DisasterIncident] = []
    incidents_inserted = 0

    for row in inc_df.to_dict(orient="records"):
        ext_id = str(row["disaster_id"])
        if ext_id in existing_inc_ids:
            continue
        did = _to_int(row.get("district_id"))
        if did not in existing_dist_ids:
            continue
        mid = _to_int(row.get("municipality_id"))
        if mid not in existing_muni_ids:
            mid = None

        deaths = _to_int(row.get("deaths"), 0) or 0
        missing = _to_int(row.get("missing"), 0) or 0
        injured = _to_int(row.get("injured"), 0) or 0
        affected_families = _to_int(row.get("affected_families"), 0) or 0
        houses_destroyed = _to_int(row.get("houses_destroyed"), 0) or 0

        inc_batch.append(
            DisasterIncident(
                external_disaster_id=ext_id,
                bipad_incident_id=_to_int(row.get("bipad_incident_id")),
                source_id=inc_source_id,
                district_id=did,
                municipality_id=mid,
                hazard_id=_to_int(row.get("hazard_id")),
                disaster_type=str(row["disaster_type"]),
                title=str(row["title"])[:320],
                event_date=datetime.strptime(str(row["event_date"]), "%Y-%m-%d").date(),
                incident_timestamp=_to_datetime(row.get("incident_timestamp")),
                reported_at=_to_datetime(row.get("reported_at")),
                latitude=_to_float(row.get("latitude")),
                longitude=_to_float(row.get("longitude")),
                verified=bool(row.get("verified", False)),
                cause=_clean_val(row.get("cause")),
                deaths=deaths,
                missing=missing,
                injured=injured,
                affected_families=affected_families,
                houses_destroyed=houses_destroyed,
                estimated_loss_npr=_to_int(row.get("estimated_loss_npr")),
                historical_event_count=_to_int(row.get("historical_event_count"), 0) or 0,
                nearest_rain_station_id=_clean_val(row.get("nearest_rain_station_id")),
                nearest_rain_station_km=_to_float(row.get("nearest_rain_station_km")),
                severity_tier=_compute_severity_tier(deaths, missing, injured, affected_families, houses_destroyed),
            )
        )
        existing_inc_ids.add(ext_id)
        incidents_inserted += 1

        if len(inc_batch) >= batch_size:
            session.add_all(inc_batch)
            session.commit()
            inc_batch.clear()

    if inc_batch:
        session.add_all(inc_batch)
        session.commit()

    # 4. Seed Environmental Station Measurements
    existing_uids = set(session.scalars(select(EnvironmentalMeasurement.measurement_uid)).all())
    type_to_source = {
        "rain_station": source_ids["bipad_rain_stations"],
        "river_station": source_ids["bipad_river_stations"],
        "weather": source_ids["bipad_weather_api"],
    }
    st_batch: list[EnvironmentalMeasurement] = []
    stations_inserted = 0

    for row in st_df.to_dict(orient="records"):
        mtype = str(row["measurement_type"])
        ext_sid = str(row["station_external_id"])
        measured_raw = _clean_val(row.get("measured_at")) or "latest"
        uid = f"{mtype}:{ext_sid}:{measured_raw}"
        if uid in existing_uids:
            continue

        did = _to_int(row.get("district_id"))
        if did not in existing_dist_ids:
            did = None
        mid = _to_int(row.get("municipality_id"))
        if mid not in existing_muni_ids:
            mid = None

        st_batch.append(
            EnvironmentalMeasurement(
                measurement_uid=uid,
                source_id=type_to_source.get(mtype, source_ids["bipad_rain_stations"]),
                district_id=did,
                municipality_id=mid,
                station_external_id=ext_sid,
                station_name=str(row["station_name"])[:200],
                measurement_type=mtype,
                basin=_clean_val(row.get("basin")),
                latitude=_to_float(row.get("latitude")),
                longitude=_to_float(row.get("longitude")),
                elevation_m=_to_float(row.get("elevation_m")),
                measured_at=_to_datetime(row.get("measured_at")),
                rainfall_1h_mm=_to_float(row.get("rainfall_1h_mm")),
                rainfall_24h_mm=_to_float(row.get("rainfall_24h_mm")),
                river_water_level_m=_to_float(row.get("river_water_level_m")),
                river_warning_level_m=_to_float(row.get("river_warning_level_m")),
                river_danger_level_m=_to_float(row.get("river_danger_level_m")),
                temperature_min_c=_to_float(row.get("temperature_min_c")),
                temperature_max_c=_to_float(row.get("temperature_max_c")),
                humidity_pct=_to_float(row.get("humidity_pct")),
                station_status=_clean_val(row.get("station_status")),
            )
        )
        existing_uids.add(uid)
        stations_inserted += 1

    if st_batch:
        session.add_all(st_batch)
        session.commit()

    summary = {
        "data_sources": len(source_ids),
        "districts_inserted": len(districts_to_add),
        "municipalities_inserted": len(munis_to_add),
        "incidents_inserted": incidents_inserted,
        "stations_inserted": stations_inserted,
    }
    logger.info("Database seeding summary: %s", summary)
    return summary


if __name__ == "__main__":
    with SessionLocal() as db:
        result = seed_database(db)
        print(json.dumps(result, indent=2))
