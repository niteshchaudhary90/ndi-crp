"""Data cleaning, standardization, deduplication, and validation pipeline for NDI-CRP."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from typing import Any

import numpy as np
import pandas as pd

from ml.config import (
    DATA_REPORTS_DIR,
    NEPAL_BOUNDS,
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    SAMPLE_DATA_DIR,
    ensure_directories,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ndi_crp.preprocess")


def clean_text(value: Any) -> str | None:
    """Normalize whitespace and return None for blank strings."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    cleaned = re.sub(r"\s+", " ", str(value)).strip()
    return cleaned if cleaned else None


def load_json_list(path: Path) -> list[dict[str, Any]]:
    """Read a JSON file containing a list of records."""
    if not path.exists():
        logger.warning("Missing raw file: %s", path)
        return []
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, dict) and "results" in data:
        return list(data["results"])
    return list(data) if isinstance(data, list) else []


def extract_point(point_obj: Any) -> tuple[float | None, float | None]:
    """Extract (latitude, longitude) from a GeoJSON Point object."""
    if not isinstance(point_obj, dict):
        return None, None
    coords = point_obj.get("coordinates")
    if not isinstance(coords, (list, tuple)) or len(coords) < 2:
        return None, None
    try:
        lon = float(coords[0])
        lat = float(coords[1])
        return lat, lon
    except (TypeError, ValueError):
        return None, None


def is_within_nepal(lat: float | None, lon: float | None) -> bool:
    """Check whether coordinates fall inside Nepal's approximate bounding box."""
    if lat is None or lon is None or np.isnan(lat) or np.isnan(lon):
        return False
    return (
        NEPAL_BOUNDS["lat_min"] <= lat <= NEPAL_BOUNDS["lat_max"]
        and NEPAL_BOUNDS["lon_min"] <= lon <= NEPAL_BOUNDS["lon_max"]
    )


def haversine_km(lat1: float, lon1: float, lat2_arr: np.ndarray, lon2_arr: np.ndarray) -> np.ndarray:
    """Compute vectorized great-circle distance in kilometers."""
    r_km = 6371.0
    lat1_r = np.radians(lat1)
    lon1_r = np.radians(lon1)
    lat2_r = np.radians(lat2_arr)
    lon2_r = np.radians(lon2_arr)
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlon / 2.0) ** 2
    return 2.0 * r_km * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def build_administrative_tables(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[int, int]]:
    """Build standardized district, municipality, and ward->municipality lookups."""
    provinces_raw = load_json_list(raw_dir / "provinces.json")
    province_map = {
        int(p["id"]): clean_text(p.get("titleEn") or p.get("title")) or f"Province {p['id']}"
        for p in provinces_raw
        if p.get("id") is not None
    }

    districts_rows: list[dict[str, Any]] = []
    for d in load_json_list(raw_dir / "districts.json"):
        lat, lon = extract_point(d.get("centroid"))
        prov_id = int(d["province"]) if d.get("province") is not None else None
        districts_rows.append(
            {
                "district_id": int(d["id"]),
                "bipad_id": int(d["id"]),
                "code": clean_text(d.get("code")) or f"district-{d['id']}",
                "name_en": clean_text(d.get("title_en") or d.get("title")),
                "name_ne": clean_text(d.get("title_ne")),
                "province_id": prov_id,
                "province_name": province_map.get(prov_id) if prov_id is not None else None,
                "centroid_lat": lat,
                "centroid_lon": lon,
                "bbox_json": json.dumps(d.get("bbox")) if d.get("bbox") is not None else None,
            }
        )
    districts_df = pd.DataFrame(districts_rows).drop_duplicates(subset=["district_id"]).sort_values("district_id")

    muni_rows: list[dict[str, Any]] = []
    for m in load_json_list(raw_dir / "municipalities.json"):
        lat, lon = extract_point(m.get("centroid"))
        muni_rows.append(
            {
                "municipality_id": int(m["id"]),
                "bipad_id": int(m["id"]),
                "district_id": int(m["district"]) if m.get("district") is not None else None,
                "code": clean_text(m.get("code")) or f"muni-{m['id']}",
                "name_en": clean_text(m.get("title_en") or m.get("title")),
                "name_ne": clean_text(m.get("title_ne")),
                "municipality_type": clean_text(m.get("type")),
                "centroid_lat": lat,
                "centroid_lon": lon,
            }
        )
    munis_df = pd.DataFrame(muni_rows).drop_duplicates(subset=["municipality_id"]).sort_values("municipality_id")

    ward_to_muni: dict[int, int] = {}
    for w in load_json_list(raw_dir / "wards.json"):
        if w.get("id") is not None and w.get("municipality") is not None:
            ward_to_muni[int(w["id"])] = int(w["municipality"])

    return districts_df, munis_df, ward_to_muni


def safe_nonneg_int(val: Any) -> int:
    """Coerce numeric loss counts to non-negative integers (default 0 if null)."""
    if val is None:
        return 0
    try:
        num = int(float(val))
        return max(0, num)
    except (TypeError, ValueError):
        return 0


def parse_extra_csv_or_json(file_path: Path) -> pd.DataFrame:
    """Import external CSV or JSON file and standardize core columns if present."""
    if not file_path.exists():
        raise FileNotFoundError(f"External dataset not found: {file_path}")
    if file_path.suffix.lower() == ".csv":
        df = pd.read_csv(file_path)
    elif file_path.suffix.lower() == ".json":
        raw = json.loads(file_path.read_text(encoding="utf-8"))
        records = raw.get("results", raw) if isinstance(raw, dict) else raw
        df = pd.DataFrame(records)
    else:
        raise ValueError(f"Unsupported external dataset format: {file_path.suffix}")
    return df


def process_incidents(
    raw_dir: Path,
    districts_df: pd.DataFrame,
    munis_df: pd.DataFrame,
    ward_to_muni: dict[int, int],
    stations_df: pd.DataFrame,
    extra_files: list[Path] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean, validate, standardize, deduplicate, and enrich disaster incidents."""
    hazard_map = {
        int(h["id"]): clean_text(h.get("titleEn") or h.get("title"))
        for h in load_json_list(raw_dir / "hazards.json")
        if h.get("id") is not None
    }
    muni_to_district = dict(zip(munis_df["municipality_id"], munis_df["district_id"]))
    district_name_map = dict(zip(districts_df["district_id"], districts_df["name_en"]))
    province_name_map = dict(zip(districts_df["district_id"], districts_df["province_name"]))
    muni_name_map = dict(zip(munis_df["municipality_id"], munis_df["name_en"]))
    district_name_to_id = {
        str(name).strip().lower(): int(did)
        for did, name in district_name_map.items()
        if name
    }

    dist_coords = districts_df.dropna(subset=["centroid_lat", "centroid_lon"])
    dist_ids_arr = dist_coords["district_id"].to_numpy()
    dist_lats_arr = dist_coords["centroid_lat"].to_numpy(dtype=float)
    dist_lons_arr = dist_coords["centroid_lon"].to_numpy(dtype=float)

    raw_records: list[dict[str, Any]] = []
    per_file_counts: dict[str, int] = {}
    for inc_path in sorted(raw_dir.glob("incidents_*.json")):
        recs = load_json_list(inc_path)
        per_file_counts[inc_path.name] = len(recs)
        raw_records.extend(recs)

    normalized_rows: list[dict[str, Any]] = []
    out_of_bounds_coords = 0
    invalid_dates = 0
    centroid_fallbacks = 0
    unresolved_district = 0

    for rec in raw_records:
        bipad_id = rec.get("id")
        if bipad_id is None:
            continue

        hazard_val = rec.get("hazard")
        if isinstance(hazard_val, dict):
            hazard_id = int(hazard_val["id"])
            disaster_type = clean_text(hazard_val.get("titleEn") or hazard_val.get("title"))
        else:
            hazard_id = int(hazard_val) if hazard_val is not None else -1
            disaster_type = hazard_map.get(hazard_id, f"Hazard-{hazard_id}")

        lat, lon = extract_point(rec.get("point"))
        coords_valid = is_within_nepal(lat, lon)
        if (lat is not None or lon is not None) and not coords_valid:
            out_of_bounds_coords += 1
            lat, lon = None, None

        # Resolve municipality and district via ward hierarchy first
        muni_id: int | None = None
        dist_id: int | None = None
        resolution_method = "unresolved"
        wards = rec.get("wards") or []
        if isinstance(wards, list) and wards:
            first_ward = wards[0]
            ward_id = int(first_ward["id"]) if isinstance(first_ward, dict) else int(first_ward)
            muni_id = ward_to_muni.get(ward_id)
            if muni_id is not None:
                dist_id = muni_to_district.get(muni_id)
                if dist_id is not None:
                    resolution_method = "ward_hierarchy"

        # Fallback to nearest district centroid if coordinates are valid in Nepal
        if dist_id is None and coords_valid and lat is not None and lon is not None and len(dist_ids_arr) > 0:
            dists = haversine_km(lat, lon, dist_lats_arr, dist_lons_arr)
            dist_id = int(dist_ids_arr[int(np.argmin(dists))])
            resolution_method = "centroid_fallback"
            centroid_fallbacks += 1

        if dist_id is None:
            unresolved_district += 1

        raw_inc_ts = rec.get("incidentOn") or rec.get("reportedOn")
        parsed_ts = pd.to_datetime(raw_inc_ts, errors="coerce", utc=True)
        if pd.isna(parsed_ts):
            invalid_dates += 1
            continue
        parsed_local = parsed_ts.tz_convert("Asia/Kathmandu")
        event_date_str = parsed_local.strftime("%Y-%m-%d")
        if parsed_local.year < 1990 or parsed_local.date() > datetime.now(timezone.utc).date():
            invalid_dates += 1
            continue

        reported_ts = pd.to_datetime(rec.get("reportedOn"), errors="coerce", utc=True)
        loss = rec.get("loss") if isinstance(rec.get("loss"), dict) else {}

        est_loss_raw = loss.get("estimatedLoss")
        try:
            est_loss = max(0, int(float(est_loss_raw))) if est_loss_raw is not None else None
        except (TypeError, ValueError):
            est_loss = None

        normalized_rows.append(
            {
                "disaster_id": f"bipad-{int(bipad_id)}",
                "bipad_incident_id": int(bipad_id),
                "hazard_id": hazard_id,
                "disaster_type": disaster_type or "Unknown",
                "title": clean_text(rec.get("title")) or f"{disaster_type} Incident #{bipad_id}",
                "district_id": dist_id,
                "district": district_name_map.get(dist_id) if dist_id is not None else None,
                "province": province_name_map.get(dist_id) if dist_id is not None else None,
                "municipality_id": muni_id,
                "municipality": muni_name_map.get(muni_id) if muni_id is not None else None,
                "district_resolution_method": resolution_method,
                "latitude": lat,
                "longitude": lon,
                "has_valid_coordinates": coords_valid,
                "event_date": event_date_str,
                "incident_timestamp": parsed_local.isoformat(),
                "reported_at": reported_ts.tz_convert("Asia/Kathmandu").isoformat() if pd.notna(reported_ts) else None,
                "verified": bool(rec.get("verified", False)),
                "cause": clean_text(rec.get("cause")),
                "deaths": safe_nonneg_int(loss.get("peopleDeathCount")),
                "missing": safe_nonneg_int(loss.get("peopleMissingCount")),
                "injured": safe_nonneg_int(loss.get("peopleInjuredCount")),
                "affected_families": safe_nonneg_int(loss.get("familyAffectedCount")),
                "houses_destroyed": safe_nonneg_int(loss.get("infrastructureDestroyedHouseCount")),
                "estimated_loss_npr": est_loss,
                "source": clean_text(rec.get("dataSource")) or "bipad_portal_api_v1",
            }
        )

    # Optional ingestion of external CSV/JSON datasets
    external_rows_loaded = 0
    for ext_path in extra_files or []:
        ext_df = parse_extra_csv_or_json(ext_path)
        for idx, row in ext_df.iterrows():
            ext_id = clean_text(row.get("disaster_id")) or f"ext-{ext_path.stem}-{idx}"
            d_name = clean_text(row.get("district"))
            d_id = district_name_to_id.get(d_name.lower()) if d_name else None
            lat = pd.to_numeric(row.get("latitude"), errors="coerce")
            lon = pd.to_numeric(row.get("longitude"), errors="coerce")
            lat_f = float(lat) if pd.notna(lat) and is_within_nepal(float(lat), float(lon)) else None
            lon_f = float(lon) if lat_f is not None and pd.notna(lon) else None
            ev_dt = pd.to_datetime(row.get("event_date"), errors="coerce")
            if pd.isna(ev_dt):
                continue
            external_rows_loaded += 1
            normalized_rows.append(
                {
                    "disaster_id": ext_id,
                    "bipad_incident_id": None,
                    "hazard_id": None,
                    "disaster_type": clean_text(row.get("disaster_type")) or "Unknown",
                    "title": clean_text(row.get("title")) or f"External {ext_id}",
                    "district_id": d_id,
                    "district": district_name_map.get(d_id, d_name) if d_id is not None else d_name,
                    "province": province_name_map.get(d_id) if d_id is not None else None,
                    "municipality_id": None,
                    "municipality": clean_text(row.get("municipality")),
                    "district_resolution_method": "external_name_match" if d_id else "unresolved",
                    "latitude": lat_f,
                    "longitude": lon_f,
                    "has_valid_coordinates": lat_f is not None,
                    "event_date": ev_dt.strftime("%Y-%m-%d"),
                    "incident_timestamp": ev_dt.isoformat(),
                    "reported_at": None,
                    "verified": False,
                    "cause": clean_text(row.get("cause")),
                    "deaths": safe_nonneg_int(row.get("deaths")),
                    "missing": safe_nonneg_int(row.get("missing")),
                    "injured": safe_nonneg_int(row.get("injured")),
                    "affected_families": safe_nonneg_int(row.get("affected_families")),
                    "houses_destroyed": safe_nonneg_int(row.get("houses_destroyed")),
                    "estimated_loss_npr": None,
                    "source": clean_text(row.get("source")) or ext_path.name,
                }
            )

    df = pd.DataFrame(normalized_rows)
    pre_dedup_count = len(df)
    df = df.drop_duplicates(subset=["disaster_id"], keep="last").copy()
    exact_id_duplicates_removed = pre_dedup_count - len(df)

    # Identify and remove exact content duplicates (same type, district, date, rounded coords, title, loss)
    df["_lat4"] = df["latitude"].round(4)
    df["_lon4"] = df["longitude"].round(4)
    content_cols = [
        "disaster_type",
        "district_id",
        "event_date",
        "_lat4",
        "_lon4",
        "title",
        "deaths",
        "affected_families",
    ]
    pre_content_dedup = len(df)
    df = df.drop_duplicates(subset=content_cols, keep="first").copy()
    content_duplicates_removed = pre_content_dedup - len(df)

    near_dup_mask = df.duplicated(subset=["disaster_type", "district_id", "event_date", "_lat4", "_lon4"], keep="first")
    near_duplicates_detected = int(near_dup_mask.sum())
    df = df.drop(columns=["_lat4", "_lon4"])

    # Chronological sorting & leakage-free historical count prior to each event
    df = df.sort_values(["event_date", "bipad_incident_id", "disaster_id"], na_position="last").reset_index(drop=True)
    df["historical_event_count"] = 0
    valid_dist_mask = df["district_id"].notna()
    df.loc[valid_dist_mask, "historical_event_count"] = df.loc[valid_dist_mask].groupby("district_id").cumcount()

    # Nearest station static distance metadata (no weather value leakage)
    df["nearest_rain_station_id"] = None
    df["nearest_rain_station_km"] = np.nan
    rain_st = pd.DataFrame()
    if not stations_df.empty and "measurement_type" in stations_df.columns:
        rain_st = stations_df[
            (stations_df["measurement_type"] == "rain_station")
            & stations_df["latitude"].notna()
            & stations_df["longitude"].notna()
        ]
    if not rain_st.empty:
        st_ids = rain_st["station_external_id"].to_numpy()
        st_lats = rain_st["latitude"].to_numpy(dtype=float)
        st_lons = rain_st["longitude"].to_numpy(dtype=float)
        nearest_ids: list[str | None] = []
        nearest_kms: list[float] = []
        for lat_v, lon_v in zip(df["latitude"], df["longitude"]):
            if pd.notna(lat_v) and pd.notna(lon_v):
                dists = haversine_km(float(lat_v), float(lon_v), st_lats, st_lons)
                idx_min = int(np.argmin(dists))
                nearest_ids.append(str(st_ids[idx_min]))
                nearest_kms.append(round(float(dists[idx_min]), 2))
            else:
                nearest_ids.append(None)
                nearest_kms.append(np.nan)
        df["nearest_rain_station_id"] = nearest_ids
        df["nearest_rain_station_km"] = nearest_kms

    stats = {
        "raw_incident_files": per_file_counts,
        "raw_total_records": len(raw_records),
        "external_rows_loaded": external_rows_loaded,
        "invalid_dates_dropped": invalid_dates,
        "out_of_bounds_coords_nullified": out_of_bounds_coords,
        "centroid_fallback_resolutions": centroid_fallbacks,
        "unresolved_district_records": unresolved_district,
        "exact_id_duplicates_removed": exact_id_duplicates_removed,
        "content_duplicates_removed": content_duplicates_removed,
        "near_duplicates_flagged": near_duplicates_detected,
        "cleaned_total_records": len(df),
        "date_range": {
            "min": str(df["event_date"].min()) if not df.empty else None,
            "max": str(df["event_date"].max()) if not df.empty else None,
        },
        "district_coverage_count": int(df["district_id"].nunique(dropna=True)),
        "disaster_type_counts": {str(k): int(v) for k, v in df["disaster_type"].value_counts().items()},
        "missing_values": {col: int(df[col].isna().sum()) for col in df.columns},
    }
    return df, stats


def process_stations(raw_dir: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Standardize rain stations, river stations, and latest weather snapshots."""
    rows: list[dict[str, Any]] = []

    for r in load_json_list(raw_dir / "rain_stations.json"):
        lat, lon = extract_point(r.get("point"))
        if not is_within_nepal(lat, lon):
            lat, lon = None, None
        avgs = {a.get("interval"): a.get("value") for a in (r.get("averages") or []) if isinstance(a, dict)}
        status_obj = r.get("status") if isinstance(r.get("status"), dict) else {}
        status_label = "DANGER" if status_obj.get("danger") else ("WARNING" if status_obj.get("warning") else "NORMAL")
        rows.append(
            {
                "station_external_id": f"rain-{r['id']}",
                "measurement_type": "rain_station",
                "station_name": clean_text(r.get("title")) or f"Rain Station {r['id']}",
                "basin": clean_text(r.get("basin")),
                "district_id": int(r["district"]) if r.get("district") is not None else None,
                "municipality_id": int(r["municipality"]) if r.get("municipality") is not None else None,
                "latitude": lat,
                "longitude": lon,
                "elevation_m": pd.to_numeric(r.get("elevation"), errors="coerce"),
                "measured_at": r.get("measuredOn") or r.get("modifiedOn"),
                "rainfall_1h_mm": pd.to_numeric(avgs.get(1), errors="coerce"),
                "rainfall_24h_mm": pd.to_numeric(avgs.get(24), errors="coerce"),
                "river_water_level_m": np.nan,
                "river_warning_level_m": np.nan,
                "river_danger_level_m": np.nan,
                "temperature_min_c": np.nan,
                "temperature_max_c": np.nan,
                "humidity_pct": np.nan,
                "station_status": status_label,
                "source": clean_text(r.get("dataSource")) or "bipad_dhm_rain",
            }
        )

    for rv in load_json_list(raw_dir / "river_stations.json"):
        lat, lon = extract_point(rv.get("point"))
        if not is_within_nepal(lat, lon):
            lat, lon = None, None
        rows.append(
            {
                "station_external_id": f"river-{rv['id']}",
                "measurement_type": "river_station",
                "station_name": clean_text(rv.get("title")) or f"River Station {rv['id']}",
                "basin": clean_text(rv.get("basin")),
                "district_id": int(rv["district"]) if rv.get("district") is not None else None,
                "municipality_id": int(rv["municipality"]) if rv.get("municipality") is not None else None,
                "latitude": lat,
                "longitude": lon,
                "elevation_m": pd.to_numeric(rv.get("elevation"), errors="coerce"),
                "measured_at": rv.get("waterLevelOn") or rv.get("modifiedOn"),
                "rainfall_1h_mm": np.nan,
                "rainfall_24h_mm": np.nan,
                "river_water_level_m": pd.to_numeric(rv.get("waterLevel"), errors="coerce"),
                "river_warning_level_m": pd.to_numeric(rv.get("warningLevel"), errors="coerce"),
                "river_danger_level_m": pd.to_numeric(rv.get("dangerLevel"), errors="coerce"),
                "temperature_min_c": np.nan,
                "temperature_max_c": np.nan,
                "humidity_pct": np.nan,
                "station_status": clean_text(rv.get("status")) or clean_text(rv.get("steady")),
                "source": clean_text(rv.get("dataSource")) or "bipad_dhm_river",
            }
        )

    for w in load_json_list(raw_dir / "weather_latest.json"):
        lat, lon = extract_point(w.get("point"))
        if not is_within_nepal(lat, lon):
            lat, lon = None, None
        rows.append(
            {
                "station_external_id": f"weather-{w['id']}",
                "measurement_type": "weather",
                "station_name": clean_text(w.get("location")) or f"Weather {w['id']}",
                "basin": None,
                "district_id": None,
                "municipality_id": None,
                "latitude": lat,
                "longitude": lon,
                "elevation_m": np.nan,
                "measured_at": w.get("recordedDate") or w.get("modifiedOn"),
                "rainfall_1h_mm": np.nan,
                "rainfall_24h_mm": pd.to_numeric(w.get("rainfall"), errors="coerce"),
                "river_water_level_m": np.nan,
                "river_warning_level_m": np.nan,
                "river_danger_level_m": np.nan,
                "temperature_min_c": pd.to_numeric(w.get("minimumTemp"), errors="coerce"),
                "temperature_max_c": pd.to_numeric(w.get("maximumTemp"), errors="coerce"),
                "humidity_pct": pd.to_numeric(w.get("humidity"), errors="coerce"),
                "station_status": clean_text(w.get("weather")),
                "source": "bipad_weather",
            }
        )

    station_columns = [
        "station_external_id",
        "measurement_type",
        "station_name",
        "basin",
        "district_id",
        "municipality_id",
        "latitude",
        "longitude",
        "elevation_m",
        "measured_at",
        "rainfall_1h_mm",
        "rainfall_24h_mm",
        "river_water_level_m",
        "river_warning_level_m",
        "river_danger_level_m",
        "temperature_min_c",
        "temperature_max_c",
        "humidity_pct",
        "station_status",
        "source",
    ]
    stations_df = pd.DataFrame(rows, columns=station_columns)
    if not stations_df.empty:
        parsed_m = pd.to_datetime(stations_df["measured_at"], errors="coerce", utc=True)
        stations_df["measured_at"] = parsed_m.dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        before = len(stations_df)
        stations_df = stations_df.drop_duplicates(
            subset=["measurement_type", "station_external_id", "measured_at"], keep="last"
        ).reset_index(drop=True)
        dups_removed = before - len(stations_df)
    else:
        dups_removed = 0

    station_stats = {
        "total_cleaned_records": len(stations_df),
        "duplicates_removed": dups_removed,
        "by_type": {str(k): int(v) for k, v in stations_df["measurement_type"].value_counts().items()}
        if not stations_df.empty
        else {},
        "missing_values": {col: int(stations_df[col].isna().sum()) for col in stations_df.columns}
        if not stations_df.empty
        else {},
    }
    return stations_df, station_stats


def write_validation_markdown(report: dict[str, Any], output_md: Path) -> None:
    """Write a human-readable Markdown validation report."""
    inc = report["incidents"]
    st = report["environmental_stations"]
    lines = [
        "# Data Validation Report (NDI-CRP)",
        "",
        f"- **Generated At (UTC):** `{report['generated_at_utc']}`",
        f"- **Districts Processed:** `{report['districts_count']}`",
        f"- **Municipalities Processed:** `{report['municipalities_count']}`",
        "",
        "## 1. Disaster Incidents Summary",
        f"- **Raw Records Loaded:** `{inc['raw_total_records']}`",
        f"- **Cleaned Records Saved:** `{inc['cleaned_total_records']}`",
        f"- **Invalid Dates Dropped:** `{inc['invalid_dates_dropped']}`",
        f"- **Out-of-Bounds Coordinates Nullified:** `{inc['out_of_bounds_coords_nullified']}`",
        f"- **Exact ID Duplicates Removed:** `{inc['exact_id_duplicates_removed']}`",
        f"- **Exact Content Duplicates Removed:** `{inc['content_duplicates_removed']}`",
        f"- **Same-Day Location Overlaps Flagged:** `{inc['near_duplicates_flagged']}`",
        f"- **Centroid Fallback Resolutions:** `{inc['centroid_fallback_resolutions']}`",
        f"- **Unresolved Districts:** `{inc['unresolved_district_records']}`",
        f"- **Date Coverage:** `{inc['date_range']['min']}` to `{inc['date_range']['max']}`",
        f"- **District Coverage:** `{inc['district_coverage_count']}` / `77` districts",
        "",
        "### Incident Counts by Disaster Type",
    ]
    for dtype, cnt in inc["disaster_type_counts"].items():
        lines.append(f"- `{dtype}`: `{cnt}`")

    lines.extend(["", "### Missing Values (Incidents)", "| Column | Missing Count |", "| :--- | ---: |"])
    for col, mcnt in inc["missing_values"].items():
        lines.append(f"| `{col}` | {mcnt} |")

    lines.extend(
        [
            "",
            "## 2. Environmental Stations Summary",
            f"- **Total Station/Weather Records:** `{st['total_cleaned_records']}`",
            f"- **Duplicates Removed:** `{st['duplicates_removed']}`",
        ]
    )
    for mtype, cnt in st["by_type"].items():
        lines.append(f"- `{mtype}`: `{cnt}`")

    output_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_preprocessing(
    raw_dir: Path = RAW_DATA_DIR,
    processed_dir: Path = PROCESSED_DATA_DIR,
    reports_dir: Path = DATA_REPORTS_DIR,
    sample_dir: Path = SAMPLE_DATA_DIR,
    extra_files: list[Path] | None = None,
) -> dict[str, Any]:
    """Execute full cleaning, standardization, and validation report generation."""
    ensure_directories()
    for folder in (processed_dir, reports_dir, sample_dir):
        folder.mkdir(parents=True, exist_ok=True)

    districts_df, munis_df, ward_to_muni = build_administrative_tables(raw_dir)
    stations_df, station_stats = process_stations(raw_dir)
    incidents_df, incident_stats = process_incidents(
        raw_dir, districts_df, munis_df, ward_to_muni, stations_df, extra_files=extra_files
    )

    districts_df.to_csv(processed_dir / "districts.csv", index=False)
    munis_df.to_csv(processed_dir / "municipalities.csv", index=False)
    incidents_df.to_csv(processed_dir / "incidents_cleaned.csv", index=False)
    stations_df.to_csv(processed_dir / "environmental_stations.csv", index=False)

    # Save small offline fixture for unit tests / offline UI dev
    sample_records = incidents_df.head(25).to_dict(orient="records")
    sample_payload = {
        "note": "Real BIPAD subset sample (first 25 chronologically sorted records) for offline automated tests only.",
        "records": sample_records,
    }
    (sample_dir / "incidents_sample.json").write_text(
        json.dumps(sample_payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "districts_count": len(districts_df),
        "municipalities_count": len(munis_df),
        "incidents": incident_stats,
        "environmental_stations": station_stats,
    }
    (reports_dir / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_validation_markdown(report, reports_dir / "DATA_VALIDATION_REPORT.md")
    logger.info("Preprocessing complete. Cleaned incidents: %d", len(incidents_df))
    return report


if __name__ == "__main__":
    summary = run_preprocessing()
    print(json.dumps(summary, indent=2))
