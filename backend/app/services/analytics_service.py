"""Database query and aggregation services for NDI-CRP FastAPI endpoints."""

from __future__ import annotations

from datetime import date
import math
from typing import Literal

from sqlalchemy import and_, case, extract, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    DataSource,
    DisasterIncident,
    District,
    EnvironmentalMeasurement,
    Municipality,
)
from app.schemas.api_schemas import (
    DistrictOption,
    DistrictStatItem,
    IncidentDetailResponse,
    IncidentSummary,
    LocationsResponse,
    MunicipalityOption,
    OverviewStatisticsResponse,
    PaginatedIncidentsResponse,
    StationReadingSummary,
    TrendPoint,
    TrendsResponse,
)


def _incident_to_summary(inc: DisasterIncident) -> IncidentSummary:
    return IncidentSummary(
        id=inc.id,
        external_disaster_id=inc.external_disaster_id,
        disaster_type=inc.disaster_type,
        title=inc.title,
        district_id=inc.district_id,
        district_name=inc.district.name_en if inc.district else f"District {inc.district_id}",
        province_name=inc.district.province_name if inc.district else None,
        municipality_id=inc.municipality_id,
        municipality_name=inc.municipality.name_en if inc.municipality else None,
        event_date=inc.event_date,
        latitude=inc.latitude,
        longitude=inc.longitude,
        verified=inc.verified,
        deaths=inc.deaths,
        missing=inc.missing,
        injured=inc.injured,
        affected_families=inc.affected_families,
        houses_destroyed=inc.houses_destroyed,
        severity_tier=inc.severity_tier,
    )


def _station_to_summary(st: EnvironmentalMeasurement) -> StationReadingSummary:
    return StationReadingSummary(
        station_external_id=st.station_external_id,
        station_name=st.station_name,
        measurement_type=st.measurement_type,
        basin=st.basin,
        latitude=st.latitude,
        longitude=st.longitude,
        elevation_m=st.elevation_m,
        measured_at=st.measured_at,
        rainfall_1h_mm=st.rainfall_1h_mm,
        rainfall_24h_mm=st.rainfall_24h_mm,
        river_water_level_m=st.river_water_level_m,
        river_warning_level_m=st.river_warning_level_m,
        river_danger_level_m=st.river_danger_level_m,
        station_status=st.station_status,
    )


def list_incidents(
    db: Session,
    page: int = 1,
    page_size: int = 25,
    disaster_type: str | None = None,
    district_id: int | None = None,
    municipality_id: int | None = None,
    severity_tier: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    search: str | None = None,
    has_coordinates: bool | None = None,
) -> PaginatedIncidentsResponse:
    """Return filtered and paginated disaster incidents."""
    base_stmt = (
        select(DisasterIncident)
        .join(District, DisasterIncident.district_id == District.id)
        .options(
            joinedload(DisasterIncident.district),
            joinedload(DisasterIncident.municipality),
        )
    )
    count_stmt = select(func.count(DisasterIncident.id)).join(
        District, DisasterIncident.district_id == District.id
    )

    conditions = []
    if disaster_type:
        conditions.append(DisasterIncident.disaster_type == disaster_type)
    if district_id is not None:
        conditions.append(DisasterIncident.district_id == district_id)
    if municipality_id is not None:
        conditions.append(DisasterIncident.municipality_id == municipality_id)
    if severity_tier:
        conditions.append(DisasterIncident.severity_tier == severity_tier)
    if start_date is not None:
        conditions.append(DisasterIncident.event_date >= start_date)
    if end_date is not None:
        conditions.append(DisasterIncident.event_date <= end_date)
    if has_coordinates is True:
        conditions.append(DisasterIncident.latitude.is_not(None))
        conditions.append(DisasterIncident.longitude.is_not(None))
    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                DisasterIncident.title.ilike(pattern),
                District.name_en.ilike(pattern),
                DisasterIncident.external_disaster_id.ilike(pattern),
            )
        )

    if conditions:
        base_stmt = base_stmt.where(*conditions)
        count_stmt = count_stmt.where(*conditions)

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    rows = db.scalars(
        base_stmt.order_by(DisasterIncident.event_date.desc(), DisasterIncident.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()

    return PaginatedIncidentsResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=[_incident_to_summary(row) for row in rows],
    )


def get_incident_detail(db: Session, incident_id: int) -> IncidentDetailResponse | None:
    """Retrieve a single incident with full loss metrics and district station readings."""
    inc = db.scalar(
        select(DisasterIncident)
        .options(
            joinedload(DisasterIncident.district),
            joinedload(DisasterIncident.municipality),
            joinedload(DisasterIncident.source_ref),
        )
        .where(DisasterIncident.id == incident_id)
    )
    if inc is None:
        return None

    stations = db.scalars(
        select(EnvironmentalMeasurement)
        .where(EnvironmentalMeasurement.district_id == inc.district_id)
        .order_by(EnvironmentalMeasurement.measurement_type, EnvironmentalMeasurement.station_name)
        .limit(15)
    ).all()

    summary = _incident_to_summary(inc)
    return IncidentDetailResponse(
        **summary.model_dump(),
        bipad_incident_id=inc.bipad_incident_id,
        hazard_id=inc.hazard_id,
        incident_timestamp=inc.incident_timestamp,
        reported_at=inc.reported_at,
        cause=inc.cause,
        estimated_loss_npr=inc.estimated_loss_npr,
        historical_event_count=inc.historical_event_count,
        nearest_rain_station_id=inc.nearest_rain_station_id,
        nearest_rain_station_km=inc.nearest_rain_station_km,
        source_name=inc.source_ref.name if inc.source_ref else None,
        district_stations=[_station_to_summary(st) for st in stations],
    )


def get_overview_statistics(db: Session) -> OverviewStatisticsResponse:
    """Compute real overview KPIs directly from database records."""
    agg_row = db.execute(
        select(
            func.count(DisasterIncident.id),
            func.sum(case((DisasterIncident.disaster_type == "Flood", 1), else_=0)),
            func.sum(case((DisasterIncident.disaster_type == "Landslide", 1), else_=0)),
            func.sum(case((DisasterIncident.disaster_type == "Heavy Rainfall", 1), else_=0)),
            func.count(func.distinct(DisasterIncident.district_id)),
            func.count(func.distinct(DisasterIncident.municipality_id)),
            func.sum(DisasterIncident.deaths),
            func.sum(DisasterIncident.missing),
            func.sum(DisasterIncident.injured),
            func.sum(DisasterIncident.affected_families),
            func.sum(DisasterIncident.houses_destroyed),
            func.min(DisasterIncident.event_date),
            func.max(DisasterIncident.event_date),
        )
    ).one()

    total_districts = int(db.scalar(select(func.count(District.id))) or 0)
    st_row = db.execute(
        select(
            func.count(EnvironmentalMeasurement.id),
            func.sum(case((EnvironmentalMeasurement.measurement_type == "rain_station", 1), else_=0)),
            func.sum(case((EnvironmentalMeasurement.measurement_type == "river_station", 1), else_=0)),
        )
    ).one()

    recent_rows = db.scalars(
        select(DisasterIncident)
        .options(
            joinedload(DisasterIncident.district),
            joinedload(DisasterIncident.municipality),
        )
        .order_by(DisasterIncident.event_date.desc(), DisasterIncident.id.desc())
        .limit(8)
    ).all()

    return OverviewStatisticsResponse(
        total_incidents=int(agg_row[0] or 0),
        flood_incidents=int(agg_row[1] or 0),
        landslide_incidents=int(agg_row[2] or 0),
        heavy_rainfall_incidents=int(agg_row[3] or 0),
        district_coverage=int(agg_row[4] or 0),
        total_districts=total_districts,
        municipality_coverage=int(agg_row[5] or 0),
        total_stations=int(st_row[0] or 0),
        rain_station_count=int(st_row[1] or 0),
        river_station_count=int(st_row[2] or 0),
        total_deaths=int(agg_row[6] or 0),
        total_missing=int(agg_row[7] or 0),
        total_injured=int(agg_row[8] or 0),
        total_affected_families=int(agg_row[9] or 0),
        total_houses_destroyed=int(agg_row[10] or 0),
        date_min=agg_row[11],
        date_max=agg_row[12],
        recent_incidents=[_incident_to_summary(row) for row in recent_rows],
    )


def get_district_statistics(
    db: Session,
    disaster_type: str | None = None,
    year: int | None = None,
) -> list[DistrictStatItem]:
    """Return district-level incident and loss aggregations ordered by total incidents."""
    join_conditions = [DisasterIncident.district_id == District.id]
    if disaster_type:
        join_conditions.append(DisasterIncident.disaster_type == disaster_type)
    if year is not None:
        join_conditions.append(extract("year", DisasterIncident.event_date) == year)

    stmt = (
        select(
            District.id,
            District.name_en,
            District.province_name,
            District.centroid_lat,
            District.centroid_lon,
            func.count(DisasterIncident.id).label("total_incidents"),
            func.coalesce(func.sum(case((DisasterIncident.disaster_type == "Flood", 1), else_=0)), 0),
            func.coalesce(func.sum(case((DisasterIncident.disaster_type == "Landslide", 1), else_=0)), 0),
            func.coalesce(func.sum(case((DisasterIncident.disaster_type == "Heavy Rainfall", 1), else_=0)), 0),
            func.coalesce(func.sum(DisasterIncident.deaths), 0),
            func.coalesce(func.sum(DisasterIncident.affected_families), 0),
            func.coalesce(func.sum(DisasterIncident.houses_destroyed), 0),
        )
        .outerjoin(DisasterIncident, and_(*join_conditions))
        .group_by(District.id)
        .order_by(func.count(DisasterIncident.id).desc(), District.name_en.asc())
    )

    rows = db.execute(stmt).all()
    return [
        DistrictStatItem(
            district_id=r[0],
            district_name=r[1],
            province_name=r[2],
            centroid_lat=r[3],
            centroid_lon=r[4],
            total_incidents=int(r[5] or 0),
            flood_count=int(r[6] or 0),
            landslide_count=int(r[7] or 0),
            heavy_rainfall_count=int(r[8] or 0),
            total_deaths=int(r[9] or 0),
            total_affected_families=int(r[10] or 0),
            total_houses_destroyed=int(r[11] or 0),
        )
        for r in rows
    ]


def get_trends(
    db: Session,
    granularity: Literal["yearly", "monthly"] = "yearly",
    district_id: int | None = None,
    start_year: int | None = None,
    end_year: int | None = None,
) -> TrendsResponse:
    """Aggregate incident trends by year or calendar month across hazard types."""
    year_col = extract("year", DisasterIncident.event_date)
    month_col = extract("month", DisasterIncident.event_date)

    conditions = []
    if district_id is not None:
        conditions.append(DisasterIncident.district_id == district_id)
    if start_year is not None:
        conditions.append(year_col >= start_year)
    if end_year is not None:
        conditions.append(year_col <= end_year)

    if granularity == "yearly":
        stmt = (
            select(
                year_col.label("yr"),
                DisasterIncident.disaster_type,
                func.count(DisasterIncident.id),
            )
            .where(*conditions)
            .group_by(year_col, DisasterIncident.disaster_type)
            .order_by(year_col)
        )
        raw_rows = db.execute(stmt).all()
        buckets: dict[str, dict[str, int]] = {}
        for yr, dtype, cnt in raw_rows:
            key = str(int(yr))
            b = buckets.setdefault(key, {"flood": 0, "landslide": 0, "heavy_rainfall": 0, "total": 0})
            if dtype == "Flood":
                b["flood"] += int(cnt)
            elif dtype == "Landslide":
                b["landslide"] += int(cnt)
            elif dtype == "Heavy Rainfall":
                b["heavy_rainfall"] += int(cnt)
            b["total"] += int(cnt)
        series = [TrendPoint(period=k, **v) for k, v in sorted(buckets.items(), key=lambda item: int(item[0]))]
    else:
        stmt = (
            select(
                month_col.label("mo"),
                DisasterIncident.disaster_type,
                func.count(DisasterIncident.id),
            )
            .where(*conditions)
            .group_by(month_col, DisasterIncident.disaster_type)
            .order_by(month_col)
        )
        raw_rows = db.execute(stmt).all()
        buckets_m: dict[int, dict[str, int]] = {
            m: {"flood": 0, "landslide": 0, "heavy_rainfall": 0, "total": 0}
            for m in range(1, 13)
        }
        for mo, dtype, cnt in raw_rows:
            b = buckets_m[int(mo)]
            if dtype == "Flood":
                b["flood"] += int(cnt)
            elif dtype == "Landslide":
                b["landslide"] += int(cnt)
            elif dtype == "Heavy Rainfall":
                b["heavy_rainfall"] += int(cnt)
            b["total"] += int(cnt)
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        series = [TrendPoint(period=month_names[m - 1], **buckets_m[m]) for m in range(1, 13)]

    return TrendsResponse(granularity=granularity, district_id=district_id, series=series)


def get_locations(
    db: Session,
    district_id: int | None = None,
    include_stations: bool = True,
) -> LocationsResponse:
    """Return Nepal districts, municipalities, and optionally monitoring stations."""
    districts = db.scalars(select(District).order_by(District.name_en.asc())).all()

    muni_stmt = select(Municipality).order_by(Municipality.name_en.asc())
    if district_id is not None:
        muni_stmt = muni_stmt.where(Municipality.district_id == district_id)
    municipalities = db.scalars(muni_stmt).all()

    stations: list[EnvironmentalMeasurement] = []
    if include_stations:
        st_stmt = select(EnvironmentalMeasurement).order_by(EnvironmentalMeasurement.station_name.asc())
        if district_id is not None:
            st_stmt = st_stmt.where(EnvironmentalMeasurement.district_id == district_id)
        stations = db.scalars(st_stmt).all()

    return LocationsResponse(
        districts=[
            DistrictOption(
                id=d.id,
                code=d.code,
                name_en=d.name_en,
                name_ne=d.name_ne,
                province_id=d.province_id,
                province_name=d.province_name,
                centroid_lat=d.centroid_lat,
                centroid_lon=d.centroid_lon,
            )
            for d in districts
        ],
        municipalities=[
            MunicipalityOption(
                id=m.id,
                district_id=m.district_id,
                code=m.code,
                name_en=m.name_en,
                municipality_type=m.municipality_type,
                centroid_lat=m.centroid_lat,
                centroid_lon=m.centroid_lon,
            )
            for m in municipalities
        ],
        stations=[_station_to_summary(s) for s in stations],
    )


def get_data_sources(db: Session) -> list[DataSource]:
    """Return all registered dataset provenance entries."""
    return db.scalars(select(DataSource).order_by(DataSource.id.asc())).all()
