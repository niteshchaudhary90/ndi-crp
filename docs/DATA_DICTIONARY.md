# Data Dictionary (NDI-CRP)

> Status: Initial schema aligned with verified BIPAD API v1 fields (`2026-12-05`). Will be updated with exact observed non-null rates and value ranges after Milestone 2 ingestion & validation run.

## 1. Processed Incidents Dataset (`data/processed/incidents_cleaned.csv`)
| Field Name | Type | Description | Source Mapping / Notes |
| :--- | :--- | :--- | :--- |
| `disaster_id` | `string` | Unique internal/external incident identifier (e.g. `bipad-448`) | Derived from BIPAD `id` |
| `bipad_incident_id` | `integer` | Original numeric ID in BIPAD Portal | BIPAD `incident.id` |
| `hazard_id` | `integer` | Numeric hazard classification ID (`11=Flood`, `17=Landslide`, `14=Heavy Rainfall`) | BIPAD `hazard.id` |
| `disaster_type` | `string` | Standardized English hazard label (`Flood`, `Landslide`, `Heavy Rainfall`, etc.) | BIPAD `hazard.titleEn` |
| `title` | `string` | Incident headline/title | BIPAD `incident.title` |
| `district_id` | `integer` | Standardized district ID (1..77) | Resolved from `wards[0].municipality.district.id` |
| `district` | `string` | Standardized English district name | Resolved from `wards[0].municipality.district.titleEn` |
| `province` | `string` | Province name (7 provinces of Nepal) | Resolved from district `province` |
| `municipality_id` | `integer` | Standardized municipality ID | Resolved from `wards[0].municipality.id` |
| `municipality` | `string` | Standardized English municipality name | Resolved from `wards[0].municipality.titleEn` |
| `latitude` | `float` | WGS84 latitude in decimal degrees (`26.3` to `30.5` bounds for Nepal) | BIPAD `point.coordinates[1]` |
| `longitude` | `float` | WGS84 longitude in decimal degrees (`80.0` to `88.2` bounds for Nepal) | BIPAD `point.coordinates[0]` |
| `event_date` | `date` | ISO-8601 date (`YYYY-MM-DD`) of disaster occurrence | Parsed from BIPAD `incidentOn` |
| `reported_at` | `datetime` | ISO-8601 timestamp when incident was reported | BIPAD `reportedOn` |
| `verified` | `boolean` | Whether record is marked verified in BIPAD | BIPAD `verified` |
| `cause` | `string` | Recorded cause description if present | BIPAD `cause` |
| `deaths` | `integer` | Total human fatalities recorded | BIPAD `loss.peopleDeathCount` |
| `missing` | `integer` | Total missing persons recorded | BIPAD `loss.peopleMissingCount` |
| `injured` | `integer` | Total injured persons recorded | BIPAD `loss.peopleInjuredCount` |
| `affected_families` | `integer` | Number of affected families | BIPAD `loss.familyAffectedCount` |
| `houses_destroyed` | `integer` | Residential houses destroyed | BIPAD `loss.infrastructureDestroyedHouseCount` |
| `estimated_loss_npr` | `integer` | Estimated economic loss in NPR | BIPAD `loss.estimatedLoss` |
| `historical_event_count` | `integer` | Prior historical incident count in same district before `event_date` (computed chronologically without future leakage) | Engineered in `ml/preprocess.py` |
| `source` | `string` | Provenance identifier (e.g. `bipad_portal_api_v1`) | BIPAD `dataSource` / `source` |

---

## 2. Processed Stations & Environmental Dataset (`data/processed/environmental_stations.csv`)
| Field Name | Type | Description | Source Mapping / Notes |
| :--- | :--- | :--- | :--- |
| `station_external_id` | `string` | Station ID prefixed by type (`rain-371`, `river-201`) | BIPAD `rain-stations` / `river-stations` |
| `measurement_type` | `string` | `rain_station`, `river_station`, or `weather` | Pipeline-assigned category |
| `station_name` | `string` | Station title | BIPAD `title` / `location` |
| `basin` | `string` | River basin name (e.g. `Karnali`, `Narayani`, `Bagmati`) | BIPAD `basin` |
| `district_id` | `integer` | Linked district ID | BIPAD `district` |
| `municipality_id` | `integer` | Linked municipality ID | BIPAD `municipality` |
| `latitude` | `float` | Station latitude | BIPAD `point.coordinates[1]` |
| `longitude` | `float` | Station longitude | BIPAD `point.coordinates[0]` |
| `elevation_m` | `float` | Station elevation in meters | BIPAD `elevation` |
| `measured_at` | `datetime` | Latest observation timestamp | BIPAD `measuredOn` / `waterLevelOn` / `recordedDate` |
| `rainfall_1h_mm` | `float` | 1-hour rainfall average (mm) | BIPAD `averages` (`interval=1`) |
| `rainfall_24h_mm` | `float` | 24-hour rainfall average (mm) | BIPAD `averages` (`interval=24`) |
| `river_water_level_m` | `float` | Observed water level (m) | BIPAD `waterLevel` |
| `river_warning_level_m` | `float` | Station warning threshold (m) | BIPAD `warningLevel` |
| `river_danger_level_m` | `float` | Station danger threshold (m) | BIPAD `dangerLevel` |
| `temperature_min_c` | `float` | Minimum temperature (°C) | BIPAD `weather.minimumTemp` |
| `temperature_max_c` | `float` | Maximum temperature (°C) | BIPAD `weather.maximumTemp` |
| `humidity_pct` | `float` | Relative humidity (%) | BIPAD `weather.humidity` |
| `station_status` | `string` | Station alert/steady status | BIPAD `status` |
