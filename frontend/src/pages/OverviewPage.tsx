import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CloudRain, Droplets, Layers, MapPin, MountainSnow, Radio } from "lucide-react";
import { api } from "../api/client";
import type { OverviewStatisticsResponse, TrendPoint } from "../types/api";
import { ErrorState, HazardBadge, LoadingState, StatCard } from "../components/StatusStates";
import { IncidentDetailModal } from "../components/IncidentDetailModal";

export function OverviewPage() {
  const [overview, setOverview] = useState<OverviewStatisticsResponse | null>(null);
  const [yearlyTrends, setYearlyTrends] = useState<TrendPoint[]>([]);
  const [monthlyTrends, setMonthlyTrends] = useState<TrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedIncidentId, setSelectedIncidentId] = useState<number | null>(null);

  const loadData = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([
      api.getOverview(),
      api.getTrends({ granularity: "yearly" }),
      api.getTrends({ granularity: "monthly" }),
    ])
      .then(([ov, yt, mt]) => {
        setOverview(ov);
        setYearlyTrends(yt.series);
        setMonthlyTrends(mt.series);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) return <LoadingState message="Loading Nepal disaster overview..." />;
  if (error || !overview) return <ErrorState message={error || "Failed to load overview"} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Overview Dashboard</h1>
          <p className="text-sm text-slate-600">
            Verified historical disaster intelligence across Nepal ({overview.date_min} to {overview.date_max}).
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
          <Radio className="h-3.5 w-3.5 text-emerald-600" />
          {overview.total_stations} DHM/BIPAD Monitoring Stations
        </span>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Historical Incidents"
          value={overview.total_incidents.toLocaleString()}
          subtext={`${overview.total_deaths.toLocaleString()} recorded fatalities • ${overview.total_affected_families.toLocaleString()} families affected`}
          accent="slate"
          icon={<Layers className="h-5 w-5" />}
        />
        <StatCard
          label="Flood Incidents"
          value={overview.flood_incidents.toLocaleString()}
          subtext="BIPAD Hazard ID 11"
          accent="blue"
          icon={<Droplets className="h-5 w-5" />}
        />
        <StatCard
          label="Landslide Incidents"
          value={overview.landslide_incidents.toLocaleString()}
          subtext="BIPAD Hazard ID 17"
          accent="amber"
          icon={<MountainSnow className="h-5 w-5" />}
        />
        <StatCard
          label="District Coverage"
          value={`${overview.district_coverage} / ${overview.total_districts}`}
          subtext={`${overview.municipality_coverage} local units • ${overview.heavy_rainfall_incidents.toLocaleString()} heavy rain events`}
          accent="indigo"
          icon={<MapPin className="h-5 w-5" />}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Yearly Historical Trend by Hazard</h2>
          <p className="mb-4 text-xs text-slate-500">Annual reported events from PostgreSQL records</p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={yearlyTrends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="landslide" name="Landslide" stroke="#d97706" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="flood" name="Flood" stroke="#0284c7" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="heavy_rainfall" name="Heavy Rainfall" stroke="#4f46e5" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Seasonal Monsoon Distribution</h2>
              <p className="mb-4 text-xs text-slate-500">Calendar-month cumulative distribution (Jun–Sep monsoon peak)</p>
            </div>
            <CloudRain className="h-5 w-5 text-indigo-500" />
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyTrends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="flood" stackId="a" name="Flood" fill="#0284c7" />
                <Bar dataKey="heavy_rainfall" stackId="a" name="Heavy Rainfall" fill="#4f46e5" />
                <Bar dataKey="landslide" stackId="a" name="Landslide" fill="#d97706" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Historical Incidents */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-slate-900">Recent Historical Incidents</h2>
        <p className="mb-4 text-xs text-slate-500">Click any row to inspect impact metrics and local monitoring stations</p>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5 text-left font-semibold">Date</th>
                <th className="px-4 py-2.5 text-left font-semibold">Hazard</th>
                <th className="px-4 py-2.5 text-left font-semibold">Title</th>
                <th className="px-4 py-2.5 text-left font-semibold">District</th>
                <th className="px-4 py-2.5 text-right font-semibold">Deaths</th>
                <th className="px-4 py-2.5 text-right font-semibold">Families Affected</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 bg-white">
              {overview.recent_incidents.map((inc) => (
                <tr
                  key={inc.id}
                  onClick={() => setSelectedIncidentId(inc.id)}
                  className="cursor-pointer transition hover:bg-slate-50"
                >
                  <td className="whitespace-nowrap px-4 py-2.5 text-slate-600">{inc.event_date}</td>
                  <td className="whitespace-nowrap px-4 py-2.5">
                    <HazardBadge type={inc.disaster_type} />
                  </td>
                  <td className="px-4 py-2.5 font-medium text-slate-900">{inc.title}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-slate-600">{inc.district_name}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-right text-slate-700">{inc.deaths}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-right text-slate-700">{inc.affected_families}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <IncidentDetailModal incidentId={selectedIncidentId} onClose={() => setSelectedIncidentId(null)} />
    </div>
  );
}
