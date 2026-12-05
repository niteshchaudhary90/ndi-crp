"""Real-world disaster and station data ingestion from Nepal's BIPAD Portal API v1."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ml.config import (
    BIPAD_API_BASE_URL,
    RAW_DATA_DIR,
    REQUEST_TIMEOUT_SECONDS,
    TARGET_HAZARD_IDS,
    ensure_directories,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ndi_crp.ingest")


def build_http_session() -> requests.Session:
    """Create a requests Session with automatic retries on transient errors."""
    session = requests.Session()
    retry_strategy = Retry(
        total=3,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "NDI-CRP-DataPipeline/1.0 (Educational)"})
    return session


def fetch_paginated_endpoint(
    session: requests.Session,
    initial_url: str,
    max_pages: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Iterate through BIPAD pagination `next` links without relying on dummy `count`."""
    all_records: list[dict[str, Any]] = []
    next_url: str | None = initial_url
    pages_fetched = 0

    while next_url:
        if max_pages is not None and pages_fetched >= max_pages:
            break
        response = session.get(next_url, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload = response.json()

        results = payload.get("results", []) if isinstance(payload, dict) else payload
        if not isinstance(results, list):
            raise ValueError(f"Unexpected payload format from {next_url}")

        if not results:
            break

        all_records.extend(results)
        pages_fetched += 1
        next_url = payload.get("next") if isinstance(payload, dict) else None

    return all_records, pages_fetched


def save_raw_json(output_path: Path, data: Any) -> None:
    """Persist unmodified JSON snapshot with UTF-8 encoding."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def run_ingestion(
    raw_dir: Path = RAW_DATA_DIR,
    max_incident_pages: int = 200,
    max_weather_pages: int = 5,
) -> dict[str, Any]:
    """Fetch reference, incident, and station datasets from BIPAD API v1."""
    ensure_directories()
    session = build_http_session()
    base = BIPAD_API_BASE_URL.rstrip("/")

    datasets: list[tuple[str, str, int | None]] = [
        ("hazards.json", f"{base}/hazard/?limit=100", 5),
        ("provinces.json", f"{base}/province/?limit=50", 2),
        ("districts.json", f"{base}/district/?limit=100", 5),
        ("municipalities.json", f"{base}/municipality/?limit=1000", 5),
        ("wards.json", f"{base}/ward/?limit=1000", 20),
        ("rain_stations.json", f"{base}/rain-stations/?limit=1000", 5),
        ("river_stations.json", f"{base}/river-stations/?limit=1000", 5),
        ("weather_latest.json", f"{base}/weather/?limit=200", max_weather_pages),
    ]

    for hazard_id, hazard_name in TARGET_HAZARD_IDS.items():
        slug = hazard_name.lower().replace(" ", "_")
        url = f"{base}/incident/?hazard={hazard_id}&limit=200&expand=loss"
        datasets.append((f"incidents_{slug}.json", url, max_incident_pages))

    manifest: dict[str, Any] = {
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_base_url": base,
        "datasets": {},
    }

    for filename, url, page_cap in datasets:
        logger.info("Fetching %s from %s", filename, url)
        records, pages = fetch_paginated_endpoint(session, url, max_pages=page_cap)
        target_path = raw_dir / filename
        save_raw_json(target_path, records)

        manifest["datasets"][filename] = {
            "url": url,
            "pages_fetched": pages,
            "record_count": len(records),
            "file_path": str(target_path),
        }
        logger.info("Saved %d records to %s (%d pages)", len(records), target_path, pages)

    manifest_path = raw_dir / "bipad_retrieval_manifest.json"
    save_raw_json(manifest_path, manifest)
    logger.info("Wrote retrieval manifest to %s", manifest_path)
    return manifest


if __name__ == "__main__":
    summary = run_ingestion()
    print(json.dumps(summary, indent=2))
