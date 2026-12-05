"""Automated tests for live BIPAD/DHM alert relay and OpenAI-compatible AI assistant."""

import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
import pandas as pd
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import PROJECT_ROOT
from app.db.seed import seed_database
from app.db.session import create_db_engine, get_db
from app.main import app
from app.services.live_alerts_service import _normalize_nepal_coords, clear_live_alerts_cache


def test_normalize_nepal_coords_fixes_swapped_pairs() -> None:
    """Ensure swapped [lat, lon] alert coordinates are automatically corrected."""
    assert _normalize_nepal_coords({"type": "Point", "coordinates": [85.3710, 27.1134]}) == (27.1134, 85.371)
    assert _normalize_nepal_coords({"type": "Point", "coordinates": [27.5232, 85.6892]}) == (27.5232, 85.6892)
    assert _normalize_nepal_coords({"type": "Point", "coordinates": [10.0, 10.0]}) == (None, None)


@pytest.fixture()
def alert_client(tmp_path: Path, monkeypatch):
    """Create isolated DB fixture for live alerts and AI assistant tests."""
    clear_live_alerts_cache()
    db_file = tmp_path / "alerts_test.db"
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
            {"district_id": 40, "bipad_id": 40, "code": "arghakhanchi", "name_en": "Arghakhanchi", "name_ne": None, "province_id": 5, "province_name": "Lumbini", "centroid_lat": 27.90, "centroid_lon": 83.07, "bbox_json": None},
            {"district_id": 31, "bipad_id": 31, "code": "rautahat", "name_en": "Rautahat", "name_ne": None, "province_id": 2, "province_name": "Madhesh", "centroid_lat": 27.0, "centroid_lon": 85.3, "bbox_json": None},
        ]
    ).to_csv(proc / "districts.csv", index=False)
    pd.DataFrame(columns=["municipality_id", "bipad_id", "district_id", "code", "name_en", "name_ne", "municipality_type", "centroid_lat", "centroid_lon"]).to_csv(
        proc / "municipalities.csv", index=False
    )
    pd.DataFrame(
        [
            {
                "disaster_id": "bipad-90",
                "bipad_incident_id": 90,
                "hazard_id": 17,
                "disaster_type": "Landslide",
                "title": "Landslide in Arghakhanchi",
                "district_id": 40,
                "municipality_id": None,
                "latitude": 27.9,
                "longitude": 83.07,
                "event_date": "2024-07-10",
                "incident_timestamp": "2024-07-10T00:00:00+05:45",
                "reported_at": "2024-07-10T01:00:00+05:45",
                "verified": True,
                "cause": None,
                "deaths": 1,
                "missing": 0,
                "injured": 0,
                "affected_families": 3,
                "houses_destroyed": 1,
                "estimated_loss_npr": None,
                "historical_event_count": 0,
                "nearest_rain_station_id": None,
                "nearest_rain_station_km": None,
            }
        ]
    ).to_csv(proc / "incidents_cleaned.csv", index=False)
    pd.DataFrame(
        [
            {
                "station_external_id": "river-31",
                "measurement_type": "river_station",
                "station_name": "Bagmati at Karmaiya",
                "basin": "Bagmati",
                "district_id": 31,
                "municipality_id": None,
                "latitude": 27.11,
                "longitude": 85.37,
                "elevation_m": 120.0,
                "measured_at": "2026-12-05T05:00:00Z",
                "rainfall_1h_mm": None,
                "rainfall_24h_mm": None,
                "river_water_level_m": 122.4,
                "river_warning_level_m": 122.0,
                "river_danger_level_m": 123.0,
                "temperature_min_c": None,
                "temperature_max_c": None,
                "humidity_pct": None,
                "station_status": "ABOVE WARNING LEVEL",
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
        yield client
    app.dependency_overrides.clear()
    engine.dispose()
    clear_live_alerts_cache()


def test_live_alerts_relay_and_offline_fallback(alert_client, monkeypatch) -> None:
    """Verify upstream BIPAD alert/station relay and graceful fallback when offline."""

    class _MockResponse:
        def __init__(self, payload: dict):
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._payload

    class _MockHttpxClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url: str):
            if "/alert/" in url:
                return _MockResponse(
                    {
                        "results": [
                            {
                                "id": 46481,
                                "title": "Flood warning at Chandrapur-4, Rautahat",
                                "hazard": 11,
                                "point": {"type": "Point", "coordinates": [85.37, 27.11]},
                                "startedOn": "2026-12-05T10:00:00+05:45",
                                "verified": True,
                            }
                        ]
                    }
                )
            if "/river-stations/" in url:
                return _MockResponse(
                    {
                        "results": [
                            {
                                "id": 500,
                                "title": "Koshi at Chatara",
                                "status": "ABOVE DANGER LEVEL",
                                "district": 31,
                                "basin": "Koshi",
                                "point": {"type": "Point", "coordinates": [85.3, 27.0]},
                                "waterLevel": 8.5,
                                "warningLevel": 6.0,
                                "dangerLevel": 7.5,
                                "steady": "RISING",
                            }
                        ]
                    }
                )
            return _MockResponse({"results": []})

    monkeypatch.setattr("app.services.live_alerts_service.httpx.Client", _MockHttpxClient)
    resp = alert_client.get("/api/alerts/live")
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_live_feed"] is True
    assert body["danger_count"] == 1
    assert body["warning_count"] == 1
    assert body["items"][0]["severity"] == "DANGER"

    # Offline fallback returns cached DB warning station cleanly
    clear_live_alerts_cache()

    class _FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url: str):
            raise httpx.ConnectError("Network down")

    monkeypatch.setattr("app.services.live_alerts_service.httpx.Client", _FailingClient)
    fallback_resp = alert_client.get("/api/alerts/live")
    assert fallback_resp.status_code == 200
    fb = fallback_resp.json()
    assert fb["is_live_feed"] is False
    assert fb["warning_count"] >= 1


def test_assistant_chat_openai_compatible_and_fallback(alert_client, monkeypatch) -> None:
    """Verify OpenAI-compatible LLM integration and grounded DB fallback when LLM server is down."""
    clear_live_alerts_cache()

    # Make live_alerts fast & deterministic using offline fallback
    class _OfflineClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url: str):
            raise httpx.ConnectError("Offline")

        def post(self, url: str, **kwargs):
            raise httpx.ConnectError("Ollama not started")

    monkeypatch.setattr("app.services.live_alerts_service.httpx.Client", _OfflineClient)
    monkeypatch.setattr("app.services.assistant_service.httpx.Client", _OfflineClient)

    # 1. Grounded fallback mode when Ollama is offline
    fb_resp = alert_client.post(
        "/api/assistant/chat",
        json={"message": "Tell me about Arghakhanchi landslides and active alerts right now"},
    )
    assert fb_resp.status_code == 200
    fb_data = fb_resp.json()
    assert fb_data["provider_used"] == "grounded_database_fallback"
    assert "Arghakhanchi" in fb_data["grounded_districts"]
    assert "Arghakhanchi" in fb_data["reply"]
    assert fb_data["setup_hint"] is not None

    # 2. Mocked OpenAI-compatible LLM response (Ollama/vLLM/OpenRouter contract)
    captured_payloads = []

    class _WorkingLLMClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url: str, **kwargs):
            captured_payloads.append(kwargs.get("json"))

            class _LLMResp:
                def raise_for_status(self):
                    return None

                def json(self):
                    return {
                        "model": "llama3.2",
                        "choices": [{"message": {"content": "Arghakhanchi has 1 recorded landslide in this dataset."}}],
                    }

            return _LLMResp()

    monkeypatch.setattr("app.services.assistant_service.httpx.Client", _WorkingLLMClient)
    llm_resp = alert_client.post(
        "/api/assistant/chat",
        json={"message": "Summarize Arghakhanchi risk"},
    )
    assert llm_resp.status_code == 200
    llm_data = llm_resp.json()
    assert llm_data["provider_used"].startswith("openai_compatible")
    assert llm_data["model_name"] == "llama3.2"
    assert "Arghakhanchi" in captured_payloads[0]["messages"][0]["content"]

    # 3. Empty message -> 422 validation error
    bad_resp = alert_client.post("/api/assistant/chat", json={"message": ""})
    assert bad_resp.status_code == 422
