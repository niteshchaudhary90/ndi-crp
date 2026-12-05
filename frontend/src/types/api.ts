export interface HealthResponse {
  status: string;
  database: string;
  model_loaded: boolean;
  model_version: string;
  timestamp_utc: string;
}

export interface IncidentSummary {
  id: number;
  external_disaster_id: string;
  disaster_type: string;
  title: string;
  district_id: number;
  district_name: string;
  province_name: string | null;
  municipality_id: number | null;
  municipality_name: string | null;
  event_date: string;
  latitude: number | null;
  longitude: number | null;
  verified: boolean;
  deaths: number;
  missing: number;
  injured: number;
  affected_families: number;
  houses_destroyed: number;
  severity_tier: string | null;
}

export interface PaginatedIncidentsResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: IncidentSummary[];
}

export interface StationReadingSummary {
  station_external_id: string;
  station_name: string;
  measurement_type: string;
  basin: string | null;
  latitude: number | null;
  longitude: number | null;
  elevation_m: number | null;
  measured_at: string | null;
  rainfall_1h_mm: number | null;
  rainfall_24h_mm: number | null;
  river_water_level_m: number | null;
  river_warning_level_m: number | null;
  river_danger_level_m: number | null;
  station_status: string | null;
}

export interface IncidentDetailResponse extends IncidentSummary {
  bipad_incident_id: number | null;
  hazard_id: number | null;
  incident_timestamp: string | null;
  reported_at: string | null;
  cause: string | null;
  estimated_loss_npr: number | null;
  historical_event_count: number;
  nearest_rain_station_id: string | null;
  nearest_rain_station_km: number | null;
  source_name: string | null;
  district_stations: StationReadingSummary[];
}

export interface OverviewStatisticsResponse {
  total_incidents: number;
  flood_incidents: number;
  landslide_incidents: number;
  heavy_rainfall_incidents: number;
  district_coverage: number;
  total_districts: number;
  municipality_coverage: number;
  total_stations: number;
  rain_station_count: number;
  river_station_count: number;
  total_deaths: number;
  total_missing: number;
  total_injured: number;
  total_affected_families: number;
  total_houses_destroyed: number;
  date_min: string | null;
  date_max: string | null;
  recent_incidents: IncidentSummary[];
}

export interface DistrictStatItem {
  district_id: number;
  district_name: string;
  province_name: string | null;
  centroid_lat: number | null;
  centroid_lon: number | null;
  total_incidents: number;
  flood_count: number;
  landslide_count: number;
  heavy_rainfall_count: number;
  total_deaths: number;
  total_affected_families: number;
  total_houses_destroyed: number;
}

export interface TrendPoint {
  period: string;
  flood: number;
  landslide: number;
  heavy_rainfall: number;
  total: number;
}

export interface TrendsResponse {
  granularity: "yearly" | "monthly";
  district_id: number | null;
  series: TrendPoint[];
}

export interface DistrictOption {
  id: number;
  code: string;
  name_en: string;
  name_ne: string | null;
  province_id: number | null;
  province_name: string | null;
  centroid_lat: number | null;
  centroid_lon: number | null;
}

export interface MunicipalityOption {
  id: number;
  district_id: number;
  code: string;
  name_en: string;
  municipality_type: string | null;
  centroid_lat: number | null;
  centroid_lon: number | null;
}

export interface LocationsResponse {
  districts: DistrictOption[];
  municipalities: MunicipalityOption[];
  stations: StationReadingSummary[];
}

export interface PredictionRequest {
  district_id: number;
  municipality_id?: number | null;
  month: number;
  rainfall_24h_mm?: number | null;
  river_water_level_m?: number | null;
  river_warning_level_m?: number | null;
  river_danger_level_m?: number | null;
  use_latest_station_if_omitted?: boolean;
}

export interface ContributingFactor {
  feature: string;
  label: string;
  value: string | number | null;
  baseline_median: string | number | null;
  probability_impact: number;
  direction: string;
}

export interface StationIndicatorOutput {
  rule_based_status: string;
  notes: string[];
  methodology: string;
  station_context_used: Record<string, string | number>;
}

export interface PredictionResponse {
  prediction_id: number;
  district_id: number;
  district_name: string;
  province_name: string | null;
  month: number;
  model_name: string;
  model_version: string;
  predicted_tier: string;
  class_probabilities: Record<string, number>;
  top_contributing_factors: ContributingFactor[];
  input_features: Record<string, string | number | null>;
  station_indicator: StationIndicatorOutput;
  limitations: string[];
  disclaimer: string;
  created_at: string;
}

export interface ModelMetricBlock {
  model_name: string;
  temporal_holdout: {
    accuracy: number;
    precision_macro: number;
    recall_macro: number;
    f1_macro: number;
    f1_weighted: number;
    confusion_matrix: number[][];
  };
  spatial_group_kfold_5: {
    accuracy_mean: number;
    accuracy_std: number;
    f1_macro_mean: number;
    f1_macro_std: number;
  };
}

export interface FeatureImportanceItem {
  feature: string;
  mdi_importance: number;
  permutation_importance_f1: number;
  permutation_std: number;
}

export interface ModelInfoResponse {
  model_version: string;
  trained_at_utc: string;
  random_seed: number;
  selected_model: string;
  task_definition: string;
  class_labels: Record<string, string>;
  dataset_summary: {
    panel_rows_total: number;
    train_rows_2017_2023: number;
    test_rows_2024_2026: number;
    districts_covered: number;
    class_distribution: Record<string, number>;
  };
  evaluation: {
    dummy_baseline: ModelMetricBlock;
    decision_tree: ModelMetricBlock;
    random_forest: ModelMetricBlock;
  };
  feature_importance: FeatureImportanceItem[];
  limitations: string[];
}

export interface DataSourceItem {
  id: number;
  source_code: string;
  name: string;
  organization: string;
  base_url: string;
  license_info: string | null;
  coverage_notes: string | null;
  last_retrieved_at: string | null;
  record_count: number;
}

export interface LiveAlertItem {
  alert_id: string;
  alert_source: string;
  severity: "DANGER" | "WARNING" | "INFO";
  title: string;
  hazard_type: string;
  district_id: number | null;
  district_name: string | null;
  basin: string | null;
  latitude: number | null;
  longitude: number | null;
  water_level_m: number | null;
  warning_level_m: number | null;
  danger_level_m: number | null;
  rainfall_24h_mm: number | null;
  started_at: string | null;
  expires_at: string | null;
  verified: boolean;
  description: string | null;
}

export interface LiveAlertsResponse {
  fetched_at_utc: string;
  is_live_feed: boolean;
  source_attribution: string;
  official_notice: string;
  total_alerts: number;
  danger_count: number;
  warning_count: number;
  items: LiveAlertItem[];
}

export interface ChatTurn {
  role: "user" | "assistant";
  content: string;
}

export interface AssistantChatRequest {
  message: string;
  history?: ChatTurn[];
  district_id?: number | null;
}

export interface AssistantChatResponse {
  reply: string;
  provider_used: string;
  model_name: string;
  grounded_districts: string[];
  live_danger_alerts_count: number;
  setup_hint: string | null;
  disclaimer: string;
}
