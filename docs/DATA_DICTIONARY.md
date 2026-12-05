# Data Dictionary (NDI-CRP)

> Verified Date: `2026-12-05` after ingesting `13,420` raw BIPAD records and producing `12,907` deduplicated incident records and `967` station/weather records.

## 1. Processed Incidents Dataset (`data/processed/incidents_cleaned.csv`)
| Field Name | Type | Missing (`12,907` rows) | Description | Source Mapping / Notes |
| :--- | :--- | ---: | :--- | :--- |
| `disaster_id` | `string` | 0 | Unique internal/external incident identifier (e.g. `bipad-448`) | Derived from BIPAD `id` |
| `bipad_incident_id` | `integer` | 0 | Original numeric ID in BIPAD Portal | BIPAD `incident.id` |
| `hazard_id` | `integer` | 0 | Numeric hazard classification ID (`11=Flood`, `17=Landslide`, `14=Heavy Rainfall`) | BIPAD `hazard` |
| `disaster_type` | `string` | 0 | Standardized English hazard label (`Flood`, `Landslide`, `Heavy Rainfall`) | Mapped via BIPAD `/hazard/` |
| `title` | `string` | 0 | Incident headline/title | BIPAD `incident.title` |
| `district_id` | `integer` | 0 | Standardized district ID (`1..77`) | Resolved via `wards -> municipality -> district` |
| `district` | `string` | 0 | Standardized English district name | Joined from `districts.csv` |
| `province` | `string` | 0 | Province name (`7` provinces of Nepal) | Joined from `provinces.json` |
| `municipality_id` | `integer` | 0 | Standardized municipality ID | Resolved via `wards.json` |
| `municipality` | `string` | 0 | Standardized English municipality name | Joined from `municipalities.csv` |
| `district_resolution_method` | `string` | 0 | How location was resolved (`ward_hierarchy`, `centroid_fallback`) | Pipeline audit field |
| `latitude` | `float` | 0 | WGS84 latitude in decimal degrees (`26.30..30.50`) | BIPAD `point.coordinates[1]` |
| `longitude` | `float` | 0 | WGS84 longitude in decimal degrees (`80.00..88.25`) | BIPAD `point.coordinates[0]` |
| `has_valid_coordinates` | `boolean` | 0 | Whether coordinate passed Nepal bounding-box check | Pipeline validation flag |
| `event_date` | `date` | 0 | ISO-8601 date (`YYYY-MM-DD`) in Nepal time (`2011-05-10` to `2026-12-03`) | Parsed from BIPAD `incidentOn` |
| `incident_timestamp` | `datetime` | 0 | Full ISO-8601 timestamp (`+05:45`) | BIPAD `incidentOn` |
| `reported_at` | `datetime` | 0 | Timestamp when incident was reported | BIPAD `reportedOn` |
| `verified` | `boolean` | 0 | Whether record is marked verified in BIPAD | BIPAD `verified` |
| `cause` | `string` | 12,901 | Recorded cause description if present | BIPAD `cause` (mostly null) |
| `deaths` | `integer` | 0 | Total human fatalities recorded | BIPAD `loss.peopleDeathCount` |
| `missing` | `integer` | 0 | Total missing persons recorded | BIPAD `loss.peopleMissingCount` |
| `injured` | `integer` | 0 | Total injured persons recorded | BIPAD `loss.peopleInjuredCount` |
| `affected_families` | `integer` | 0 | Number of affected families | BIPAD `loss.familyAffectedCount` |
| `houses_destroyed` | `integer` | 0 | Residential houses destroyed | BIPAD `loss.infrastructureDestroyedHouseCount` |
| `estimated_loss_npr` | `integer` | 10,113 | Estimated economic loss in NPR (`null` when unrecorded) | BIPAD `loss.estimatedLoss` |
| `source` | `string` | 0 | Provenance identifier (e.g. `drr_api`, `bipad_portal_api_v1`) | BIPAD `dataSource` |
| `historical_event_count` | `integer` | 0 | Prior historical incident count in same district strictly before this event | Computed chronologically without future leakage |
| `nearest_rain_station_id` | `string` | 0 | Nearest BIPAD rain station ID (`rain-<id>`) | Computed via Haversine distance |
| `nearest_rain_station_km` | `float` | 0 | Distance in km to nearest rain station | Computed via Haversine distance |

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
