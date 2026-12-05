"""Initial normalized database schema for NDI-CRP.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-05
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "data_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("organization", sa.String(length=200), nullable=False),
        sa.Column("base_url", sa.String(length=500), nullable=False),
        sa.Column("license_info", sa.Text(), nullable=True),
        sa.Column("coverage_notes", sa.Text(), nullable=True),
        sa.Column("last_retrieved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_data_sources_source_code"), "data_sources", ["source_code"], unique=True)

    op.create_table(
        "districts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bipad_id", sa.Integer(), nullable=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_ne", sa.String(length=120), nullable=True),
        sa.Column("province_id", sa.Integer(), nullable=True),
        sa.Column("province_name", sa.String(length=120), nullable=True),
        sa.Column("centroid_lat", sa.Float(), nullable=True),
        sa.Column("centroid_lon", sa.Float(), nullable=True),
        sa.Column("bbox_json", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bipad_id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(op.f("ix_districts_name_en"), "districts", ["name_en"], unique=False)
    op.create_index(op.f("ix_districts_province_id"), "districts", ["province_id"], unique=False)

    op.create_table(
        "municipalities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bipad_id", sa.Integer(), nullable=True),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=120), nullable=False),
        sa.Column("name_en", sa.String(length=160), nullable=False),
        sa.Column("name_ne", sa.String(length=160), nullable=True),
        sa.Column("municipality_type", sa.String(length=80), nullable=True),
        sa.Column("centroid_lat", sa.Float(), nullable=True),
        sa.Column("centroid_lon", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bipad_id"),
        sa.UniqueConstraint("code"),
    )
    op.create_index(op.f("ix_municipalities_district_id"), "municipalities", ["district_id"], unique=False)
    op.create_index(op.f("ix_municipalities_name_en"), "municipalities", ["name_en"], unique=False)

    op.create_table(
        "disaster_incidents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("external_disaster_id", sa.String(length=64), nullable=False),
        sa.Column("bipad_incident_id", sa.Integer(), nullable=True),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("municipality_id", sa.Integer(), nullable=True),
        sa.Column("hazard_id", sa.Integer(), nullable=True),
        sa.Column("disaster_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=320), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("incident_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("verified", sa.Boolean(), nullable=False),
        sa.Column("cause", sa.Text(), nullable=True),
        sa.Column("deaths", sa.Integer(), nullable=False),
        sa.Column("missing", sa.Integer(), nullable=False),
        sa.Column("injured", sa.Integer(), nullable=False),
        sa.Column("affected_families", sa.Integer(), nullable=False),
        sa.Column("houses_destroyed", sa.Integer(), nullable=False),
        sa.Column("estimated_loss_npr", sa.BigInteger(), nullable=True),
        sa.Column("historical_event_count", sa.Integer(), nullable=False),
        sa.Column("nearest_rain_station_id", sa.String(length=64), nullable=True),
        sa.Column("nearest_rain_station_km", sa.Float(), nullable=True),
        sa.Column("severity_tier", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"]),
        sa.ForeignKeyConstraint(["municipality_id"], ["municipalities.id"]),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_incidents_district_date", "disaster_incidents", ["district_id", "event_date"], unique=False)
    op.create_index("ix_incidents_type_date", "disaster_incidents", ["disaster_type", "event_date"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_disaster_type"), "disaster_incidents", ["disaster_type"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_district_id"), "disaster_incidents", ["district_id"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_event_date"), "disaster_incidents", ["event_date"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_external_disaster_id"), "disaster_incidents", ["external_disaster_id"], unique=True)
    op.create_index(op.f("ix_disaster_incidents_hazard_id"), "disaster_incidents", ["hazard_id"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_latitude"), "disaster_incidents", ["latitude"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_longitude"), "disaster_incidents", ["longitude"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_municipality_id"), "disaster_incidents", ["municipality_id"], unique=False)
    op.create_index(op.f("ix_disaster_incidents_source_id"), "disaster_incidents", ["source_id"], unique=False)

    op.create_table(
        "environmental_measurements",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("measurement_uid", sa.String(length=160), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=True),
        sa.Column("municipality_id", sa.Integer(), nullable=True),
        sa.Column("station_external_id", sa.String(length=64), nullable=False),
        sa.Column("station_name", sa.String(length=200), nullable=False),
        sa.Column("measurement_type", sa.String(length=32), nullable=False),
        sa.Column("basin", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("elevation_m", sa.Float(), nullable=True),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rainfall_1h_mm", sa.Float(), nullable=True),
        sa.Column("rainfall_24h_mm", sa.Float(), nullable=True),
        sa.Column("river_water_level_m", sa.Float(), nullable=True),
        sa.Column("river_warning_level_m", sa.Float(), nullable=True),
        sa.Column("river_danger_level_m", sa.Float(), nullable=True),
        sa.Column("temperature_min_c", sa.Float(), nullable=True),
        sa.Column("temperature_max_c", sa.Float(), nullable=True),
        sa.Column("humidity_pct", sa.Float(), nullable=True),
        sa.Column("station_status", sa.String(length=120), nullable=True),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"]),
        sa.ForeignKeyConstraint(["municipality_id"], ["municipalities.id"]),
        sa.ForeignKeyConstraint(["source_id"], ["data_sources.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_env_type_measured", "environmental_measurements", ["measurement_type", "measured_at"], unique=False)
    op.create_index(op.f("ix_environmental_measurements_district_id"), "environmental_measurements", ["district_id"], unique=False)
    op.create_index(op.f("ix_environmental_measurements_measured_at"), "environmental_measurements", ["measured_at"], unique=False)
    op.create_index(op.f("ix_environmental_measurements_measurement_type"), "environmental_measurements", ["measurement_type"], unique=False)
    op.create_index(op.f("ix_environmental_measurements_measurement_uid"), "environmental_measurements", ["measurement_uid"], unique=True)
    op.create_index(op.f("ix_environmental_measurements_source_id"), "environmental_measurements", ["source_id"], unique=False)
    op.create_index(op.f("ix_environmental_measurements_station_external_id"), "environmental_measurements", ["station_external_id"], unique=False)

    op.create_table(
        "model_predictions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=True),
        sa.Column("municipality_id", sa.Integer(), nullable=True),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("input_payload_json", sa.Text(), nullable=False),
        sa.Column("predicted_class", sa.String(length=64), nullable=False),
        sa.Column("class_probabilities_json", sa.Text(), nullable=False),
        sa.Column("top_factors_json", sa.Text(), nullable=False),
        sa.Column("disclaimer", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"]),
        sa.ForeignKeyConstraint(["municipality_id"], ["municipalities.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_model_predictions_created_at"), "model_predictions", ["created_at"], unique=False)
    op.create_index(op.f("ix_model_predictions_district_id"), "model_predictions", ["district_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_model_predictions_district_id"), table_name="model_predictions")
    op.drop_index(op.f("ix_model_predictions_created_at"), table_name="model_predictions")
    op.drop_table("model_predictions")

    op.drop_index(op.f("ix_environmental_measurements_station_external_id"), table_name="environmental_measurements")
    op.drop_index(op.f("ix_environmental_measurements_source_id"), table_name="environmental_measurements")
    op.drop_index(op.f("ix_environmental_measurements_measurement_uid"), table_name="environmental_measurements")
    op.drop_index(op.f("ix_environmental_measurements_measurement_type"), table_name="environmental_measurements")
    op.drop_index(op.f("ix_environmental_measurements_measured_at"), table_name="environmental_measurements")
    op.drop_index(op.f("ix_environmental_measurements_district_id"), table_name="environmental_measurements")
    op.drop_index("ix_env_type_measured", table_name="environmental_measurements")
    op.drop_table("environmental_measurements")

    op.drop_index(op.f("ix_disaster_incidents_source_id"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_municipality_id"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_longitude"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_latitude"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_hazard_id"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_external_disaster_id"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_event_date"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_district_id"), table_name="disaster_incidents")
    op.drop_index(op.f("ix_disaster_incidents_disaster_type"), table_name="disaster_incidents")
    op.drop_index("ix_incidents_type_date", table_name="disaster_incidents")
    op.drop_index("ix_incidents_district_date", table_name="disaster_incidents")
    op.drop_table("disaster_incidents")

    op.drop_index(op.f("ix_municipalities_name_en"), table_name="municipalities")
    op.drop_index(op.f("ix_municipalities_district_id"), table_name="municipalities")
    op.drop_table("municipalities")

    op.drop_index(op.f("ix_districts_province_id"), table_name="districts")
    op.drop_index(op.f("ix_districts_name_en"), table_name="districts")
    op.drop_table("districts")

    op.drop_index(op.f("ix_data_sources_source_code"), table_name="data_sources")
    op.drop_table("data_sources")
