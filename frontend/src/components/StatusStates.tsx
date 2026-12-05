import React from "react";
import { AlertTriangle, Inbox, Loader2, RefreshCw } from "lucide-react";

export function LoadingState({ message = "Loading Nepal disaster intelligence data..." }: { message?: string }) {
  return (
    <div role="status" className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-12 text-center shadow-sm">
      <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      <p className="mt-3 text-sm font-medium text-slate-600">{message}</p>
    </div>
  );
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="flex flex-col items-center justify-center rounded-xl border border-rose-200 bg-rose-50 p-8 text-center">
      <AlertTriangle className="h-8 w-8 text-rose-600" />
      <h3 className="mt-2 text-base font-semibold text-rose-900">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-rose-700">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 inline-flex items-center gap-2 rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-rose-700"
        >
          <RefreshCw className="h-4 w-4" />
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({
  title = "No matching records found",
  message = "Try adjusting your filters or date range.",
}: {
  title?: string;
  message?: string;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
      <Inbox className="h-8 w-8 text-slate-400" />
      <h3 className="mt-2 text-sm font-semibold text-slate-800">{title}</h3>
      <p className="mt-1 text-xs text-slate-500">{message}</p>
    </div>
  );
}

export function StatCard({
  label,
  value,
  subtext,
  accent = "blue",
  icon,
}: {
  label: string;
  value: string | number;
  subtext?: string;
  accent?: "blue" | "amber" | "indigo" | "emerald" | "rose" | "slate";
  icon?: React.ReactNode;
}) {
  const accentMap: Record<string, string> = {
    blue: "border-l-blue-600 text-blue-600",
    amber: "border-l-amber-600 text-amber-600",
    indigo: "border-l-indigo-600 text-indigo-600",
    emerald: "border-l-emerald-600 text-emerald-600",
    rose: "border-l-rose-600 text-rose-600",
    slate: "border-l-slate-600 text-slate-600",
  };
  const borderAccent = accentMap[accent] || accentMap.blue;

  return (
    <div className={`rounded-xl border border-slate-200 border-l-4 ${borderAccent.split(" ")[0]} bg-white p-5 shadow-sm`}>
      <div className="flex items-start justify-between">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</p>
          <p className="mt-2 break-words text-xl font-bold text-slate-900 sm:text-2xl">{value}</p>
          {subtext && <p className="mt-1 text-xs text-slate-500">{subtext}</p>}
        </div>
        {icon && <div className={`rounded-lg bg-slate-50 p-2 ${borderAccent.split(" ")[1]}`}>{icon}</div>}
      </div>
    </div>
  );
}

export function HazardBadge({ type }: { type: string }) {
  const colorMap: Record<string, string> = {
    Flood: "bg-sky-100 text-sky-800 border-sky-200",
    Landslide: "bg-amber-100 text-amber-800 border-amber-200",
    "Heavy Rainfall": "bg-indigo-100 text-indigo-800 border-indigo-200",
  };
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${colorMap[type] || "bg-slate-100 text-slate-700 border-slate-200"}`}>
      {type}
    </span>
  );
}
