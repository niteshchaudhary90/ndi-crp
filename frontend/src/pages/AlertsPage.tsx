import { useCallback, useEffect, useRef, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Bell, BellRing, Radio, RefreshCw, ShieldAlert, Waves } from "lucide-react";
import { api } from "../api/client";
import type { DistrictOption, LiveAlertsResponse } from "../types/api";
import { EmptyState, ErrorState, LoadingState, StatCard } from "../components/StatusStates";

export function AlertsPage() {
  const [districts, setDistricts] = useState<DistrictOption[]>([]);
  const [districtId, setDistrictId] = useState<string>("");
  const [severity, setSeverity] = useState<string>("");
  const [autoRefresh, setAutoRefresh] = useState<boolean>(true);
  const [notificationsEnabled, setNotificationsEnabled] = useState<boolean>(
    typeof Notification !== "undefined" && Notification.permission === "granted"
  );

  const [alertsData, setAlertsData] = useState<LiveAlertsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const seenAlertIdsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    api
      .getLocations({ include_stations: false })
      .then((res) => setDistricts(res.districts))
      .catch(() => undefined);
  }, []);

  const fetchAlerts = useCallback(
    (silent = false) => {
      if (!silent) setLoading(true);
      setError(null);
      api
        .getLiveAlerts({
          district_id: districtId ? Number(districtId) : undefined,
          severity: severity || undefined,
        })
        .then((res) => {
          setAlertsData(res);
          // Notify via Browser Notification API if new DANGER alert arrives and user opted in
          if (notificationsEnabled && typeof Notification !== "undefined" && Notification.permission === "granted") {
            const newDangers = res.items.filter(
              (item) => item.severity === "DANGER" && !seenAlertIdsRef.current.has(item.alert_id)
            );
            if (seenAlertIdsRef.current.size > 0 && newDangers.length > 0) {
              const first = newDangers[0];
              new Notification(`NDI-CRP Official Alert Relay: ${first.severity}`, {
                body: `${first.title}${first.district_name ? ` (${first.district_name})` : ""}`,
              });
            }
          }
          res.items.forEach((i) => seenAlertIdsRef.current.add(i.alert_id));
        })
        .catch((err: Error) => setError(err.message))
        .finally(() => {
          if (!silent) setLoading(false);
        });
    },
    [districtId, severity, notificationsEnabled]
  );

  useEffect(() => {
    fetchAlerts(false);
  }, [fetchAlerts]);

  useEffect(() => {
    if (!autoRefresh) return;
    const timer = window.setInterval(() => fetchAlerts(true), 60000);
    return () => window.clearInterval(timer);
  }, [autoRefresh, fetchAlerts]);

  const enableBrowserNotifications = async () => {
    if (typeof Notification === "undefined") return;
    const permission = await Notification.requestPermission();
    setNotificationsEnabled(permission === "granted");
  };

  if (loading && !alertsData) return <LoadingState message="Connecting to official NDRRMA BIPAD & DHM alert feed..." />;
  if (error && !alertsData) return <ErrorState message={error} onRetry={() => fetchAlerts(false)} />;

  const items = alertsData?.items || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Live Official Alerts & Station Threshold Watch</h1>
          <p className="text-sm text-slate-600">
            Real-time relay of verified NDRRMA BIPAD alerts and DHM river/rain stations exceeding Warning or Danger levels.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={enableBrowserNotifications}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
              notificationsEnabled
                ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {notificationsEnabled ? <BellRing className="h-4 w-4 text-emerald-600" /> : <Bell className="h-4 w-4" />}
            {notificationsEnabled ? "Browser Alerts Enabled" : "Enable Browser Alerts"}
          </button>

          <button
            type="button"
            onClick={() => fetchAlerts(false)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <RefreshCw className="h-4 w-4" /> Refresh Now
          </button>
        </div>
      </div>

      {/* Authoritative Source Notice */}
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-950">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <div className="space-y-1">
            <p className="font-bold">Official Authority Attribution (NDRRMA & DHM)</p>
            <p>{alertsData?.official_notice}</p>
            <p className="text-rose-800">
              Source: {alertsData?.source_attribution} • Last Checked:{" "}
              <strong>{alertsData ? new Date(alertsData.fetched_at_utc).toLocaleString() : "—"}</strong>
            </p>
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          label="Above Danger Level"
          value={alertsData?.danger_count ?? 0}
          subtext="Immediate threshold breach (DHM gauges)"
          accent="rose"
          icon={<Waves className="h-5 w-5" />}
        />
        <StatCard
          label="Active Warnings"
          value={alertsData?.warning_count ?? 0}
          subtext="BIPAD official alerts & warning gauges"
          accent="amber"
        />
        <StatCard
          label="Relay Feed Mode"
          value={alertsData?.is_live_feed ? "Live BIPAD API" : "Cached Fallback"}
          subtext={autoRefresh ? "Auto-polling every 60 seconds" : "Auto-refresh paused"}
          accent="emerald"
          icon={<Radio className="h-5 w-5" />}
        />
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <div>
          <label htmlFor="alert-district" className="block text-xs font-semibold text-slate-600">
            Watch District
          </label>
          <select
            id="alert-district"
            value={districtId}
            onChange={(e) => setDistrictId(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All 77 Districts (Nationwide)</option>
            {districts.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name_en} ({d.province_name})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="alert-severity" className="block text-xs font-semibold text-slate-600">
            Alert Severity
          </label>
          <select
            id="alert-severity"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All Levels (Danger + Warning)</option>
            <option value="DANGER">DANGER Only</option>
            <option value="WARNING">WARNING Only</option>
          </select>
        </div>

        <div className="flex items-end">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded border-slate-300"
            />
            Auto-refresh live feed every 60s
          </label>
        </div>
      </div>

      {/* Live Map of Alert & Danger Stations */}
      {items.some((i) => i.latitude !== null && i.longitude !== null) && (
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="mb-2 text-sm font-semibold text-slate-900">Active Alert & Threshold Breach Locations</h2>
          <div className="h-80 w-full overflow-hidden rounded-xl border border-slate-200">
            <MapContainer center={[28.2, 84.3]} zoom={7} scrollWheelZoom={false}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {items
                .filter((i) => i.latitude !== null && i.longitude !== null)
                .map((item) => {
                  const isDanger = item.severity === "DANGER";
                  return (
                    <CircleMarker
                      key={item.alert_id}
                      center={[item.latitude as number, item.longitude as number]}
                      radius={isDanger ? 10 : 7}
                      pathOptions={{
                        color: isDanger ? "#be123c" : "#d97706",
                        fillColor: isDanger ? "#e11d48" : "#f59e0b",
                        fillOpacity: 0.75,
                        weight: 2,
                      }}
                    >
                      <Popup>
                        <div className="space-y-1 text-xs">
                          <span className={`font-bold ${isDanger ? "text-rose-700" : "text-amber-700"}`}>
                            {item.severity} • {item.hazard_type}
                          </span>
                          <p className="font-semibold text-slate-900">{item.title}</p>
                          {item.district_name && <p>District: {item.district_name}</p>}
                          {item.water_level_m !== null && (
                            <p>
                              Water: <strong>{item.water_level_m.toFixed(2)} m</strong>
                              {item.danger_level_m !== null ? ` (Danger: ${item.danger_level_m} m)` : ""}
                            </p>
                          )}
                        </div>
                      </Popup>
                    </CircleMarker>
                  );
                })}
            </MapContainer>
          </div>
        </div>
      )}

      {/* Alert Cards */}
      {items.length === 0 ? (
        <EmptyState
          title="No active Danger or Warning alerts for the selected filter"
          message="Try selecting Nationwide (All 77 Districts) or clearing the severity filter."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {items.map((item) => {
            const isDanger = item.severity === "DANGER";
            return (
              <div
                key={item.alert_id}
                className={`rounded-xl border border-l-4 bg-white p-4 shadow-sm ${
                  isDanger ? "border-rose-200 border-l-rose-600" : "border-amber-200 border-l-amber-500"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase ${
                          isDanger ? "bg-rose-100 text-rose-800" : "bg-amber-100 text-amber-800"
                        }`}
                      >
                        {item.severity}
                      </span>
                      <span className="text-xs font-medium text-slate-500">{item.alert_source}</span>
                    </div>
                    <h3 className="mt-1.5 text-sm font-bold text-slate-900">{item.title}</h3>
                  </div>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {item.hazard_type}
                  </span>
                </div>

                <div className="mt-2.5 space-y-1 text-xs text-slate-600">
                  <p>
                    Location: <strong>{item.district_name || "Nepal"}</strong>
                    {item.basin ? ` • Basin: ${item.basin}` : ""}
                    {item.latitude !== null && item.longitude !== null
                      ? ` • (${item.latitude.toFixed(3)}, ${item.longitude.toFixed(3)})`
                      : ""}
                  </p>
                  {item.water_level_m !== null && (
                    <p className="text-slate-800">
                      Water Level: <strong>{item.water_level_m.toFixed(2)} m</strong>
                      {item.warning_level_m !== null ? ` | Warning: ${item.warning_level_m} m` : ""}
                      {item.danger_level_m !== null ? ` | Danger: ${item.danger_level_m} m` : ""}
                    </p>
                  )}
                  {item.rainfall_24h_mm !== null && (
                    <p className="text-slate-800">
                      24h Rainfall: <strong>{item.rainfall_24h_mm} mm</strong>
                    </p>
                  )}
                  {item.description && <p className="whitespace-pre-line text-slate-500">{item.description}</p>}
                  {item.started_at && (
                    <p className="text-[11px] text-slate-400">
                      Observed / Started: {new Date(item.started_at).toLocaleString()}
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
