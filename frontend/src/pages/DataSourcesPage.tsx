import { useCallback, useEffect, useState } from "react";
import { Database, ExternalLink, AlertCircle } from "lucide-react";
import { api } from "../api/client";
import type { DataSourceItem } from "../types/api";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusStates";

export function DataSourcesPage() {
  const [sources, setSources] = useState<DataSourceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSources = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .getDataSources()
      .then(setSources)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadSources();
  }, [loadSources]);

  if (loading) return <LoadingState message="Loading dataset provenance..." />;
  if (error) return <ErrorState message={error} onRetry={loadSources} />;
  if (sources.length === 0) return <EmptyState title="No data sources registered" />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Data Sources & Provenance</h1>
        <p className="text-sm text-slate-600">
          Verified public datasets, API endpoints, retrieval timestamps, coverage boundaries, and licensing attribution.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        {sources.map((src) => (
          <div key={src.id} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Database className="h-5 w-5 text-blue-600" />
                  <h2 className="text-base font-bold text-slate-900">{src.name}</h2>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                  {src.record_count.toLocaleString()} records
                </span>
              </div>
              <p className="mt-1 text-xs font-medium text-slate-500">{src.organization}</p>

              <p className="mt-3 text-sm text-slate-700">{src.coverage_notes}</p>
              {src.license_info && (
                <p className="mt-2 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
                  <strong>License / Terms:</strong> {src.license_info}
                </p>
              )}
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
              <span>
                Last Retrieved:{" "}
                <strong>{src.last_retrieved_at ? new Date(src.last_retrieved_at).toLocaleString() : "N/A"}</strong>
              </span>
              <a
                href={src.base_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-blue-600 hover:underline"
              >
                Source URL <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-950">
        <div className="flex items-start gap-2.5">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div>
            <h3 className="font-semibold">Known Dataset Limitations</h3>
            <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs text-amber-900">
              <li>BIPAD incident logs reflect reported occurrences (presence-only reporting bias; remote minor events may be under-reported).</li>
              <li><code>estimatedLoss</code> and <code>cause</code> fields contain missing values across many legacy records.</li>
              <li>DHM rain and river station feeds represent discrete point monitoring snapshots rather than continuous gridded rainfall across every ward.</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
