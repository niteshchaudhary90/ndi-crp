"""Pydantic v2 request and response schemas for NDI-CRP REST API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: str
    database: str
    model_loaded: bool
    model_version: str
    timestamp_utc: datetime


class IncidentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_disaster_id: str
    disaster_type: str
    title: str
    district_id: int
    district_name: str
    province_name: str | None = None
    municipality_id: int | None = None
    municipality_name: str | None = None
    event_date: date
    latitude: float | None = None
    longitude: float | None = None
    verified: bool
    deaths: int
    missing: int
    injured: int
    affected_families: int
    houses_destroyed: int
    severity_tier: str | None = None


class PaginatedIncidentsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[IncidentSummary]


class StationReadingSummary(BaseModel):
    station_external_id: str
    station_name: str
    measurement_type: str
    basin: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    elevation_m: float | None = None
    measured_at: datetime | None = None
    rainfall_1h_mm: float | None = None
    rainfall_24h_mm: float | None = None
    river_water_level_m: float | None = None
    river_warning_level_m: float | None = None
    river_danger_level_m: float | None = None
    station_status: str | None = None


class IncidentDetailResponse(IncidentSummary):
    bipad_incident_id: int | None = None
    hazard_id: int | None = None
    incident_timestamp: datetime | None = None
    reported_at: datetime | None = None
    cause: str | None = None
    estimated_loss_npr: int | None = None
    historical_event_count: int
    nearest_rain_station_id: str | None = None
    nearest_rain_station_km: float | None = None
    source_name: str | None = None
    district_stations: list[StationReadingSummary] = Field(default_factory=list)


class OverviewStatisticsResponse(BaseModel):
    total_incidents: int
    flood_incidents: int
    landslide_incidents: int
    heavy_rainfall_incidents: int
    district_coverage: int
    total_districts: int
    municipality_coverage: int
    total_stations: int
    rain_station_count: int
    river_station_count: int
    total_deaths: int
    total_missing: int
    total_injured: int
    total_affected_families: int
    total_houses_destroyed: int
    date_min: date | None = None
    date_max: date | None = None
    recent_incidents: list[IncidentSummary]


class DistrictStatItem(BaseModel):
    district_id: int
    district_name: str
    province_name: str | None = None
    centroid_lat: float | None = None
    centroid_lon: float | None = None
    total_incidents: int
    flood_count: int
    landslide_count: int
    heavy_rainfall_count: int
    total_deaths: int
    total_affected_families: int
    total_houses_destroyed: int


class TrendPoint(BaseModel):
    period: str
    flood: int = 0
    landslide: int = 0
    heavy_rainfall: int = 0
    total: int = 0


class TrendsResponse(BaseModel):
    granularity: Literal["yearly", "monthly"]
    district_id: int | None = None
    series: list[TrendPoint]


class DistrictOption(BaseModel):
    id: int
    code: str
    name_en: str
    name_ne: str | None = None
    province_id: int | None = None
    province_name: str | None = None
    centroid_lat: float | None = None
    centroid_lon: float | None = None


class MunicipalityOption(BaseModel):
    id: int
    district_id: int
    code: str
    name_en: str
    municipality_type: str | None = None
    centroid_lat: float | None = None
    centroid_lon: float | None = None


class LocationsResponse(BaseModel):
    districts: list[DistrictOption]
    municipalities: list[MunicipalityOption]
    stations: list[StationReadingSummary]


class PredictionRequest(BaseModel):
    district_id: int = Field(..., ge=1, description="Nepal district ID (1..77)")
    municipality_id: int | None = Field(default=None, ge=1)
    month: int = Field(..., ge=1, le=12, description="Target calendar month (1=Jan .. 12=Dec)")
    rainfall_24h_mm: float | None = Field(default=None, ge=0.0, le=2000.0)
    river_water_level_m: float | None = Field(default=None, ge=0.0, le=500.0)
    river_warning_level_m: float | None = Field(default=None, ge=0.0, le=500.0)
    river_danger_level_m: float | None = Field(default=None, ge=0.0, le=500.0)
    use_latest_station_if_omitted: bool = Field(default=True)


class ContributingFactor(BaseModel):
    feature: str
    label: str
    value: str | float | None = None
    baseline_median: str | float | None = None
    probability_impact: float
    direction: str


class StationIndicatorOutput(BaseModel):
    rule_based_status: str
    notes: list[str]
    methodology: str
    station_context_used: dict[str, Any] = Field(default_factory=dict)


class PredictionResponse(BaseModel):
    prediction_id: int
    district_id: int
    district_name: str
    province_name: str | None = None
    month: int
    model_name: str
    model_version: str
    predicted_tier: str
    class_probabilities: dict[str, float]
    top_contributing_factors: list[ContributingFactor]
    input_features: dict[str, Any]
    station_indicator: StationIndicatorOutput
    limitations: list[str]
    disclaimer: str
    created_at: datetime


class DataSourceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_code: str
    name: str
    organization: str
    base_url: str
    license_info: str | None = None
    coverage_notes: str | None = None
    last_retrieved_at: datetime | None = None
    record_count: int


class LiveAlertItem(BaseModel):
    alert_id: str
    alert_source: str
    severity: Literal["DANGER", "WARNING", "INFO"]
    title: str
    hazard_type: str
    district_id: int | None = None
    district_name: str | None = None
    basin: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    water_level_m: float | None = None
    warning_level_m: float | None = None
    danger_level_m: float | None = None
    rainfall_24h_mm: float | None = None
    started_at: str | None = None
    expires_at: str | None = None
    verified: bool = True
    description: str | None = None


class LiveAlertsResponse(BaseModel):
    fetched_at_utc: datetime
    is_live_feed: bool
    source_attribution: str
    official_notice: str
    total_alerts: int
    danger_count: int
    warning_count: int
    items: list[LiveAlertItem]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class AssistantChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    history: list[ChatTurn] = Field(default_factory=list, max_length=10)
    district_id: int | None = Field(default=None, ge=1)


class AssistantChatResponse(BaseModel):
    reply: str
    provider_used: str
    model_name: str
    grounded_districts: list[str] = Field(default_factory=list)
    live_danger_alerts_count: int = 0
    setup_hint: str | None = None
    disclaimer: str

