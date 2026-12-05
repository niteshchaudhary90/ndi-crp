"""Automated tests for Alembic migrations, ORM schema constraints, and idempotent seeding."""

import json
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
import pandas as pd
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT, Settings
from app.db.models import (
    DataSource,
    DisasterIncident,
    District,
    EnvironmentalMeasurement,
    Municipality,
)
from app.db.seed import seed_database
from app.db.session import create_db_engine


def test_alembic_upgrade_downgrade_and_idempotent_seed(tmp_path: Path, monkeypatch) -> None:
    """Verify Alembic migrations create/drop all 6 tables cleanly and seed_database is idempotent."""
    db_file = tmp_path / "test_ndicrp.db"
    test_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_url)

    alembic_cfg = Config(str(PROJECT_ROOT / "backend" / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(PROJECT_ROOT / "backend" / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_url)

    # Upgrade -> Downgrade -> Upgrade cycle verifies full schema lifecycle
    command.upgrade(alembic_cfg, "head")
    engine = create_db_engine(test_url)
    tables = set(inspect(engine).get_table_names())
    expected_tables = {
        "data_sources",
        "districts",
        "municipalities",
        "disaster_incidents",
        "environmental_measurements",
        "model_predictions",
        "alembic_version",
    }
    assert expected_tables.issubset(tables)

    command.downgrade(alembic_cfg, "base")
    engine.dispose()

    engine = create_db_engine(test_url)
    tables_after_downgrade = set(inspect(engine).get_table_names())
    assert "disaster_incidents" not in tables_after_downgrade

    command.upgrade(alembic_cfg, "head")
    engine.dispose()

    engine = create_db_engine(test_url)

    # Prepare compact subset CSV fixture in tmp_path
    proc = tmp_path / "processed"
    raw = tmp_path / "raw"
    proc.mkdir()
    raw.mkdir()

    pd.DataFrame(
        [{"district_id": 27, "bipad_id": 27, "code": "kathmandu", "name_en": "Kathmandu", "name_ne": "काठमाडौं", "province_id": 3, "province_name": "Bagmati", "centroid_lat": 27.71, "centroid_lon": 85.32, "bbox_json": "[85.1,27.5,85.5,27.8]"}]
    ).to_csv(proc / "districts.csv", index=False)

    pd.DataFrame(
        [{"municipality_id": 301, "bipad_id": 301, "district_id": 27, "code": "ktm", "name_en": "Kathmandu", "name_ne": "काठमाडौं", "municipality_type": "Metropolitan City", "centroid_lat": 27.71, "centroid_lon": 85.32}]
    ).to_csv(proc / "municipalities.csv", index=False)

    pd.DataFrame(
        [
            {
                "disaster_id": "bipad-101",
                "bipad_incident_id": 101,
                "hazard_id": 11,
                "disaster_type": "Flood",
                "title": "Test Flood",
                "district_id": 27,
                "municipality_id": 301,
                "latitude": 27.71,
                "longitude": 85.32,
                "event_date": "2024-07-15",
                "incident_timestamp": "2024-07-15T00:00:00+05:45",
                "reported_at": "2024-07-15T06:00:00+05:45",
                "verified": True,
                "cause": None,
                "deaths": 1,
                "missing": 0,
                "injured": 2,
                "affected_families": 10,
                "houses_destroyed": 1,
                "estimated_loss_npr": None,
                "historical_event_count": 0,
                "nearest_rain_station_id": "rain-1",
                "nearest_rain_station_km": 1.5,
            }
        ]
    ).to_csv(proc / "incidents_cleaned.csv", index=False)

    pd.DataFrame(
        [
            {
                "station_external_id": "rain-1",
                "measurement_type": "rain_station",
                "station_name": "Kathmandu Airport",
                "basin": "Bagmati",
                "district_id": 27,
                "municipality_id": 301,
                "latitude": 27.7,
                "longitude": 85.36,
                "elevation_m": 1337.0,
                "measured_at": "2026-12-05T05:00:00Z",
                "rainfall_1h_mm": 0.0,
                "rainfall_24h_mm": 12.4,
                "river_water_level_m": None,
                "river_warning_level_m": None,
                "river_danger_level_m": None,
                "temperature_min_c": None,
                "temperature_max_c": None,
                "humidity_pct": None,
                "station_status": "NORMAL",
            }
        ]
    ).to_csv(proc / "environmental_stations.csv", index=False)

    (raw / "bipad_retrieval_manifest.json").write_text(
        json.dumps({"retrieved_at_utc": "2026-12-05T06:43:51+00:00"}),
        encoding="utf-8",
    )

    with Session(engine) as session:
        first_run = seed_database(session, processed_dir=proc, raw_dir=raw)
        assert first_run["districts_inserted"] == 1
        assert first_run["municipalities_inserted"] == 1
        assert first_run["incidents_inserted"] == 1
        assert first_run["stations_inserted"] == 1

        # Re-running seed must insert 0 duplicates
        second_run = seed_database(session, processed_dir=proc, raw_dir=raw)
        assert second_run["districts_inserted"] == 0
        assert second_run["municipalities_inserted"] == 0
        assert second_run["incidents_inserted"] == 0
        assert second_run["stations_inserted"] == 0

        inc = session.scalar(select(DisasterIncident))
        assert inc is not None
        assert inc.severity_tier == "High"
        assert inc.district.name_en == "Kathmandu"
        assert inc.municipality is not None and inc.municipality.name_en == "Kathmandu"
        assert session.scalar(select(func.count(DataSource.id))) == 4
        assert session.scalar(select(func.count(District.id))) == 1
        assert session.scalar(select(func.count(Municipality.id))) == 1
        assert session.scalar(select(func.count(EnvironmentalMeasurement.id))) == 1

    engine.dispose()


def test_effective_database_url_encodes_special_chars(monkeypatch) -> None:
    """Verify passwords containing `@` are safely URL-encoded by effective_database_url."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = Settings(
        _env_file=None,
        POSTGRES_USER="ndicrp_user",
        POSTGRES_PASSWORD="Pass@12345",
        POSTGRES_HOST="localhost",
        POSTGRES_PORT=5432,
        POSTGRES_DB="ndicrp_db",
    )
    assert settings.effective_database_url == "postgresql+psycopg2://ndicrp_user:Pass%4012345@localhost:5432/ndicrp_db"

