"""Automated FastAPI TestClient suite covering all NDI-CRP endpoints and validation."""

from datetime import date
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pandas as pd
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import PROJECT_ROOT
from app.db.models import ModelPrediction
from app.db.seed import seed_database
from app.db.session import create_db_engine, get_db
from app.main import app


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch):
    """Create isolated migrated and seeded test database + FastAPI TestClient."""
    db_file = tmp_path / "api_test.db"
    test_url = f"sqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_url)

    alembic_cfg = Config(str(PROJECT_ROOT / "backend" / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(PROJECT_ROOT / "backend" / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", test_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(test_url)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)

    proc = tmp_path / "processed"
    raw = tmp_path / "raw"
    proc.mkdir()
    raw.mkdir()

    pd.DataFrame(
        [
            {"district_id": 40, "bipad_id": 40, "code": "arghakhanchi", "name_en": "Arghakhanchi", "name_ne": "अर्घाखाँची", "province_id": 5, "province_name": "Lumbini", "centroid_lat": 27.90, "centroid_lon": 83.07, "bbox_json": None},
            {"district_id": 27, "bipad_id": 27, "code": "kathmandu", "name_en": "Kathmandu", "name_ne": "काठमाडौं", "province_id": 3, "province_name": "Bagmati", "centroid_lat": 27.71, "centroid_lon": 85.32, "bbox_json": None},
        ]
    ).to_csv(proc / "districts.csv", index=False)

    pd.DataFrame(
        [
            {"municipality_id": 510, "bipad_id": 510, "district_id": 40, "code": "sandhikharka", "name_en": "Sandhikharka", "name_ne": None, "municipality_type": "Municipality", "centroid_lat": 27.97, "centroid_lon": 83.13},
        ]
    ).to_csv(proc / "municipalities.csv", index=False)

    pd.DataFrame(
        [
            {
                "disaster_id": "bipad-1",
                "bipad_incident_id": 1,
                "hazard_id": 17,
                "disaster_type": "Landslide",
                "title": "Landslide at Sandhikharka",
                "district_id": 40,
                "municipality_id": 510,
                "latitude": 27.97,
                "longitude": 83.13,
                "event_date": "2024-07-12",
                "incident_timestamp": "2024-07-12T00:00:00+05:45",
                "reported_at": "2024-07-12T08:00:00+05:45",
                "verified": True,
                "cause": None,
                "deaths": 2,
                "missing": 0,
                "injured": 1,
                "affected_families": 6,
                "houses_destroyed": 2,
                "estimated_loss_npr": 500000,
                "historical_event_count": 0,
                "nearest_rain_station_id": "rain-40",
                "nearest_rain_station_km": 3.2,
            },
            {
                "disaster_id": "bipad-2",
                "bipad_incident_id": 2,
                "hazard_id": 11,
                "disaster_type": "Flood",
                "title": "Flood in Kathmandu Valley",
                "district_id": 27,
                "municipality_id": None,
                "latitude": 27.71,
                "longitude": 85.32,
                "event_date": "2025-08-03",
                "incident_timestamp": "2025-08-03T00:00:00+05:45",
                "reported_at": "2025-08-03T10:00:00+05:45",
                "verified": True,
                "cause": None,
                "deaths": 0,
                "missing": 0,
                "injured": 0,
                "affected_families": 2,
                "houses_destroyed": 0,
                "estimated_loss_npr": None,
                "historical_event_count": 0,
                "nearest_rain_station_id": None,
                "nearest_rain_station_km": None,
            },
        ]
    ).to_csv(proc / "incidents_cleaned.csv", index=False)

    pd.DataFrame(
        [
            {
                "station_external_id": "rain-40",
                "measurement_type": "rain_station",
                "station_name": "Khanchikot",
                "basin": "West Rapti",
                "district_id": 40,
                "municipality_id": 510,
                "latitude": 27.93,
                "longitude": 83.15,
                "elevation_m": 1760.0,
                "measured_at": "2026-12-05T05:00:00Z",
                "rainfall_1h_mm": 4.2,
                "rainfall_24h_mm": 82.0,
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

    with TestingSession() as s:
        seed_database(s, processed_dir=proc, raw_dir=raw)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSession
    app.dependency_overrides.clear()
    engine.dispose()


def test_health_endpoint(api_client) -> None:
    client, _ = api_client
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["model_loaded"] is True


def test_incidents_filtering_pagination_and_errors(api_client) -> None:
    client, _ = api_client
    resp = client.get("/api/incidents?page=1&page_size=10")
    assert resp.status_code == 200
    assert resp.json()["total"] == 2

    resp_flood = client.get("/api/incidents?disaster_type=Flood")
    assert resp_flood.status_code == 200
    assert resp_flood.json()["total"] == 1
    assert resp_flood.json()["items"][0]["district_name"] == "Kathmandu"

    resp_search = client.get("/api/incidents?search=Sandhikharka")
    assert resp_search.status_code == 200
    assert resp_search.json()["total"] == 1

    # Invalid date range -> 422
    bad_dates = client.get("/api/incidents?start_date=2025-01-01&end_date=2024-01-01")
    assert bad_dates.status_code == 422

    # Valid detail + missing record -> 404
    inc_id = resp_search.json()["items"][0]["id"]
    detail = client.get(f"/api/incidents/{inc_id}")
    assert detail.status_code == 200
    assert len(detail.json()["district_stations"]) == 1

    missing = client.get("/api/incidents/999999")
    assert missing.status_code == 404


def test_statistics_locations_and_data_sources(api_client) -> None:
    client, _ = api_client
    ov = client.get("/api/statistics/overview")
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["total_incidents"] == 2
    assert ov_data["flood_incidents"] == 1
    assert ov_data["landslide_incidents"] == 1
    assert ov_data["total_deaths"] == 2

    dists = client.get("/api/statistics/districts")
    assert dists.status_code == 200
    assert len(dists.json()) == 2

    trends_y = client.get("/api/statistics/trends?granularity=yearly")
    assert trends_y.status_code == 200
    assert len(trends_y.json()["series"]) == 2

    trends_m = client.get("/api/statistics/trends?granularity=monthly")
    assert trends_m.status_code == 200
    assert len(trends_m.json()["series"]) == 12

    bad_years = client.get("/api/statistics/trends?start_year=2025&end_year=2020")
    assert bad_years.status_code == 422

    locs = client.get("/api/locations")
    assert locs.status_code == 200
    assert len(locs.json()["districts"]) == 2
    assert len(locs.json()["stations"]) == 1

    sources = client.get("/api/data/sources")
    assert sources.status_code == 200
    assert len(sources.json()) == 4


def test_predictions_and_model_info(api_client) -> None:
    client, TestingSession = api_client

    info = client.get("/api/models/info")
    assert info.status_code == 200
    assert info.json()["selected_model"] == "RandomForestClassifier"

    # Valid prediction with station fallback (82mm rain -> Moderate Watch)
    pred = client.post("/api/predictions", json={"district_id": 40, "month": 7})
    assert pred.status_code == 200
    pdata = pred.json()
    assert pdata["district_name"] == "Arghakhanchi"
    assert pdata["predicted_tier"] in ("Low", "Moderate", "Elevated")
    assert len(pdata["top_contributing_factors"]) == 5
    assert "Moderate Watch" in pdata["station_indicator"]["rule_based_status"]
    assert "EXPERIMENTAL EDUCATIONAL OUTPUT" in pdata["disclaimer"]

    # Confirm prediction was persisted in DB audit log
    with TestingSession() as s:
        assert s.scalar(select(func.count(ModelPrediction.id))) == 1

    # Invalid month -> 422
    bad_month = client.post("/api/predictions", json={"district_id": 40, "month": 13})
    assert bad_month.status_code == 422

    # Non-existent district -> 404
    missing_dist = client.post("/api/predictions", json={"district_id": 9999, "month": 7})
    assert missing_dist.status_code == 404
