import { useCallback, useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { api } from "../api/client";
import type { DistrictOption, DistrictStatItem, IncidentSummary, StationReadingSummary } from "../types/api";
import { EmptyState, ErrorState, HazardBadge, LoadingState } from "../components/StatusStates";
import { IncidentDetailModal } from "../components/IncidentDetailModal";

const HAZARD_COLORS: Record<string, string> = {
  Flood: "#0284c7",
  Landslide: "#d97706",
  "Heavy Rainfall": "#4f46e5",
};

export function MapPage() {
  const [viewMode, setViewMode] = useState<"clusters" | "points">("clusters");
  const [disasterType, setDisasterType] = useState<string>("");
  const [districtId, setDistrictId] = useState<string>("");
  const [startDate, setStartDate] = useState<string>("");
  const [endDate, setEndDate] = useState<string>("");
  const [showStations, setShowStations] = useState<boolean>(false);

  const [districts, setDistricts] = useState<DistrictOption[]>([]);
  const [stations, setStations] = useState<StationReadingSummary[]>([]);
  const [districtStats, setDistrictStats] = useState<DistrictStatItem[]>([]);
  const [incidents, setIncidents] = useState<IncidentSummary[]>([]);
  const [totalMatching, setTotalMatching] = useState<number>(0);

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);

  useEffect(() => {
    api
      .getLocations({ include_stations: true })
      .then((res) => {
        setDistricts(res.districts);
        setStations(res.stations);
      })
      .catch(() => {
        // handled by main data fetch
      });
  }, []);

  const loadMapData = useCallback(() => {
    setLoading(true);
    setError(null);
    if (viewMode === "clusters") {
      api
        .getDistrictStats({ disaster_type: disasterType || undefined })
        .then((stats) => {
          const filtered = districtId
            ? stats.filter((d) => String(d.district_id) === districtId)
            : stats;
          setDistrictStats(filtered);
        })
        .catch((err: Error) => setError(err.message))
        .finally(() => setLoading(false));
    } else {
      api
        .getIncidents({
          page: 1,
          page_size: 400,
          has_coordinates: true,
          disaster_type: disasterType || undefined,
          district_id: districtId ? Number(districtId) : undefined,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        })
        .then((res) => {
          setIncidents(res.items);
          setTotalMatching(res.total);
        })
        .catch((err: Error) => setError(err.message))
        .finally(() => setLoading(false));
    }
  }, [viewMode, disasterType, districtId, startDate, endDate]);

  useEffect(() => {
    loadMapData();
  }, [loadMapData]);

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Interactive Nepal Disaster Map</h1>
          <p className="text-sm text-slate-600">
            Explore district incident clusters, individual geo-located events, and DHM/BIPAD monitoring stations.
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1 shadow-sm">
          <button
            type="button"
            onClick={() => setViewMode("clusters")}
            className={`rounded-md px-3 py-1.5 text-xs font-semibold transition ${
              viewMode === "clusters" ? "bg-blue-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            District Clusters (77)
          </button>
          <button
            type="button"
            onClick={() => setViewMode("points")}
            className={`rounded-md px-3 py-1.5 text-xs font-semibold transition ${
              viewMode === "points" ? "bg-blue-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            Incident Markers (Max 400)
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label htmlFor="map-hazard" className="block text-xs font-semibold text-slate-600">
            Disaster Type
          </label>
          <select
            id="map-hazard"
            value={disasterType}
            onChange={(e) => setDisasterType(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All Hazards</option>
            <option value="Flood">Flood</option>
            <option value="Landslide">Landslide</option>
            <option value="Heavy Rainfall">Heavy Rainfall</option>
          </select>
        </div>

        <div>
          <label htmlFor="map-district" className="block text-xs font-semibold text-slate-600">
            District
          </label>
          <select
            id="map-district"
            value={districtId}
            onChange={(e) => setDistrictId(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All 77 Districts</option>
            {districts.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name_en}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="map-start" className="block text-xs font-semibold text-slate-600">
            Start Date {viewMode === "clusters" ? "(Markers mode)" : ""}
          </label>
          <input
            id="map-start"
            type="date"
            disabled={viewMode === "clusters"}
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm disabled:bg-slate-100"
          />
        </div>

        <div>
          <label htmlFor="map-end" className="block text-xs font-semibold text-slate-600">
            End Date {viewMode === "clusters" ? "(Markers mode)" : ""}
          </label>
          <input
            id="map-end"
            type="date"
            disabled={viewMode === "clusters"}
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm disabled:bg-slate-100"
          />
        </div>

        <div className="flex items-end">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50">
            <input
              type="checkbox"
              checked={showStations}
              onChange={(e) => setShowStations(e.target.checked)}
              className="rounded border-slate-300"
            />
            Overlay Monitoring Stations
          </label>
        </div>
      </div>

      {/* Map + Legend */}
      {loading ? (
        <LoadingState message="Rendering geospatial markers..." />
      ) : error ? (
        <ErrorState message={error} onRetry={loadMapData} />
      ) : viewMode === "points" && incidents.length === 0 ? (
        <EmptyState message="No geo-located incidents matched your selected filters." />
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
            <div className="flex flex-wrap items-center gap-4">
              {viewMode === "clusters" ? (
                <span className="flex items-center gap-1.5">
                  <span className="h-3 w-3 rounded-full bg-blue-600 opacity-75" /> District Cluster Bubble (radius scaled by incident count)
                </span>
              ) : (
                <>
                  <span className="flex items-center gap-1.5">
                    <span className="h-3 w-3 rounded-full bg-sky-600" /> Flood
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-3 w-3 rounded-full bg-amber-600" /> Landslide
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-3 w-3 rounded-full bg-indigo-600" /> Heavy Rainfall
                  </span>
                </>
              )}
              {showStations && (
                <span className="flex items-center gap-1.5">
                  <span className="h-3 w-3 rounded-full border-2 border-emerald-700 bg-emerald-300" /> Rain/River Station
                </span>
              )}
            </div>
            {viewMode === "points" && (
              <span>
                Showing <strong>{incidents.length}</strong> of <strong>{totalMatching.toLocaleString()}</strong> matching records
              </span>
            )}
          </div>

          <div className="h-[520px] w-full overflow-hidden rounded-xl border border-slate-200">
            <MapContainer center={[28.3949, 84.124]} zoom={7} scrollWheelZoom>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {viewMode === "clusters" &&
                districtStats
                  .filter((d) => d.centroid_lat !== null && d.centroid_lon !== null)
                  .map((d) => {
                    const radius = Math.max(6, Math.min(26, 4 + Math.sqrt(d.total_incidents) * 1.1));
                    return (
                      <CircleMarker
                        key={d.district_id}
                        center={[d.centroid_lat as number, d.centroid_lon as number]}
                        radius={radius}
                        pathOptions={{ color: "#1d4ed8", fillColor: "#2563eb", fillOpacity: 0.45, weight: 1.5 }}
                      >
                        <Popup>
                          <div className="space-y-1 text-xs">
                            <p className="text-sm font-bold text-slate-900">{d.district_name}</p>
                            <p className="text-slate-500">{d.province_name} Province</p>
                            <p>Total Incidents: <strong>{d.total_incidents}</strong></p>
                            <p>Flood: {d.flood_count} • Landslide: {d.landslide_count} • Rain: {d.heavy_rainfall_count}</p>
                            <p>Deaths: {d.total_deaths} • Families: {d.total_affected_families}</p>
                          </div>
                        </Popup>
                      </CircleMarker>
                    );
                  })}

              {viewMode === "points" &&
                incidents
                  .filter((i) => i.latitude !== null && i.longitude !== null)
                  .map((inc) => {
                    const color = HAZARD_COLORS[inc.disaster_type] || "#475569";
                    return (
                      <CircleMarker
                        key={inc.id}
                        center={[inc.latitude as number, inc.longitude as number]}
                        radius={6}
                        pathOptions={{ color, fillColor: color, fillOpacity: 0.7, weight: 1 }}
                      >
                        <Popup>
                          <div className="space-y-1.5 text-xs">
                            <HazardBadge type={inc.disaster_type} />
                            <p className="font-semibold text-slate-900">{inc.title}</p>
                            <p className="text-slate-600">{inc.district_name} • {inc.event_date}</p>
                            <p>Deaths: {inc.deaths} • Families: {inc.affected_families}</p>
                            <button
                              type="button"
                              onClick={() => setSelectedIncidentId(inc.id)}
                              className="mt-1 rounded bg-blue-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-blue-700"
                            >
                              Inspect Full Record
                            </button>
                          </div>
                        </Popup>
                      </CircleMarker>
                    );
                  })}

              {showStations &&
                stations
                  .filter((s) => s.latitude !== null && s.longitude !== null)
                  .slice(0, 300)
                  .map((s) => (
                    <CircleMarker
                      key={s.station_external_id}
                      center={[s.latitude as number, s.longitude as number]}
                      radius={4}
                      pathOptions={{ color: "#047857", fillColor: "#34d399", fillOpacity: 0.85, weight: 1 }}
                    >
                      <Popup>
                        <div className="space-y-1 text-xs">
                          <p className="font-bold text-slate-900">{s.station_name}</p>
                          <p className="text-slate-500">{s.measurement_type} • {s.basin || "Nepal Basin"}</p>
                          {s.rainfall_24h_mm !== null && <p>24h Rain: <strong>{s.rainfall_24h_mm} mm</strong></p>}
                          {s.river_water_level_m !== null && <p>Water Level: <strong>{s.river_water_level_m.toFixed(2)} m</strong></p>}
                          <p>Status: {s.station_status || "—"}</p>
                        </div>
                      </Popup>
                    </CircleMarker>
                  ))}
            </MapContainer>
          </div>
        </div>
      )}

      <IncidentDetailModal incidentId={selectedIncidentId} onClose={() => setSelectedIncidentId(null)} />
    </div>
  );
}
