import type {
  AssistantChatRequest,
  AssistantChatResponse,
  DataSourceItem,
  DistrictStatItem,
  HealthResponse,
  IncidentDetailResponse,
  LiveAlertsResponse,
  LocationsResponse,
  ModelInfoResponse,
  OverviewStatisticsResponse,
  PaginatedIncidentsResponse,
  PredictionRequest,
  PredictionResponse,
  TrendsResponse,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // keep default status text
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export interface IncidentFilters {
  page?: number;
  page_size?: number;
  disaster_type?: string;
  district_id?: number;
  severity_tier?: string;
  start_date?: string;
  end_date?: string;
  search?: string;
  has_coordinates?: boolean;
}

export const api = {
  getHealth: () => requestJson<HealthResponse>("/api/health"),
  getOverview: () => requestJson<OverviewStatisticsResponse>("/api/statistics/overview"),
  getDistrictStats: (params?: { disaster_type?: string; year?: number }) => {
    const qs = new URLSearchParams();
    if (params?.disaster_type) qs.set("disaster_type", params.disaster_type);
    if (params?.year) qs.set("year", String(params.year));
    const q = qs.toString();
    return requestJson<DistrictStatItem[]>(`/api/statistics/districts${q ? `?${q}` : ""}`);
  },
  getTrends: (params: { granularity: "yearly" | "monthly"; district_id?: number; start_year?: number; end_year?: number }) => {
    const qs = new URLSearchParams({ granularity: params.granularity });
    if (params.district_id) qs.set("district_id", String(params.district_id));
    if (params.start_year) qs.set("start_year", String(params.start_year));
    if (params.end_year) qs.set("end_year", String(params.end_year));
    return requestJson<TrendsResponse>(`/api/statistics/trends?${qs.toString()}`);
  },
  getIncidents: (filters: IncidentFilters = {}) => {
    const qs = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        qs.set(k, String(v));
      }
    });
    const q = qs.toString();
    return requestJson<PaginatedIncidentsResponse>(`/api/incidents${q ? `?${q}` : ""}`);
  },
  getIncidentDetail: (id: number) => requestJson<IncidentDetailResponse>(`/api/incidents/${id}`),
  getLocations: (params?: { district_id?: number; include_stations?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.district_id) qs.set("district_id", String(params.district_id));
    if (params?.include_stations !== undefined) qs.set("include_stations", String(params.include_stations));
    const q = qs.toString();
    return requestJson<LocationsResponse>(`/api/locations${q ? `?${q}` : ""}`);
  },
  predictRisk: (payload: PredictionRequest) =>
    requestJson<PredictionResponse>("/api/predictions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getModelInfo: () => requestJson<ModelInfoResponse>("/api/models/info"),
  getDataSources: () => requestJson<DataSourceItem[]>("/api/data/sources"),
  getLiveAlerts: (params?: { district_id?: number; severity?: string }) => {
    const qs = new URLSearchParams();
    if (params?.district_id) qs.set("district_id", String(params.district_id));
    if (params?.severity) qs.set("severity", params.severity);
    const q = qs.toString();
    return requestJson<LiveAlertsResponse>(`/api/alerts/live${q ? `?${q}` : ""}`);
  },
  chatAssistant: (payload: AssistantChatRequest) =>
    requestJson<AssistantChatResponse>("/api/assistant/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
