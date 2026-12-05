import "@testing-library/jest-dom";
import React from "react";
import { vi } from "vitest";

// Recharts ResponsiveContainer relies on ResizeObserver in JSDOM
class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = ResizeObserverMock;

// Mock Leaflet MapContainer cleanly for JSDOM component unit tests
vi.mock("react-leaflet", () => ({
  MapContainer: ({ children }: { children?: React.ReactNode }) =>
    React.createElement("div", { "data-testid": "leaflet-map-container" }, children),
  TileLayer: () => React.createElement("div", { "data-testid": "leaflet-tile-layer" }),
  CircleMarker: ({ children }: { children?: React.ReactNode }) =>
    React.createElement("div", { "data-testid": "leaflet-marker" }, children),
  Popup: ({ children }: { children?: React.ReactNode }) =>
    React.createElement("div", null, children),
}));
