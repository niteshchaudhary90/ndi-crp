# Data Sources & Provenance (NDI-CRP)

> Verification Date: `2026-12-05` (Nepal Standard Time, `+05:45`)

This document tracks every external data source verified before ingestion, including exact endpoints, observed schema fields, geographic/temporal coverage, licensing considerations, and known limitations.

---

## 1. BIPAD Portal API (Primary Source)
- **Organization:** National Disaster Risk Reduction and Management Authority (NDRRMA), Government of Nepal
- **Web Portal:** https://bipadportal.gov.np/
- **OpenAPI Spec URL:** https://bipadportal.gov.np/api/?format=openapi (Verified HTTP `200`, `application/openapi+json`, Swagger `2.0`, Title: `BIPAD API`, Version: `v1`)
- **API Root URL:** https://bipadportal.gov.np/api/v1/ (Verified HTTP `200`, `145` endpoints listed)
- **Authentication:** Public read-only access for standard GET endpoints (`incident`, `hazard`, `district`, `municipality`, `ward`, `rain-stations`, `river-stations`, `weather`).

### Verified Endpoints & Observed Fields
| Endpoint | Purpose | Observed Coverage / Count | Key Observed Fields |
| :--- | :--- | :--- | :--- |
| `/api/v1/hazard/` | Hazard taxonomy | 47 hazard categories (`11=Flood`, `17=Landslide`, `14=Heavy Rainfall`) | `id`, `title`, `titleEn`, `titleNe`, `type`, `color` |
| `/api/v1/province/` | Nepal provinces | 7 provinces | `id`, `title`, `titleEn` |
| `/api/v1/district/` | Nepal districts | 77 districts | `id`, `title`, `title_en`, `title_ne`, `code`, `province`, `bbox`, `centroid` |
| `/api/v1/municipality/` | Local administrative units | 774 entries | `id`, `title`, `title_en`, `title_ne`, `type`, `code`, `district`, `bbox`, `centroid` |
| `/api/v1/ward/` | Ward boundaries & centroids | 6,803 wards retrieved (`2026-12-05`) | `id`, `title`, `municipality`, `bbox`, `centroid` |
| `/api/v1/incident/` | Historical disaster incidents | 13,420 raw target records retrieved (`Flood: 3,181`, `Landslide: 6,678`, `Heavy Rainfall: 3,561`) covering `2011-05-10` to `2026-12-03` | `id`, `title`, `wards`, `point`, `incidentOn`, `reportedOn`, `verified`, `approved`, `cause`, `dataSource`, `source`, `hazard`, `loss` |
| `/api/v1/rain-stations/` | Rainfall monitoring stations | 667 stations retrieved (`2026-12-05`) | `id`, `title`, `basin`, `measuredOn`, `point`, `elevation`, `averages`, `status`, `district`, `municipality` |
| `/api/v1/river-stations/` | River gauge stations | 284 stations retrieved (`2026-12-05`) | `id`, `title`, `basin`, `point`, `waterLevel`, `dangerLevel`, `warningLevel`, `waterLevelOn`, `status`, `steady`, `district` |
| `/api/v1/weather/` | Daily weather records | 16 station summaries retrieved (`2026-12-05`) | `id`, `location`, `recordedDate`, `minimumTemp`, `maximumTemp`, `currentTemp`, `humidity`, `weather`, `rainfall` |

### Pagination Caveat Observed
BIPAD's REST pagination response returns a sentinel maximum integer (`count: 9223372036854775807`) instead of an exact SQL `COUNT(*)`. Ingestion pipelines must iterate using `next` links and count actual retrieved rows rather than relying on `count`.

### Licensing & Permitted Usage
- Publicly exposed by NDRRMA for disaster risk reduction research, civic awareness, and DRM planning.
- Government of Nepal / NDRRMA copyright applies to the portal; spatial/base map layers may originate from partner institutions and OpenStreetMap (ODbL).
- **Attribution required** in all UI views and documentation. Must **not** be misrepresented as live official emergency alerts.

---

## 2. Department of Hydrology and Meteorology (DHM)
- **Organization:** Department of Hydrology and Meteorology, Government of Nepal
- **Web Portal:** https://www.dhm.gov.np/ (Verified HTTP `200`)
- **Integration Path:** Real-time and station-level hydro-meteorological observations (rainfall stations and river water-level stations) originating from DHM telemetry (`daq.hydrology.gov.np`) are exposed in structured JSON through BIPAD's `/api/v1/rain-stations/`, `/api/v1/rain/`, `/api/v1/river-stations/`, and `/api/v1/river/` endpoints.
- **Limitations:** Station snapshots reflect discrete measurement stations and do not provide continuous gridded rainfall across every ward; some stations contain `null` elevation or sensor gaps.

---

## 3. ICIMOD (Regional Database System)
- **Organization:** International Centre for Integrated Mountain Development
- **Web Portal:** https://www.icimod.org/ (Verified HTTP `200`) and https://rds.icimod.org/
- **Usage Policy:** Many ICIMOD RDS datasets are shared under Creative Commons licenses (often CC BY 4.0 or dataset-specific non-commercial terms) and require free portal account registration to download bulk GIS/CSV packages.
- **Current MVP Decision:** For reproducible automated API ingestion without manual gated downloads, BIPAD Portal API v1 + DHM station feeds are used as the primary automated pipeline; CSV/JSON local import is built into `ml/preprocess.py` so authorized ICIMOD exports can be ingested cleanly whenever downloaded manually.

---

## 4. Known Data Limitations
1. **Presence-Only Reporting Bias:** Disaster incident logs record *reported events*, not confirmed non-event days/locations.
2. **Reporting Completeness:** Historical coverage improves in recent years; remote rural wards may underreport minor events.
3. **Missing Environmental Linkages:** Not every historical incident record has a paired local weather/rainfall sensor reading at the exact timestamp and coordinate.
