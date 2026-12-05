"""Unit tests for data cleaning, validation, and standardization pipeline."""

import json
from pathlib import Path

import pandas as pd

from ml.preprocess import clean_text, is_within_nepal, parse_extra_csv_or_json, run_preprocessing


def test_is_within_nepal_bounds() -> None:
    """Validate Nepal bounding box checks."""
    assert is_within_nepal(27.7172, 85.3240) is True  # Kathmandu
    assert is_within_nepal(28.2096, 83.9856) is True  # Pokhara
    assert is_within_nepal(10.0, 85.3240) is False    # Too far south
    assert is_within_nepal(27.7172, 95.0) is False    # Too far east
    assert is_within_nepal(None, 85.3240) is False


def test_clean_text_normalization() -> None:
    """Normalize excessive whitespace and handle null inputs."""
    assert clean_text("  Kathmandu   Metropolitan  ") == "Kathmandu Metropolitan"
    assert clean_text("   ") is None
    assert clean_text(None) is None


def test_parse_extra_csv_and_json(tmp_path: Path) -> None:
    """Support importing external CSV and JSON datasets."""
    csv_file = tmp_path / "ext.csv"
    csv_file.write_text(
        "disaster_id,disaster_type,district,event_date,latitude,longitude\n"
        "ext-1,Flood,Kailali,2024-07-10,28.7,80.6\n",
        encoding="utf-8",
    )
    json_file = tmp_path / "ext.json"
    json_file.write_text(
        json.dumps([{"disaster_id": "ext-2", "disaster_type": "Landslide", "district": "Sindhupalchok", "event_date": "2024-08-01"}]),
        encoding="utf-8",
    )

    df_csv = parse_extra_csv_or_json(csv_file)
    df_json = parse_extra_csv_or_json(json_file)
    assert len(df_csv) == 1 and df_csv.iloc[0]["disaster_id"] == "ext-1"
    assert len(df_json) == 1 and df_json.iloc[0]["district"] == "Sindhupalchok"


def test_run_preprocessing_dedup_and_chronological_history(tmp_path: Path) -> None:
    """Verify duplicate removal, coordinate validation, and leakage-free historical count."""
    raw = tmp_path / "raw"
    proc = tmp_path / "processed"
    rep = tmp_path / "reports"
    samp = tmp_path / "sample"
    raw.mkdir()

    (raw / "provinces.json").write_text(json.dumps([{"id": 3, "titleEn": "Bagmati"}]), encoding="utf-8")
    (raw / "districts.json").write_text(
        json.dumps([{"id": 27, "title_en": "Kathmandu", "code": "kathmandu", "province": 3, "centroid": {"type": "Point", "coordinates": [85.32, 27.71]}}]),
        encoding="utf-8",
    )
    (raw / "municipalities.json").write_text(
        json.dumps([{"id": 301, "title_en": "Kathmandu", "type": "Metropolitan City", "code": "ktm", "district": 27, "centroid": {"type": "Point", "coordinates": [85.32, 27.71]}}]),
        encoding="utf-8",
    )
    (raw / "wards.json").write_text(json.dumps([{"id": 1001, "municipality": 301}]), encoding="utf-8")
    (raw / "hazards.json").write_text(json.dumps([{"id": 11, "titleEn": "Flood"}, {"id": 17, "titleEn": "Landslide"}]), encoding="utf-8")
    (raw / "rain_stations.json").write_text("[]", encoding="utf-8")
    (raw / "river_stations.json").write_text("[]", encoding="utf-8")
    (raw / "weather_latest.json").write_text("[]", encoding="utf-8")

    incidents = [
        {
            "id": 10,
            "title": "Earlier flood",
            "wards": [1001],
            "point": {"type": "Point", "coordinates": [85.32, 27.71]},
            "incidentOn": "2023-07-01T00:00:00+05:45",
            "hazard": 11,
            "loss": {"peopleDeathCount": 1},
        },
        {
            "id": 10,  # Exact duplicate ID
            "title": "Earlier flood dup",
            "wards": [1001],
            "point": {"type": "Point", "coordinates": [85.32, 27.71]},
            "incidentOn": "2023-07-01T00:00:00+05:45",
            "hazard": 11,
            "loss": {"peopleDeathCount": 1},
        },
        {
            "id": 11,
            "title": "Later landslide bad coords",
            "wards": [1001],
            "point": {"type": "Point", "coordinates": [10.0, 10.0]},  # Outside Nepal
            "incidentOn": "2024-07-01T00:00:00+05:45",
            "hazard": 17,
            "loss": {"peopleDeathCount": 0},
        },
    ]
    (raw / "incidents_test.json").write_text(json.dumps(incidents), encoding="utf-8")

    report = run_preprocessing(raw_dir=raw, processed_dir=proc, reports_dir=rep, sample_dir=samp)
    assert report["incidents"]["raw_total_records"] == 3
    assert report["incidents"]["exact_id_duplicates_removed"] == 1
    assert report["incidents"]["out_of_bounds_coords_nullified"] == 1
    assert report["incidents"]["cleaned_total_records"] == 2

    df = pd.read_csv(proc / "incidents_cleaned.csv")
    assert list(df["historical_event_count"]) == [0, 1]
    assert pd.isna(df.loc[1, "latitude"])
