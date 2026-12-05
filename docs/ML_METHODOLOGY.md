# Machine Learning Methodology & Evaluation Report (NDI-CRP)

> **Experimental Scope Notice:** All models in NDI-CRP produce experimental analytical classifications of *historical district-month incident activity tiers*. They do **not** predict guaranteed future disasters or replace official warnings from NDRRMA / DHM.

---

## 1. Problem Formulation & Anti-Leakage Design
BIPAD Portal incident logs record **reported disaster occurrences** (presence-only events). To build a defensible supervised classification task without fabricating synthetic labels or leaking future/weather variables:

1. **District-Month Panel Construction (`2016-01` to `2026-12`):**
   Every combination of Nepal's `77` districts and monthly calendar periods is constructed. Target activity tiers are derived strictly from observed historical incident counts in each district-month:
   - **`Low` (`0`):** `0` reported Flood/Landslide/Heavy Rainfall incidents
   - **`Moderate` (`1`):** `1–2` reported incidents
   - **`Elevated` (`2`):** `3+` reported incidents
2. **Strictly Lagged Input Features (`2017–2026`, `9,240` panel rows):**
   Every temporal feature uses `.shift(1)` prior to the target month so zero current-month or future outcomes leak into inputs:
   - **Temporal / Seasonality:** `month`, `is_monsoon` (Jun–Sep), `month_sin`, `month_cos`
   - **Geographic / Station Context:** `province_name` (One-Hot Encoded), `centroid_lat`, `centroid_lon`, `mean_elev` (mean static elevation of hydro-met stations in the district), `rain_stations`, `river_stations`
   - **Lagged Historical Activity:** `prev_1m`, `prev_3m`, `prev_12m`, `prev_same_month_avg`, `prev_same_month_last_yr`
3. **Why Weather Telemetry Is Separated:**
   BIPAD's `/api/v1/rain-stations/` and `/api/v1/river-stations/` endpoints return *current/latest* telemetry snapshots rather than historical daily rainfall aligned to 2011–2026 events. Therefore, live/scenario rainfall & river thresholds are evaluated separately via deterministic **Rule-Based Hydro-Met Station Indicators** (`ml/explain.py`), never leaked into historical training rows.

---

## 2. Preprocessing & Reproducibility
- Implemented via `sklearn.compose.ColumnTransformer` inside a unified `sklearn.pipeline.Pipeline`:
  - Numeric features: `SimpleImputer(strategy="median")` + `StandardScaler()`
  - Categorical feature (`province_name`): `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")`
- Fixed `RANDOM_SEED = 42`.
- All scalers and imputers are fit strictly on training folds.

---

## 3. Validation Strategy (Avoiding Spatial & Temporal Leakage)
Naive random train/test splitting leaks correlated adjacent months and districts. We enforce two strict validation schemes:
1. **Temporal Holdout Split:**
   - **Train:** `2017–2023` (`6,468` district-month rows)
   - **Test (Unseen Future Years):** `2024–2026` (`2,772` district-month rows; class support: `Low=1,610`, `Moderate=531`, `Elevated=631`)
2. **Spatial 5-Fold `GroupKFold`:**
   - Grouped strictly by `district_id` across all `9,240` rows so validation folds test generalization to completely unseen districts.

---

## 4. Measured Model Comparison (`model_version = v1.0.0`)

### A. Temporal Holdout (`2024–2026`, `n = 2,772`)
| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `DummyClassifier` (`most_frequent`) | `0.5808` | `0.1936` | `0.3333` | `0.2449` | `0.4268` |
| `DecisionTreeClassifier` (`max_depth=6`, balanced) | `0.6937` | `0.5959` | `0.5993` | `0.5971` | `0.6894` |
| **`RandomForestClassifier`** (`n_estimators=200`, `max_depth=8`, balanced) | **`0.7146`** | **`0.6119`** | **`0.6177`** | **`0.6126`** | **`0.7053`** |

#### Random Forest Per-Class Breakdown (Temporal Holdout)
| Activity Tier | Precision | Recall | F1-Score | Support |
| :--- | ---: | ---: | ---: | ---: |
| `Low` (`0` incidents) | `0.8313` | `0.8571` | `0.8440` | `1,610` |
| `Moderate` (`1–2` incidents) | `0.3527` | `0.2750` | `0.3090` | `531` |
| `Elevated` (`3+` incidents) | `0.6519` | `0.7211` | `0.6847` | `631` |

### B. Spatial 5-Fold `GroupKFold` (Unseen Districts, `n = 9,240`)
| Model | Mean Accuracy (± Std) | Mean Macro F1 (± Std) |
| :--- | ---: | ---: |
| `DummyClassifier` (`most_frequent`) | `0.7079 ± 0.0095` | `0.2763 ± 0.0022` |
| `DecisionTreeClassifier` | `0.6693 ± 0.0214` | `0.5540 ± 0.0106` |
| **`RandomForestClassifier`** | **`0.7056 ± 0.0162`** | **`0.5824 ± 0.0183`** |

> **Interpretation:** Both tree models substantially outperform the majority baseline in Macro-F1 (`+0.368` on temporal holdout; `+0.306` on spatial GroupKFold). The `Moderate (1–2)` tier remains the hardest class (`F1 = 0.309`) because small localized events sit close to both the `0` and `3+` thresholds and reporting volume increased during `2024–2026`.

---

## 5. Top Contributing Features (Random Forest `v1.0.0`)
| Rank | Feature | MDI Importance | Permutation Importance (Macro-F1) |
| ---: | :--- | ---: | ---: |
| 1 | `is_monsoon` | `0.1889` | `0.0158` |
| 2 | `prev_same_month_avg` | `0.1573` | `0.0103` |
| 3 | `month` | `0.1314` | `0.0055` |
| 4 | `month_cos` | `0.1201` | `0.0163` |
| 5 | `month_sin` | `0.1128` | `0.0041` |
| 6 | `prev_same_month_last_yr` | `0.0460` | `-0.0052` |
| 7 | `mean_elev` | `0.0342` | `0.0103` |
| 8 | `prev_1m` | `0.0338` | `0.0060` |
| 9 | `prev_12m` | `0.0335` | `0.0060` |
| 10 | `prev_3m` | `0.0288` | `0.0130` |

## 6. Generated Reports & Artifacts
- EDA & Evaluation Plots: `reports/figures/01_disaster_type_distribution.png` through `07_feature_importance.png`
- Persisted Model Artifacts: `ml/artifacts/model_v1.0.0.joblib`, `ml/artifacts/decision_tree_v1.0.0.joblib`, `ml/artifacts/model_metadata_v1.0.0.json`, `ml/artifacts/district_feature_baselines_v1.0.0.json`

## 7. Data Required for True Short-Term Disaster Forecasting
To advance beyond historical activity tier modeling toward operational short-term risk forecasting, future work would require:
1. Historical daily gridded/station rainfall (`mm/day`, antecedent 3-day/7-day accumulation) aligned across all 77 districts for 2015–2026.
2. Soil moisture, slope/aspect/lithology rasters (DEM-derived terrain susceptibility), and land-cover layers.
3. Hydrological upstream-downstream river discharge time series.
