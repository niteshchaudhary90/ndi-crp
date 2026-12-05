import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { OverviewPage } from "./pages/OverviewPage";
import { AlertsPage } from "./pages/AlertsPage";
import { MapPage } from "./pages/MapPage";
import { RiskAnalysisPage } from "./pages/RiskAnalysisPage";
import { HistoricalAnalysisPage } from "./pages/HistoricalAnalysisPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DataSourcesPage } from "./pages/DataSourcesPage";
import { AboutPage } from "./pages/AboutPage";

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/alerts" element={<AlertsPage />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/risk-analysis" element={<RiskAnalysisPage />} />
          <Route path="/historical" element={<HistoricalAnalysisPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/data-sources" element={<DataSourcesPage />} />
          <Route path="/about" element={<AboutPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;
