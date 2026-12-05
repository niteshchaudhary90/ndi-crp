"""Normalized SQLAlchemy 2.0 ORM models for NDI-CRP PostgreSQL database."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class DataSource(Base):
    """Provenance metadata for external datasets and API feeds."""

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    license_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    coverage_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    incidents: Mapped[list["DisasterIncident"]] = relationship(back_populates="source_ref")
    measurements: Mapped[list["EnvironmentalMeasurement"]] = relationship(back_populates="source_ref")


class District(Base):
    """Nepal administrative districts (77 districts)."""

    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bipad_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    name_ne: Mapped[str | None] = mapped_column(String(120), nullable=True)
    province_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    province_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    centroid_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    municipalities: Mapped[list["Municipality"]] = relationship(back_populates="district")
    incidents: Mapped[list["DisasterIncident"]] = relationship(back_populates="district")
    measurements: Mapped[list["EnvironmentalMeasurement"]] = relationship(back_populates="district")
    predictions: Mapped[list["ModelPrediction"]] = relationship(back_populates="district")


class Municipality(Base):
    """Nepal local administrative units (municipalities / rural municipalities)."""

    __tablename__ = "municipalities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bipad_id: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id", ondelete="CASCADE"), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(160), index=True, nullable=False)
    name_ne: Mapped[str | None] = mapped_column(String(160), nullable=True)
    municipality_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    centroid_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    centroid_lon: Mapped[float | None] = mapped_column(Float, nullable=True)

    district: Mapped["District"] = relationship(back_populates="municipalities")
    incidents: Mapped[list["DisasterIncident"]] = relationship(back_populates="municipality")
    measurements: Mapped[list["EnvironmentalMeasurement"]] = relationship(back_populates="municipality")


class DisasterIncident(Base):
    """Cleaned historical disaster incident records."""

    __tablename__ = "disaster_incidents"
    __table_args__ = (
        Index("ix_incidents_type_date", "disaster_type", "event_date"),
        Index("ix_incidents_district_date", "district_id", "event_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_disaster_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    bipad_incident_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), index=True, nullable=False)
    district_id: Mapped[int] = mapped_column(ForeignKey("districts.id"), index=True, nullable=False)
    municipality_id: Mapped[int | None] = mapped_column(ForeignKey("municipalities.id"), index=True, nullable=True)
    hazard_id: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    disaster_type: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(320), nullable=False)
    event_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    incident_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, index=True, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, index=True, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    deaths: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    missing: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    injured: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    affected_families: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    houses_destroyed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_loss_npr: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    historical_event_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    nearest_rain_station_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nearest_rain_station_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    severity_tier: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    source_ref: Mapped["DataSource"] = relationship(back_populates="incidents")
    district: Mapped["District"] = relationship(back_populates="incidents")
    municipality: Mapped[Municipality | None] = relationship(back_populates="incidents")


class EnvironmentalMeasurement(Base):
    """Hydro-meteorological station measurements (rain, river, weather snapshots)."""

    __tablename__ = "environmental_measurements"
    __table_args__ = (
        Index("ix_env_type_measured", "measurement_type", "measured_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    measurement_uid: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), index=True, nullable=False)
    district_id: Mapped[int | None] = mapped_column(ForeignKey("districts.id"), index=True, nullable=True)
    municipality_id: Mapped[int | None] = mapped_column(ForeignKey("municipalities.id"), nullable=True)
    station_external_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    station_name: Mapped[str] = mapped_column(String(200), nullable=False)
    measurement_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    basin: Mapped[str | None] = mapped_column(String(120), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    elevation_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    measured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    rainfall_1h_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_24h_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    river_water_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    river_warning_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    river_danger_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_min_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_max_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    station_status: Mapped[str | None] = mapped_column(String(120), nullable=True)

    source_ref: Mapped["DataSource"] = relationship(back_populates="measurements")
    district: Mapped[District | None] = relationship(back_populates="measurements")
    municipality: Mapped[Municipality | None] = relationship(back_populates="measurements")


class ModelPrediction(Base):
    """Audit log of experimental ML risk classification requests and responses."""

    __tablename__ = "model_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int | None] = mapped_column(ForeignKey("districts.id"), index=True, nullable=True)
    municipality_id: Mapped[int | None] = mapped_column(ForeignKey("municipalities.id"), nullable=True)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    input_payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    predicted_class: Mapped[str] = mapped_column(String(64), nullable=False)
    class_probabilities_json: Mapped[str] = mapped_column(Text, nullable=False)
    top_factors_json: Mapped[str] = mapped_column(Text, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)

    district: Mapped[District | None] = relationship(back_populates="predictions")
