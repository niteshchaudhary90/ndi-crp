import { ShieldAlert, Layers, Cpu, Server, Database } from "lucide-react";

export function AboutPage() {
  const stack = [
    "Python 3.12",
    "FastAPI",
    "Pydantic v2",
    "SQLAlchemy 2.0",
    "Alembic",
    "PostgreSQL 16",
    "Pandas & NumPy",
    "Scikit-learn (RF & DT)",
    "React 18 + TypeScript",
    "Tailwind CSS",
    "Recharts & React Leaflet",
    "Pytest & Vitest",
    "Docker & Docker Compose",
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">About NDI-CRP</h1>
        <p className="text-sm text-slate-600">
          Nepal Disaster Intelligence & Community Risk Platform — an educational full-stack software engineering, data engineering, and explainable ML project.
        </p>
      </div>

      <div className="rounded-xl border border-amber-300 bg-amber-50 p-5 text-sm text-amber-950">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div>
            <h2 className="font-bold">Educational & Analytical Boundary</h2>
            <p className="mt-1 text-xs leading-relaxed text-amber-900">
              This platform is an academic decision-support prototype. It does <strong>not</strong> issue official disaster warnings, certified hazard maps, or real-time emergency alerts. Always refer to Nepal&apos;s NDRRMA (<a href="https://bipadportal.gov.np/" target="_blank" rel="noreferrer" className="underline">bipadportal.gov.np</a>) and DHM (<a href="https://www.dhm.gov.np/" target="_blank" rel="noreferrer" className="underline">dhm.gov.np</a>) for official advisories.
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Layers className="h-5 w-5 text-blue-600" /> Project Objectives
          </h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
            <li>Ingest and standardize verifiable Nepal disaster incidents (floods, landslides, heavy rainfall) across all 77 districts.</li>
            <li>Visualize spatial clusters, administrative breakdowns, and monsoon seasonal patterns on an interactive OpenStreetMap UI.</li>
            <li>Compare Decision Tree and Random Forest models with strict temporal & spatial anti-leakage validation.</li>
            <li>Maintain full engineering rigor: normalized PostgreSQL schema, automated tests, Git history, and backup/recovery scripts.</li>
          </ul>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Server className="h-5 w-5 text-indigo-600" /> System Architecture
          </h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
            <li><strong>ETL Pipeline:</strong> Fetches BIPAD Portal API v1 snapshots into <code>data/raw/</code>, deduplicates and standardizes into <code>data/processed/</code>.</li>
            <li><strong>Database Layer:</strong> PostgreSQL 16 with 6 normalized tables managed via SQLAlchemy 2.0 and Alembic migrations.</li>
            <li><strong>REST API Layer:</strong> FastAPI exposing validated analytics, map queries, provenance, and explainable ML inference endpoints.</li>
            <li><strong>Frontend Layer:</strong> Responsive React + TypeScript + Tailwind SPA with Recharts and React Leaflet.</li>
          </ul>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Cpu className="h-5 w-5 text-emerald-600" /> ML Methodology & Limitations
          </h2>
          <p className="mt-2 text-sm text-slate-700">
            The Random Forest classifier operates on a 9,240-row district-month panel (2017–2026) using strictly lagged historical counts (<code>shift(1)</code>), seasonality encodings, and static station elevation/counts. It is evaluated on unseen future years (2024–2026) and 5-fold district <code>GroupKFold</code> without fabricating missing historical rainfall values.
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Database className="h-5 w-5 text-amber-600" /> Technology Stack
          </h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {stack.map((tech) => (
              <span key={tech} className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700">
                {tech}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
