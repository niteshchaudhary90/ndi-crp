import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Cpu } from "lucide-react";
import { api } from "../api/client";
import type { DistrictStatItem, ModelInfoResponse } from "../types/api";
import { ErrorState, LoadingState, StatCard } from "../components/StatusStates";

export function AnalyticsPage() {
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [districtStats, setDistrictStats] = useState<DistrictStatItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(() => {
    setLoading(true);
    setError(null);
    Promise.all([api.getModelInfo(), api.getDistrictStats()])
      .then(([mi, ds]) => {
        setModelInfo(mi);
        setDistrictStats(ds);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  if (loading) return <LoadingState message="Loading ML metrics and geographic analytics..." />;
  if (error || !modelInfo) return <ErrorState message={error || "Model info unavailable"} onRetry={loadAnalytics} />;

  const rf = modelInfo.evaluation.random_forest;
  const dt = modelInfo.evaluation.decision_tree;
  const dummy = modelInfo.evaluation.dummy_baseline;
  const labels = ["Low", "Moderate", "Elevated"];

  // Aggregate province totals directly from district stats
  const provinceTotals = Object.values(
    districtStats.reduce<Record<string, { province: string; flood: number; landslide: number; heavy_rainfall: number }>>(
      (acc, d) => {
        const prov = d.province_name || "Unknown";
        if (!acc[prov]) acc[prov] = { province: prov, flood: 0, landslide: 0, heavy_rainfall: 0 };
        acc[prov].flood += d.flood_count;
        acc[prov].landslide += d.landslide_count;
        acc[prov].heavy_rainfall += d.heavy_rainfall_count;
        return acc;
      },
      {}
    )
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Analytics & ML Performance</h1>
        <p className="text-sm text-slate-600">{modelInfo.task_definition}</p>
      </div>

      {/* Model KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Selected Model"
          value={modelInfo.selected_model === "RandomForestClassifier" ? "Random Forest" : modelInfo.selected_model}
          subtext={`${modelInfo.selected_model} • ${modelInfo.model_version} • Seed ${modelInfo.random_seed}`}
          accent="blue"
          icon={<Cpu className="h-5 w-5" />}
        />
        <StatCard
          label="Temporal Holdout Accuracy"
          value={`${(rf.temporal_holdout.accuracy * 100).toFixed(2)}%`}
          subtext={`Unseen 2024–2026 (${modelInfo.dataset_summary.test_rows_2024_2026.toLocaleString()} rows)`}
          accent="emerald"
        />
        <StatCard
          label="Temporal Macro-F1"
          value={rf.temporal_holdout.f1_macro.toFixed(4)}
          subtext={`vs Dummy baseline ${dummy.temporal_holdout.f1_macro.toFixed(4)}`}
          accent="indigo"
        />
        <StatCard
          label="Spatial GroupKFold Acc"
          value={`${(rf.spatial_group_kfold_5.accuracy_mean * 100).toFixed(2)}%`}
          subtext={`5-fold unseen districts (±${(rf.spatial_group_kfold_5.accuracy_std * 100).toFixed(2)}%)`}
          accent="amber"
        />
      </div>

      {/* Model Benchmark Table + Confusion Matrix */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Validation Benchmark Comparison</h2>
          <p className="mb-4 text-xs text-slate-500">Temporal Holdout (2024–2026) and Spatial 5-Fold GroupKFold</p>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-slate-600">
                <tr>
                  <th className="px-3 py-2 text-left font-semibold">Model</th>
                  <th className="px-3 py-2 text-right font-semibold">Holdout Acc</th>
                  <th className="px-3 py-2 text-right font-semibold">Macro F1</th>
                  <th className="px-3 py-2 text-right font-semibold">Spatial CV Acc</th>
                  <th className="px-3 py-2 text-right font-semibold">Spatial CV F1</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {[dummy, dt, rf].map((m) => (
                  <tr key={m.model_name} className={m.model_name === modelInfo.selected_model ? "bg-blue-50/50 font-semibold" : ""}>
                    <td className="px-3 py-2.5 text-slate-900">{m.model_name}</td>
                    <td className="px-3 py-2.5 text-right">{(m.temporal_holdout.accuracy * 100).toFixed(2)}%</td>
                    <td className="px-3 py-2.5 text-right">{m.temporal_holdout.f1_macro.toFixed(4)}</td>
                    <td className="px-3 py-2.5 text-right">{(m.spatial_group_kfold_5.accuracy_mean * 100).toFixed(2)}%</td>
                    <td className="px-3 py-2.5 text-right">{m.spatial_group_kfold_5.f1_macro_mean.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Random Forest Confusion Matrix (2024–2026)</h2>
          <p className="mb-4 text-xs text-slate-500">Rows = Actual Historical Tier, Columns = Predicted Tier</p>
          <table className="min-w-full border border-slate-200 text-center text-xs">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="border border-slate-200 px-3 py-2 text-left">Actual \ Predicted</th>
                {labels.map((l) => (
                  <th key={l} className="border border-slate-200 px-3 py-2 font-semibold">{l}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rf.temporal_holdout.confusion_matrix.map((row, rIdx) => (
                <tr key={labels[rIdx]}>
                  <td className="border border-slate-200 bg-slate-50 px-3 py-2.5 text-left font-semibold text-slate-800">
                    {labels[rIdx]}
                  </td>
                  {row.map((val, cIdx) => (
                    <td
                      key={cIdx}
                      className={`border border-slate-200 px-3 py-2.5 font-semibold ${
                        rIdx === cIdx ? "bg-blue-100 text-blue-900" : "bg-white text-slate-600"
                      }`}
                    >
                      {val}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Feature Importance & Province Comparison */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Feature Importance (Random Forest MDI)</h2>
          <p className="mb-4 text-xs text-slate-500">Top predictors across strictly lagged historical features</p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={modelInfo.feature_importance.slice(0, 10)} layout="vertical" margin={{ left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="feature" type="category" width={130} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="mdi_importance" name="MDI Importance" fill="#0f766e" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-slate-900">Geographic Comparison by Province</h2>
          <p className="mb-4 text-xs text-slate-500">Aggregated incident distribution across Nepal&apos;s 7 provinces</p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={provinceTotals}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="province" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="flood" stackId="p" name="Flood" fill="#0284c7" />
                <Bar dataKey="landslide" stackId="p" name="Landslide" fill="#d97706" />
                <Bar dataKey="heavy_rainfall" stackId="p" name="Heavy Rainfall" fill="#4f46e5" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
