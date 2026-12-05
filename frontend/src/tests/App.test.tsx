import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

function mockJsonResponse(data: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
  } as Response);
}

function buildDefaultFetchMock() {
  return vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);

    if (url.includes("/api/health")) {
      return mockJsonResponse({
        status: "ok",
        database: "connected",
        model_loaded: true,
        model_version: "v1.0.0",
        timestamp_utc: "2026-12-05T08:00:00Z",
      });
    }
    if (url.includes("/api/statistics/overview")) {
      return mockJsonResponse({
        total_incidents: 12907,
        flood_incidents: 3060,
        landslide_incidents: 6464,
        heavy_rainfall_incidents: 3383,
        district_coverage: 77,
        total_districts: 77,
        municipality_coverage: 720,
        total_stations: 967,
        rain_station_count: 667,
        river_station_count: 284,
        total_deaths: 3167,
        total_missing: 1042,
        total_injured: 2413,
        total_affected_families: 106861,
        total_houses_destroyed: 20418,
        date_min: "2011-05-10",
        date_max: "2026-12-03",
        recent_incidents: [
          {
            id: 101,
            external_disaster_id: "bipad-101",
            disaster_type: "Landslide",
            title: "Landslide at Kaski Test Ward",
            district_id: 42,
            district_name: "Kaski",
            province_name: "Gandaki",
            municipality_id: 400,
            municipality_name: "Pokhara",
            event_date: "2026-12-03",
            latitude: 28.2,
            longitude: 83.98,
            verified: true,
            deaths: 0,
            missing: 0,
            injured: 1,
            affected_families: 2,
            houses_destroyed: 1,
            severity_tier: "Moderate",
          },
        ],
      });
    }
    if (url.includes("/api/statistics/trends")) {
      return mockJsonResponse({
        granularity: "yearly",
        district_id: null,
        series: [{ period: "2025", flood: 320, landslide: 587, heavy_rainfall: 437, total: 1344 }],
      });
    }
    if (url.includes("/api/statistics/districts")) {
      return mockJsonResponse([
        {
          district_id: 40,
          district_name: "Arghakhanchi",
          province_name: "Lumbini",
          centroid_lat: 27.9,
          centroid_lon: 83.07,
          total_incidents: 150,
          flood_count: 20,
          landslide_count: 100,
          heavy_rainfall_count: 30,
          total_deaths: 25,
          total_affected_families: 500,
          total_houses_destroyed: 90,
        },
      ]);
    }
    if (url.includes("/api/locations")) {
      return mockJsonResponse({
        districts: [
          { id: 40, code: "arghakhanchi", name_en: "Arghakhanchi", name_ne: null, province_id: 5, province_name: "Lumbini", centroid_lat: 27.9, centroid_lon: 83.07 },
        ],
        municipalities: [],
        stations: [],
      });
    }
    if (url.includes("/api/incidents")) {
      return mockJsonResponse({
        total: 1,
        page: 1,
        page_size: 15,
        total_pages: 1,
        items: [
          {
            id: 201,
            external_disaster_id: "bipad-201",
            disaster_type: "Flood",
            title: "Flood at Kailali Test",
            district_id: 70,
            district_name: "Kailali",
            province_name: "Sudurpashchim",
            municipality_id: null,
            municipality_name: null,
            event_date: "2024-07-10",
            latitude: 28.7,
            longitude: 80.6,
            verified: true,
            deaths: 0,
            missing: 0,
            injured: 0,
            affected_families: 4,
            houses_destroyed: 0,
            severity_tier: "Moderate",
          },
        ],
      });
    }
    if (url.includes("/api/predictions") && init?.method === "POST") {
      return mockJsonResponse({
        prediction_id: 1,
        district_id: 40,
        district_name: "Arghakhanchi",
        province_name: "Lumbini",
        month: 7,
        model_name: "RandomForestClassifier",
        model_version: "v1.0.0",
        predicted_tier: "Elevated",
        class_probabilities: { Low: 0.05, Moderate: 0.28, Elevated: 0.67 },
        top_contributing_factors: [
          { feature: "is_monsoon", label: "Monsoon Season (Jun-Sep)", value: 1, baseline_median: 0, probability_impact: 0.25, direction: "increases_score" },
        ],
        input_features: { month: 7 },
        station_indicator: {
          rule_based_status: "Normal",
          notes: ["24h rainfall input (10.0 mm) is below 60 mm/24h watch threshold."],
          methodology: "Deterministic threshold check.",
          station_context_used: {},
        },
        limitations: ["Historical pattern only."],
        disclaimer: "EXPERIMENTAL EDUCATIONAL OUTPUT ONLY",
        created_at: "2026-12-05T08:00:00Z",
      });
    }
    if (url.includes("/api/alerts/live")) {
      return mockJsonResponse({
        fetched_at_utc: "2026-12-05T08:55:00Z",
        is_live_feed: true,
        source_attribution: "Relayed directly from Official NDRRMA BIPAD Portal & DHM Telemetry Stations.",
        official_notice: "Official emergency authority remains with NDRRMA and DHM.",
        total_alerts: 1,
        danger_count: 1,
        warning_count: 0,
        items: [
          {
            alert_id: "dhm-river-1",
            alert_source: "Live DHM River Gauge Station",
            severity: "DANGER",
            title: "Bagmati at Karmaiya — Above Danger Level",
            hazard_type: "Flood",
            district_id: 31,
            district_name: "Rautahat",
            basin: "Bagmati",
            latitude: 27.11,
            longitude: 85.37,
            water_level_m: 122.4,
            warning_level_m: 120.0,
            danger_level_m: 122.0,
            rainfall_24h_mm: null,
            started_at: "2026-12-05T08:50:00Z",
            expires_at: null,
            verified: true,
            description: "River gauge status: ABOVE DANGER LEVEL.",
          },
        ],
      });
    }
    if (url.includes("/api/assistant/chat") && init?.method === "POST") {
      return mockJsonResponse({
        reply: "Rautahat currently has 1 DANGER river gauge alert at Bagmati Karmaiya.",
        provider_used: "openai_compatible (http://127.0.0.1:11434/v1)",
        model_name: "llama3.2",
        grounded_districts: ["Rautahat"],
        live_danger_alerts_count: 1,
        setup_hint: null,
        disclaimer: "AI Assistant disclaimer.",
      });
    }
    return mockJsonResponse([]);
  });
}

describe("NDI-CRP Frontend Dashboard", () => {
  beforeEach(() => {
    window.history.pushState({}, "", "/");
    vi.restoreAllMocks();
  });

  it("renders Overview Dashboard with live backend KPIs", async () => {
    globalThis.fetch = buildDefaultFetchMock();
    render(<App />);

    expect(await screen.findByText("12,907")).toBeInTheDocument();
    expect(screen.getByText("3,060")).toBeInTheDocument();
    expect(screen.getByText("6,464")).toBeInTheDocument();
    expect(screen.getByText("Landslide at Kaski Test Ward")).toBeInTheDocument();
  });

  it("displays API error state and allows retry when backend fails", async () => {
    globalThis.fetch = vi.fn(() => mockJsonResponse({ detail: "Database offline" }, 503));
    render(<App />);

    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Database offline")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
  });

  it("navigates to Nepal Map and filters incidents", async () => {
    const fetchMock = buildDefaultFetchMock();
    globalThis.fetch = fetchMock;
    render(<App />);

    await screen.findByText("12,907");
    fireEvent.click(screen.getByRole("link", { name: /nepal map/i }));

    expect(await screen.findByTestId("leaflet-map-container")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/disaster type/i), { target: { value: "Flood" } });

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringContaining("disaster_type=Flood"),
        expect.anything()
      );
    });
  });

  it("submits Risk Analysis form and displays classification + disclaimer", async () => {
    globalThis.fetch = buildDefaultFetchMock();
    render(<App />);

    await screen.findByText("12,907");
    fireEvent.click(screen.getByRole("link", { name: /risk analysis/i }));

    const submitBtn = await screen.findByRole("button", { name: /run experimental analysis/i });
    fireEvent.click(submitBtn);

    expect(await screen.findByText(/Elevated Activity Pattern/i)).toBeInTheDocument();
    expect(screen.getByText(/EXPERIMENTAL EDUCATIONAL OUTPUT ONLY/i)).toBeInTheDocument();
  });

  it("navigates to Live Alerts and opens AI Assistant drawer", async () => {
    globalThis.fetch = buildDefaultFetchMock();
    render(<App />);

    await screen.findByText("12,907");
    fireEvent.click(screen.getByRole("link", { name: /live alerts/i }));
    expect(
      await screen.findByRole("heading", { name: /Bagmati at Karmaiya — Above Danger Level/i })
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /open ai disaster assistant/i }));
    const input = await screen.findByPlaceholderText(/Ask about Nepal districts/i);
    fireEvent.change(input, { target: { value: "Show Rautahat flood danger" } });
    fireEvent.click(screen.getByRole("button", { name: /send message/i }));

    expect(await screen.findByText(/Rautahat currently has 1 DANGER river gauge alert/i)).toBeInTheDocument();
  });
});
