import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Info, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { DistrictOption, PredictionResponse } from "../types/api";
import { ErrorState, LoadingState } from "../components/StatusStates";

const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July (Monsoon Peak)", "August (Monsoon)", "September (Monsoon)", "October", "November", "December",
];

export function RiskAnalysisPage() {
  const [districts, setDistricts] = useState<DistrictOption[]>([]);
  const [districtId, setDistrictId] = useState<number>(40);
  const [month, setMonth] = useState<number>(7);
  const [rainfallInput, setRainfallInput] = useState<string>("");
  const [riverLevelInput, setRiverLevelInput] = useState<string>("");
  const [useStationFallback, setUseStationFallback] = useState<boolean>(true);

  const [loadingLocations, setLoadingLocations] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResponse | null>(null);

  useEffect(() => {
    api
      .getLocations({ include_stations: false })
      .then((res) => {
        setDistricts(res.districts);
        if (res.districts.length > 0 && !res.districts.some((d) => d.id === districtId)) {
          setDistrictId(res.districts[0].id);
        }
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoadingLocations(false));
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    api
      .predictRisk({
        district_id: districtId,
        month,
        rainfall_24h_mm: rainfallInput !== "" ? Number(rainfallInput) : null,
        river_water_level_m: riverLevelInput !== "" ? Number(riverLevelInput) : null,
        use_latest_station_if_omitted: useStationFallback,
      })
      .then(setResult)
      .catch((err: Error) => setError(err.message))
      .finally(() => setSubmitting(false));
  };

  if (loadingLocations) return <LoadingState message="Loading Nepal district baselines..." />;

  const tierStyle: Record<string, string> = {
    Low: "bg-emerald-100 text-emerald-900 border-emerald-300",
    Moderate: "bg-amber-100 text-amber-900 border-amber-300",
    Elevated: "bg-rose-100 text-rose-900 border-rose-300",
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Experimental Risk Analysis</h1>
        <p className="text-sm text-slate-600">
          Classify historical district-month disaster activity patterns using the trained Random Forest model plus deterministic station threshold checks.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Form */}
        <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-1">
          <h2 className="text-sm font-semibold text-slate-900">Input Parameters</h2>

          <div>
            <label htmlFor="risk-district" className="block text-xs font-semibold text-slate-600">
              Nepal District
            </label>
            <select
              id="risk-district"
              value={districtId}
              onChange={(e) => setDistrictId(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {districts.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name_en} ({d.province_name})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="risk-month" className="block text-xs font-semibold text-slate-600">
              Target Month
            </label>
            <select
              id="risk-month"
              value={month}
              onChange={(e) => setMonth(Number(e.target.value))}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              {MONTHS.map((label, idx) => (
                <option key={label} value={idx + 1}>
                  {idx + 1} - {label}
                </option>
              ))}
            </select>
          </div>

          <div className="border-t border-slate-200 pt-3">
            <p className="text-xs font-semibold text-slate-700">Optional Station Threshold Inputs</p>
            <p className="mb-2 text-[11px] text-slate-500">Evaluated separately via DHM rule-based thresholds (never leaked into ML model).</p>

            <div className="space-y-3">
              <div>
                <label htmlFor="risk-rain" className="block text-xs font-medium text-slate-600">
                  24h Rainfall (mm)
                </label>
                <input
                  id="risk-rain"
                  type="number"
                  min={0}
                  max={2000}
                  step="0.1"
                  placeholder="Optional (e.g. 85)"
                  value={rainfallInput}
                  onChange={(e) => setRainfallInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>

              <div>
                <label htmlFor="risk-river" className="block text-xs font-medium text-slate-600">
                  River Water Level (m)
                </label>
                <input
                  id="risk-river"
                  type="number"
                  min={0}
                  max={500}
                  step="0.01"
                  placeholder="Optional (e.g. 5.2)"
                  value={riverLevelInput}
                  onChange={(e) => setRiverLevelInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>

              <label className="flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={useStationFallback}
                  onChange={(e) => setUseStationFallback(e.target.checked)}
                  className="rounded border-slate-300"
                />
                Use latest district station reading if left blank
              </label>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {submitting ? "Running Classification..." : "Run Experimental Analysis"}
          </button>
        </form>

        {/* Results */}
        <div className="space-y-5 lg:col-span-2">
          {error && <ErrorState message={error} />}

          {!result && !error && (
            <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
              <Info className="h-8 w-8 text-blue-500" />
              <h3 className="mt-2 text-sm font-semibold text-slate-900">Select Location & Month</h3>
              <p className="mt-1 max-w-md text-xs text-slate-500">
                Submit the form to view experimental historical activity tier probabilities, factor explanations, and model limitations.
              </p>
            </div>
          )}

          {result && (
            <div className="space-y-5">
              {/* Top Classification Card */}
              <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      {result.district_name} ({result.province_name}) • Month {result.month}
                    </p>
                    <h2 className="mt-1 text-lg font-bold text-slate-900">
                      Experimental Historical Activity Tier
                    </h2>
                  </div>
                  <span className={`rounded-full border px-4 py-1.5 text-sm font-bold ${tierStyle[result.predicted_tier] || "bg-slate-100 text-slate-800"}`}>
                    {result.predicted_tier} Activity Pattern
                  </span>
                </div>

                {/* Probability Bars */}
                <div className="mt-5 space-y-2.5">
                  {Object.entries(result.class_probabilities).map(([label, prob]) => (
                    <div key={label}>
                      <div className="flex justify-between text-xs font-medium text-slate-700">
                        <span>{label}</span>
                        <span>{(prob * 100).toFixed(1)}%</span>
                      </div>
                      <div className="mt-1 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${
                            label === "Elevated" ? "bg-rose-600" : label === "Moderate" ? "bg-amber-500" : "bg-emerald-500"
                          }`}
                          style={{ width: `${Math.round(prob * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Factor Explanation */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900">Top Contributing Factors (Baseline Contrast)</h3>
                <p className="mb-3 text-xs text-slate-500">
                  How each input shifts the predicted tier probability compared to the national median baseline ({result.model_name} {result.model_version}).
                </p>
                <div className="space-y-2">
                  {result.top_contributing_factors.map((f) => (
                    <div key={f.feature} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                      <div>
                        <span className="font-semibold text-slate-800">{f.label}</span>
                        <span className="ml-2 text-slate-500">
                          (Value: <strong>{String(f.value ?? "N/A")}</strong> vs Median: {String(f.baseline_median ?? "N/A")})
                        </span>
                      </div>
                      <span
                        className={`font-semibold ${
                          f.probability_impact > 0 ? "text-blue-700" : f.probability_impact < 0 ? "text-amber-700" : "text-slate-500"
                        }`}
                      >
                        {f.probability_impact > 0 ? "+" : ""}
                        {(f.probability_impact * 100).toFixed(2)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Station Indicator */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-900">Rule-Based Station Indicator</h3>
                  <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-3 py-0.5 text-xs font-semibold text-slate-800">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                    {result.station_indicator.rule_based_status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">{result.station_indicator.methodology}</p>
                {result.station_indicator.notes.length > 0 && (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
                    {result.station_indicator.notes.map((n, i) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Limitations & Disclaimer */}
              <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
                <div className="flex items-start gap-2">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <div className="space-y-1.5">
                    <p className="font-semibold">{result.disclaimer}</p>
                    <ul className="list-disc space-y-0.5 pl-4 text-amber-900">
                      {result.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
