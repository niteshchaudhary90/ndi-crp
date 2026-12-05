# Data Validation Report (NDI-CRP)

- **Generated At (UTC):** `2026-12-05T06:47:18.674439+00:00`
- **Districts Processed:** `77`
- **Municipalities Processed:** `774`

## 1. Disaster Incidents Summary
- **Raw Records Loaded:** `13420`
- **Cleaned Records Saved:** `12907`
- **Invalid Dates Dropped:** `0`
- **Out-of-Bounds Coordinates Nullified:** `0`
- **Exact ID Duplicates Removed:** `0`
- **Exact Content Duplicates Removed:** `513`
- **Same-Day Location Overlaps Flagged:** `1425`
- **Centroid Fallback Resolutions:** `0`
- **Unresolved Districts:** `0`
- **Date Coverage:** `2011-05-10` to `2026-12-03`
- **District Coverage:** `77` / `77` districts

### Incident Counts by Disaster Type
- `Landslide`: `6464`
- `Heavy Rainfall`: `3383`
- `Flood`: `3060`

### Missing Values (Incidents)
| Column | Missing Count |
| :--- | ---: |
| `disaster_id` | 0 |
| `bipad_incident_id` | 0 |
| `hazard_id` | 0 |
| `disaster_type` | 0 |
| `title` | 0 |
| `district_id` | 0 |
| `district` | 0 |
| `province` | 0 |
| `municipality_id` | 0 |
| `municipality` | 0 |
| `district_resolution_method` | 0 |
| `latitude` | 0 |
| `longitude` | 0 |
| `has_valid_coordinates` | 0 |
| `event_date` | 0 |
| `incident_timestamp` | 0 |
| `reported_at` | 0 |
| `verified` | 0 |
| `cause` | 12901 |
| `deaths` | 0 |
| `missing` | 0 |
| `injured` | 0 |
| `affected_families` | 0 |
| `houses_destroyed` | 0 |
| `estimated_loss_npr` | 10113 |
| `source` | 0 |
| `historical_event_count` | 0 |
| `nearest_rain_station_id` | 0 |
| `nearest_rain_station_km` | 0 |

## 2. Environmental Stations Summary
- **Total Station/Weather Records:** `967`
- **Duplicates Removed:** `0`
- `rain_station`: `667`
- `river_station`: `284`
- `weather`: `16`
