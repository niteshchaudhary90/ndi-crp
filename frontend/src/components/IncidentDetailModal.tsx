import { useEffect, useState } from "react";
import { X, MapPin, Calendar, Users, Home, Radio } from "lucide-react";
import { api } from "../api/client";
import type { IncidentDetailResponse } from "../types/api";
import { ErrorState, HazardBadge, LoadingState } from "./StatusStates";

export function IncidentDetailModal({
  incidentId,
  onClose,
}: {
  incidentId: number | null;
  onClose: () => void;
}) {
  const [detail, setDetail] = useState<IncidentDetailResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (incidentId === null) {
      setDetail(null);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getIncidentDetail(incidentId)
      .then((res) => {
        if (active) setDetail(res);
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [incidentId]);

  if (incidentId === null) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Incident Details"
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between border-b border-slate-200 pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Historical Incident Record
            </p>
            <h2 className="mt-1 text-lg font-bold text-slate-900">
              {detail ? detail.title : `Incident #${incidentId}`}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-4">
          {loading && <LoadingState message="Loading incident details..." />}
          {error && <ErrorState message={error} />}
          {detail && !loading && !error && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center gap-2">
                <HazardBadge type={detail.disaster_type} />
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  ID: {detail.external_disaster_id}
                </span>
                {detail.severity_tier && (
                  <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700">
                    Impact Tier: {detail.severity_tier}
                  </span>
                )}
              </div>

              <div className="grid grid-cols-1 gap-3 rounded-xl bg-slate-50 p-4 text-sm sm:grid-cols-2">
                <div className="flex items-center gap-2 text-slate-700">
                  <MapPin className="h-4 w-4 text-slate-400" />
                  <span>
                    <strong>{detail.district_name}</strong>
                    {detail.municipality_name ? `, ${detail.municipality_name}` : ""}
                    {detail.province_name ? ` (${detail.province_name})` : ""}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-slate-700">
                  <Calendar className="h-4 w-4 text-slate-400" />
                  <span>Event Date: {detail.event_date}</span>
                </div>
                <div className="text-xs text-slate-600">
                  Coordinates: {detail.latitude?.toFixed(4) ?? "N/A"}, {detail.longitude?.toFixed(4) ?? "N/A"}
                </div>
                <div className="text-xs text-slate-600">
                  Prior Events in District: <strong>{detail.historical_event_count}</strong>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Recorded Impact Summary
                </h3>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 p-3 text-center">
                    <p className="text-xs text-slate-500">Deaths</p>
                    <p className="mt-1 text-lg font-bold text-rose-700">{detail.deaths}</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3 text-center">
                    <p className="text-xs text-slate-500">Missing / Injured</p>
                    <p className="mt-1 text-lg font-bold text-amber-700">
                      {detail.missing} / {detail.injured}
                    </p>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3 text-center">
                    <Users className="mx-auto h-3.5 w-3.5 text-slate-400" />
                    <p className="text-xs text-slate-500">Affected Families</p>
                    <p className="mt-0.5 text-lg font-bold text-slate-900">{detail.affected_families}</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3 text-center">
                    <Home className="mx-auto h-3.5 w-3.5 text-slate-400" />
                    <p className="text-xs text-slate-500">Houses Destroyed</p>
                    <p className="mt-0.5 text-lg font-bold text-slate-900">{detail.houses_destroyed}</p>
                  </div>
                </div>
              </div>

              {detail.district_stations.length > 0 && (
                <div>
                  <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <Radio className="h-3.5 w-3.5" />
                    Monitoring Stations in {detail.district_name} ({detail.district_stations.length})
                  </h3>
                  <div className="max-h-44 overflow-y-auto rounded-lg border border-slate-200">
                    <table className="min-w-full divide-y divide-slate-200 text-xs">
                      <thead className="bg-slate-50 text-slate-600">
                        <tr>
                          <th className="px-3 py-2 text-left font-medium">Station</th>
                          <th className="px-3 py-2 text-left font-medium">Type</th>
                          <th className="px-3 py-2 text-left font-medium">Latest Value</th>
                          <th className="px-3 py-2 text-left font-medium">Status</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {detail.district_stations.map((st) => (
                          <tr key={st.station_external_id}>
                            <td className="px-3 py-2 font-medium text-slate-800">{st.station_name}</td>
                            <td className="px-3 py-2 text-slate-600">{st.measurement_type}</td>
                            <td className="px-3 py-2 text-slate-600">
                              {st.rainfall_24h_mm !== null
                                ? `${st.rainfall_24h_mm} mm/24h`
                                : st.river_water_level_m !== null
                                  ? `${st.river_water_level_m.toFixed(2)} m`
                                  : "N/A"}
                            </td>
                            <td className="px-3 py-2 text-slate-600">{st.station_status || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
