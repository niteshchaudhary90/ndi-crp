import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { api } from "../api/client";
import type { DistrictOption, DistrictStatItem, PaginatedIncidentsResponse, TrendPoint } from "../types/api";
import { EmptyState, ErrorState, HazardBadge, LoadingState } from "../components/StatusStates";
import { IncidentDetailModal } from "../components/IncidentDetailModal";

export function HistoricalAnalysisPage() {
  const [districts, setDistricts] = useState<DistrictOption[]>([]);
  const [districtStats, setDistrictStats] = useState<DistrictStatItem[]>([]);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [incidentsPage, setIncidentsPage] = useState<PaginatedIncidentsResponse | null>(null);

  const [disasterType, setDisasterType] = useState("");
  const [districtId, setDistrictId] = useState("");
  const [severityTier, setSeverityTier] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);

  useEffect(() => {
    api
      .getLocations({ include_stations: false })
      .then((res) => setDistricts(res.districts))
      .catch(() => undefined);
  }, []);

  const loadHistorical = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      api.getDistrictStats({ disaster_type: disasterType || undefined }),
      api.getTrends({ granularity: "yearly", district_id: districtId ? Number(districtId) : undefined }),
      api.getIncidents({
        page,
        page_size: 15,
        disaster_type: disasterType || undefined,
        district_id: districtId ? Number(districtId) : undefined,
        severity_tier: severityTier || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        search: search || undefined,
      }),
    ])
      .then(([dStats, tr, incRes]) => {
        setDistrictStats(dStats.slice(0, 12));
        setTrends(tr.series);
        setIncidentsPage(incRes);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [page, disasterType, districtId, severityTier, startDate, endDate, search]);

  useEffect(() => {
    loadHistorical();
  }, [loadHistorical]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Historical Analysis & Incident Explorer</h1>
        <p className="text-sm text-slate-600">
          Compare districts, disaster categories, and multi-year trends across Nepal&apos;s verified BIPAD historical archive.
        </p>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-6">
        <div className="lg:col-span-2">
          <label htmlFor="hist-search" className="block text-xs font-semibold text-slate-600">
            Search Title / District / ID
          </label>
          <div className="relative mt-1">
            <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
            <input
              id="hist-search"
              type="text"
              placeholder="e.g. Sandhikharka, Kaski..."
              value={search}
              onChange={(e) => {
                setPage(1);
                setSearch(e.target.value);
              }}
              className="w-full rounded-lg border border-slate-300 py-1.5 pl-8 pr-3 text-sm"
            />
          </div>
        </div>

        <div>
          <label htmlFor="hist-hazard" className="block text-xs font-semibold text-slate-600">
            Disaster Type
          </label>
          <select
            id="hist-hazard"
            value={disasterType}
            onChange={(e) => {
              setPage(1);
              setDisasterType(e.target.value);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All Hazards</option>
            <option value="Flood">Flood</option>
            <option value="Landslide">Landslide</option>
            <option value="Heavy Rainfall">Heavy Rainfall</option>
          </select>
        </div>

        <div>
          <label htmlFor="hist-district" className="block text-xs font-semibold text-slate-600">
            District
          </label>
          <select
            id="hist-district"
            value={districtId}
            onChange={(e) => {
              setPage(1);
              setDistrictId(e.target.value);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All Districts</option>
            {districts.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name_en}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="hist-severity" className="block text-xs font-semibold text-slate-600">
            Impact Tier
          </label>
          <select
            id="hist-severity"
            value={severityTier}
            onChange={(e) => {
              setPage(1);
              setSeverityTier(e.target.value);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All Impact Tiers</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
          </select>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="hist-start" className="block text-xs font-semibold text-slate-600">From</label>
            <input
              id="hist-start"
              type="date"
              value={startDate}
              onChange={(e) => {
                setPage(1);
                setStartDate(e.target.value);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </div>
          <div>
            <label htmlFor="hist-end" className="block text-xs font-semibold text-slate-600">To</label>
            <input
              id="hist-end"
              type="date"
              value={endDate}
              onChange={(e) => {
                setPage(1);
                setEndDate(e.target.value);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
            />
          </div>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Querying historical database..." />
      ) : error ? (
        <ErrorState message={error} onRetry={loadHistorical} />
      ) : (
        <>
          {/* Comparison Charts */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">Top Districts Comparison</h2>
              <p className="mb-4 text-xs text-slate-500">Top 12 districts ranked by matching incident volume</p>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={districtStats} layout="vertical" margin={{ left: 25 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis dataKey="district_name" type="category" width={95} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="flood_count" stackId="d" name="Flood" fill="#0284c7" />
                    <Bar dataKey="landslide_count" stackId="d" name="Landslide" fill="#d97706" />
                    <Bar dataKey="heavy_rainfall_count" stackId="d" name="Heavy Rain" fill="#4f46e5" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-900">
                Yearly Breakdown {districtId ? "(Selected District)" : "(National)"}
              </h2>
              <p className="mb-4 text-xs text-slate-500">Annual flood, landslide, and heavy rainfall occurrences</p>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="flood" stackId="y" name="Flood" fill="#0284c7" />
                    <Bar dataKey="landslide" stackId="y" name="Landslide" fill="#d97706" />
                    <Bar dataKey="heavy_rainfall" stackId="y" name="Heavy Rain" fill="#4f46e5" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Paginated Table */}
          {!incidentsPage || incidentsPage.items.length === 0 ? (
            <EmptyState />
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">
                  Matching Records ({incidentsPage.total.toLocaleString()})
                </h2>
                <span className="text-xs text-slate-500">
                  Page {incidentsPage.page} of {incidentsPage.total_pages}
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5 text-left">Date</th>
                      <th className="px-4 py-2.5 text-left">Hazard</th>
                      <th className="px-4 py-2.5 text-left">Title</th>
                      <th className="px-4 py-2.5 text-left">District</th>
                      <th className="px-4 py-2.5 text-left">Tier</th>
                      <th className="px-4 py-2.5 text-right">Deaths</th>
                      <th className="px-4 py-2.5 text-right">Houses</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {incidentsPage.items.map((item) => (
                      <tr
                        key={item.id}
                        onClick={() => setSelectedIncidentId(item.id)}
                        className="cursor-pointer transition hover:bg-slate-50"
                      >
                        <td className="whitespace-nowrap px-4 py-2.5 text-slate-600">{item.event_date}</td>
                        <td className="whitespace-nowrap px-4 py-2.5"><HazardBadge type={item.disaster_type} /></td>
                        <td className="px-4 py-2.5 font-medium text-slate-900">{item.title}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-slate-600">{item.district_name}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-xs text-slate-600">{item.severity_tier}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-right text-slate-700">{item.deaths}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-right text-slate-700">{item.houses_destroyed}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-4 flex items-center justify-end gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                >
                  <ChevronLeft className="h-4 w-4" /> Prev
                </button>
                <button
                  type="button"
                  disabled={page >= incidentsPage.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
                >
                  Next <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}
        </>
      )}

      <IncidentDetailModal incidentId={selectedIncidentId} onClose={() => setSelectedIncidentId(null)} />
    </div>
  );
}
