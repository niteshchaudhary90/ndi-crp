"""Live official NDRRMA/BIPAD alert and DHM station threshold relay service."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import math
import time
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import District, EnvironmentalMeasurement
from app.schemas.api_schemas import LiveAlertItem, LiveAlertsResponse


logger = logging.getLogger("ndi_crp.live_alerts")

_CACHE_TTL_SECONDS = 30.0
_alerts_cache: dict[str, Any] = {"expires_at": 0.0, "items": None, "is_live": False}

HAZARD_ID_NAMES: dict[int, str] = {
    11: "Flood",
    17: "Landslide",
    14: "Heavy Rainfall",
    28: "Inundation",
    8: "Earthquake",
    10: "Fire",
    23: "Thunderbolt",
}


def _normalize_nepal_coords(point_obj: Any) -> tuple[float | None, float | None]:
    """Extract (lat, lon) from GeoJSON Point, fixing swapped [lat, lon] entries in upstream alerts."""
    if not isinstance(point_obj, dict):
        return None, None
    coords = point_obj.get("coordinates")
    if not isinstance(coords, (list, tuple)) or len(coords) < 2:
        return None, None
    try:
        a = float(coords[0])
        b = float(coords[1])
    except (TypeError, ValueError):
        return None, None

    if 80.0 <= a <= 88.25 and 26.3 <= b <= 30.5:
        return round(b, 5), round(a, 5)
    if 26.3 <= a <= 30.5 and 80.0 <= b <= 88.25:
        return round(a, 5), round(b, 5)
    return None, None


def _nearest_district(
    lat: float | None,
    lon: float | None,
    districts_list: list[District],
) -> tuple[int | None, str | None]:
    if lat is None or lon is None:
        return None, None
    best_id: int | None = None
    best_name: str | None = None
    best_dist = float("inf")
    for d in districts_list:
        if d.centroid_lat is None or d.centroid_lon is None:
            continue
        dist_sq = (d.centroid_lat - lat) ** 2 + (d.centroid_lon - lon) ** 2
        if dist_sq < best_dist:
            best_dist = dist_sq
            best_id = d.id
            best_name = d.name_en
    # Only associate if within ~1.2 degrees (~130 km)
    if math.sqrt(best_dist) > 1.2:
        return None, None
    return best_id, best_name


def _fetch_upstream_bipad_items(districts_list: list[District]) -> tuple[list[LiveAlertItem], bool]:
    """Fetch live BIPAD official alerts + DHM danger/warning river & rain stations."""
    base = get_settings().bipad_api_base_url.rstrip("/")
    dist_map = {d.id: d.name_en for d in districts_list}
    items: list[LiveAlertItem] = []

    with httpx.Client(timeout=12.0, headers={"User-Agent": "NDI-CRP-AlertRelay/1.0"}) as client:
        # 1. Official BIPAD Alerts Feed
        alert_resp = client.get(f"{base}/alert/?limit=20&ordering=-started_on")
        alert_resp.raise_for_status()
        for a in alert_resp.json().get("results", []):
            lat, lon = _normalize_nepal_coords(a.get("point"))
            d_id, d_name = _nearest_district(lat, lon, districts_list)
            hid = a.get("hazard")
            h_name = HAZARD_ID_NAMES.get(int(hid), "Hazard Alert") if hid is not None else "Hazard Alert"
            desc = str(a.get("description") or "").strip() or None
            title = str(a.get("title") or "").strip() or f"{h_name} Warning"
            if title.endswith("at"):
                title = f"{title} {d_name or 'Nepal'}"
            items.append(
                LiveAlertItem(
                    alert_id=f"bipad-alert-{a.get('id')}",
                    alert_source="Official NDRRMA BIPAD Alert",
                    severity="WARNING",
                    title=title,
                    hazard_type=h_name,
                    district_id=d_id,
                    district_name=d_name,
                    latitude=lat,
                    longitude=lon,
                    started_at=a.get("startedOn"),
                    expires_at=a.get("expireOn"),
                    verified=bool(a.get("verified", True)),
                    description=desc,
                )
            )

        # 2. Live DHM River Stations Exceeding Warning/Danger Thresholds
        river_resp = client.get(f"{base}/river-stations/?limit=1000")
        river_resp.raise_for_status()
        for rv in river_resp.json().get("results", []):
            status_str = str(rv.get("status") or "").upper()
            if "DANGER" not in status_str and "WARNING" not in status_str or "BELOW" in status_str:
                continue
            severity = "DANGER" if "DANGER" in status_str else "WARNING"
            lat, lon = _normalize_nepal_coords(rv.get("point"))
            did = int(rv["district"]) if rv.get("district") is not None else None
            dname = dist_map.get(did) if did is not None else None
            if dname is None:
                did, dname = _nearest_district(lat, lon, districts_list)
            wl = rv.get("waterLevel")
            warn_l = rv.get("warningLevel")
            dng_l = rv.get("dangerLevel")
            items.append(
                LiveAlertItem(
                    alert_id=f"dhm-river-{rv.get('id')}",
                    alert_source="Live DHM River Gauge Station",
                    severity=severity,
                    title=f"{rv.get('title', 'River Station')} — {status_str.title()}",
                    hazard_type="Flood",
                    district_id=did,
                    district_name=dname,
                    basin=rv.get("basin"),
                    latitude=lat,
                    longitude=lon,
                    water_level_m=float(wl) if wl is not None else None,
                    warning_level_m=float(warn_l) if warn_l is not None else None,
                    danger_level_m=float(dng_l) if dng_l is not None else None,
                    started_at=rv.get("waterLevelOn") or rv.get("modifiedOn"),
                    verified=True,
                    description=f"River gauge status: {status_str}. Steady trend: {rv.get('steady') or 'N/A'}.",
                )
            )

        # 3. Live DHM Rain Stations Flagged Warning/Danger
        rain_resp = client.get(f"{base}/rain-stations/?limit=1000")
        rain_resp.raise_for_status()
        for rn in rain_resp.json().get("results", []):
            st_obj = rn.get("status") if isinstance(rn.get("status"), dict) else {}
            if not st_obj.get("danger") and not st_obj.get("warning"):
                continue
            severity = "DANGER" if st_obj.get("danger") else "WARNING"
            lat, lon = _normalize_nepal_coords(rn.get("point"))
            did = int(rn["district"]) if rn.get("district") is not None else None
            dname = dist_map.get(did) if did is not None else None
            avgs = {a.get("interval"): a.get("value") for a in (rn.get("averages") or []) if isinstance(a, dict)}
            r24 = avgs.get(24)
            items.append(
                LiveAlertItem(
                    alert_id=f"dhm-rain-{rn.get('id')}",
                    alert_source="Live DHM Rainfall Station",
                    severity=severity,
                    title=f"{rn.get('title', 'Rain Station')} — Heavy Rainfall {severity.title()}",
                    hazard_type="Heavy Rainfall",
                    district_id=did,
                    district_name=dname,
                    basin=rn.get("basin"),
                    latitude=lat,
                    longitude=lon,
                    rainfall_24h_mm=float(r24) if r24 is not None else None,
                    started_at=rn.get("measuredOn") or rn.get("modifiedOn"),
                    verified=True,
                    description=f"24h rainfall reading: {r24 if r24 is not None else 'N/A'} mm.",
                )
            )

    severity_rank = {"DANGER": 0, "WARNING": 1, "INFO": 2}
    items.sort(key=lambda x: (severity_rank.get(x.severity, 3), str(x.started_at or "")), reverse=False)
    return items, True


def _fallback_db_alerts(db: Session, districts_list: list[District]) -> list[LiveAlertItem]:
    """Fall back to seeded PostgreSQL station threshold breaches when offline."""
    dist_map = {d.id: d.name_en for d in districts_list}
    rows = db.scalars(
        select(EnvironmentalMeasurement)
        .where(EnvironmentalMeasurement.station_status.ilike("%DANGER%") | EnvironmentalMeasurement.station_status.ilike("%WARNING%"))
        .order_by(EnvironmentalMeasurement.measured_at.desc())
        .limit(50)
    ).all()
    items: list[LiveAlertItem] = []
    for st in rows:
        st_up = str(st.station_status or "").upper()
        if "BELOW" in st_up:
            continue
        severity: Any = "DANGER" if "DANGER" in st_up else "WARNING"
        items.append(
            LiveAlertItem(
                alert_id=f"db-{st.station_external_id}",
                alert_source="Cached DB Station Snapshot (Offline Fallback)",
                severity=severity,
                title=f"{st.station_name} — {st.station_status}",
                hazard_type="Flood" if st.measurement_type == "river_station" else "Heavy Rainfall",
                district_id=st.district_id,
                district_name=dist_map.get(st.district_id) if st.district_id else None,
                basin=st.basin,
                latitude=st.latitude,
                longitude=st.longitude,
                water_level_m=st.river_water_level_m,
                warning_level_m=st.river_warning_level_m,
                danger_level_m=st.river_danger_level_m,
                rainfall_24h_mm=st.rainfall_24h_mm,
                started_at=st.measured_at.isoformat() if st.measured_at else None,
                verified=True,
                description="Relayed from last locally stored station snapshot because live BIPAD API was unreachable.",
            )
        )
    return items


def clear_live_alerts_cache() -> None:
    """Clear TTL cache (used in automated tests)."""
    _alerts_cache["expires_at"] = 0.0
    _alerts_cache["items"] = None
    _alerts_cache["is_live"] = False


def get_live_alerts(
    db: Session,
    district_id: int | None = None,
    severity: str | None = None,
) -> LiveAlertsResponse:
    """Return live relayed official BIPAD/DHM alerts and station threshold breaches."""
    now = time.monotonic()
    districts_list = list(db.scalars(select(District)).all())

    if _alerts_cache["items"] is not None and now < _alerts_cache["expires_at"]:
        all_items: list[LiveAlertItem] = _alerts_cache["items"]
        is_live: bool = _alerts_cache["is_live"]
    else:
        try:
            all_items, is_live = _fetch_upstream_bipad_items(districts_list)
            _alerts_cache["items"] = all_items
            _alerts_cache["is_live"] = True
            _alerts_cache["expires_at"] = now + _CACHE_TTL_SECONDS
        except Exception as exc:
            logger.warning("Live BIPAD alert fetch failed, falling back to cached DB snapshots: %s", exc)
            all_items = _fallback_db_alerts(db, districts_list)
            is_live = False

    filtered = all_items
    if district_id is not None:
        filtered = [i for i in filtered if i.district_id == district_id]
    if severity:
        sev_upper = severity.upper()
        filtered = [i for i in filtered if i.severity == sev_upper]

    danger_count = sum(1 for i in filtered if i.severity == "DANGER")
    warning_count = sum(1 for i in filtered if i.severity == "WARNING")

    return LiveAlertsResponse(
        fetched_at_utc=datetime.now(timezone.utc),
        is_live_feed=is_live,
        source_attribution="Relayed directly from Official NDRRMA BIPAD Portal (/api/v1/alert/) & DHM Telemetry Stations.",
        official_notice=(
            "Official emergency authority remains with NDRRMA (bipadportal.gov.np) and DHM (dhm.gov.np). "
            "This feed relays their verified alerts and live river/rain threshold breaches in real time."
        ),
        total_alerts=len(filtered),
        danger_count=danger_count,
        warning_count=warning_count,
        items=filtered,
    )
