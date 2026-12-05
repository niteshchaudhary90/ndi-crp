"""Leakage-free ML training and validation pipeline (Decision Tree vs Random Forest)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from ml.config import (
    FIGURES_DIR,
    ML_ARTIFACTS_DIR,
    MODEL_VERSION,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    ensure_directories,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ndi_crp.train")

ACTIVITY_LABELS: dict[int, str] = {
    0: "Low",
    1: "Moderate",
    2: "Elevated",
}

NUMERIC_FEATURES: list[str] = [
    "month",
    "is_monsoon",
    "month_sin",
    "month_cos",
    "centroid_lat",
    "centroid_lon",
    "mean_elev",
    "rain_stations",
    "river_stations",
    "prev_1m",
    "prev_3m",
    "prev_12m",
    "prev_same_month_avg",
    "prev_same_month_last_yr",
]

CATEGORICAL_FEATURES: list[str] = ["province_name"]
ALL_FEATURES: list[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build_district_month_panel(
    incidents_df: pd.DataFrame,
    districts_df: pd.DataFrame,
    stations_df: pd.DataFrame,
    start_ym: str = "2016-01",
    end_ym: str | None = None,
    min_year: int = 2017,
) -> pd.DataFrame:
    """Build a strictly lagged district-month panel dataset without temporal leakage."""
    inc = incidents_df.copy()
    inc["event_date"] = pd.to_datetime(inc["event_date"])
    inc["ym"] = inc["event_date"].dt.to_period("M")

    if end_ym is None:
        max_period = inc["ym"].max()
        end_ym = str(max_period)

    if stations_df.empty:
        st_stats = pd.DataFrame(columns=["district_id", "mean_elev", "rain_stations", "river_stations"])
    else:
        st_stats = (
            stations_df.groupby("district_id")
            .agg(
                mean_elev=("elevation_m", "mean"),
                rain_stations=("measurement_type", lambda s: int((s == "rain_station").sum())),
                river_stations=("measurement_type", lambda s: int((s == "river_station").sum())),
            )
            .reset_index()
        )

    periods = pd.period_range(start_ym, end_ym, freq="M")
    district_ids = sorted(districts_df["district_id"].dropna().astype(int).unique())
    panel = pd.MultiIndex.from_product([district_ids, periods], names=["district_id", "ym"]).to_frame(index=False)

    counts = inc.groupby(["district_id", "ym"]).size().rename("incident_count").reset_index()
    panel = panel.merge(counts, on=["district_id", "ym"], how="left")
    panel["incident_count"] = panel["incident_count"].fillna(0).astype(int)
    panel["year"] = panel["ym"].dt.year
    panel["month"] = panel["ym"].dt.month
    panel = panel.sort_values(["district_id", "ym"]).reset_index(drop=True)

    # Strictly lagged historical counts (shifted by 1 month so current month never leaks)
    grp = panel.groupby("district_id")["incident_count"]
    panel["prev_1m"] = grp.shift(1).fillna(0.0)
    panel["prev_3m"] = grp.transform(lambda s: s.shift(1).rolling(3, min_periods=1).sum()).fillna(0.0)
    panel["prev_12m"] = grp.transform(lambda s: s.shift(1).rolling(12, min_periods=1).sum()).fillna(0.0)
    panel["prev_same_month_avg"] = (
        panel.groupby(["district_id", "month"])["incident_count"]
        .transform(lambda s: s.shift(1).expanding().mean())
        .fillna(0.0)
    )
    panel["prev_same_month_last_yr"] = (
        panel.groupby(["district_id", "month"])["incident_count"].shift(1).fillna(0.0)
    )

    dist_cols = ["district_id", "name_en", "province_name", "centroid_lat", "centroid_lon"]
    panel = panel.merge(districts_df[dist_cols], on="district_id", how="left")
    panel = panel.merge(st_stats, on="district_id", how="left")
    panel["mean_elev"] = pd.to_numeric(panel["mean_elev"], errors="coerce")
    panel["rain_stations"] = pd.to_numeric(panel["rain_stations"], errors="coerce").fillna(0.0)
    panel["river_stations"] = pd.to_numeric(panel["river_stations"], errors="coerce").fillna(0.0)
    panel["is_monsoon"] = panel["month"].isin([6, 7, 8, 9]).astype(int)
    panel["month_sin"] = np.sin(2.0 * np.pi * panel["month"] / 12.0)
    panel["month_cos"] = np.cos(2.0 * np.pi * panel["month"] / 12.0)

    panel["activity_tier"] = np.where(
        panel["incident_count"] == 0,
        0,
        np.where(panel["incident_count"] <= 2, 1, 2),
    )

    panel = panel[panel["year"] >= min_year].reset_index(drop=True)
    return panel


def build_model_pipeline(estimator: Any) -> Pipeline:
    """Create a Scikit-learn Pipeline combining preprocessing and classifier."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )
    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", estimator)])


def evaluate_classifier(
    name: str,
    pipeline: Pipeline,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    full_df: pd.DataFrame,
) -> tuple[Pipeline, dict[str, Any], np.ndarray]:
    """Fit on training split and evaluate on both temporal holdout and spatial GroupKFold."""
    X_train, y_train = train_df[ALL_FEATURES], train_df["activity_tier"]
    X_test, y_test = test_df[ALL_FEATURES], test_df["activity_tier"]

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2])
    report_dict = classification_report(
        y_test,
        y_pred,
        labels=[0, 1, 2],
        target_names=[ACTIVITY_LABELS[i] for i in (0, 1, 2)],
        output_dict=True,
        zero_division=0,
    )

    gkf = GroupKFold(n_splits=5)
    cv_scores = cross_validate(
        pipeline,
        full_df[ALL_FEATURES],
        full_df["activity_tier"],
        groups=full_df["district_id"],
        cv=gkf,
        scoring=["accuracy", "f1_macro"],
    )

    metrics = {
        "model_name": name,
        "temporal_holdout": {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "f1_macro": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "f1_weighted": round(float(f1_score(y_test, y_pred, average="weighted", zero_division=0)), 4),
            "confusion_matrix": cm.tolist(),
            "classification_report": report_dict,
        },
        "spatial_group_kfold_5": {
            "accuracy_mean": round(float(cv_scores["test_accuracy"].mean()), 4),
            "accuracy_std": round(float(cv_scores["test_accuracy"].std()), 4),
            "f1_macro_mean": round(float(cv_scores["test_f1_macro"].mean()), 4),
            "f1_macro_std": round(float(cv_scores["test_f1_macro"].std()), 4),
        },
    }
    return pipeline, metrics, cm


def compute_feature_importance_summary(
    pipeline: Pipeline,
    test_df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Extract aggregated model impurity importance and test-set permutation importance."""
    pre = pipeline.named_steps["preprocessor"]
    clf = pipeline.named_steps["classifier"]
    transformed_names = pre.get_feature_names_out()

    raw_importances = getattr(clf, "feature_importances_", np.zeros(len(transformed_names)))
    grouped_mdi: dict[str, float] = {feat: 0.0 for feat in ALL_FEATURES}
    for t_name, imp_val in zip(transformed_names, raw_importances):
        if t_name.startswith("num__"):
            base_feat = t_name.replace("num__", "", 1)
            grouped_mdi[base_feat] = float(imp_val)
        elif t_name.startswith("cat__province_name"):
            grouped_mdi["province_name"] += float(imp_val)

    perm = permutation_importance(
        pipeline,
        test_df[ALL_FEATURES],
        test_df["activity_tier"],
        n_repeats=5,
        random_state=RANDOM_SEED,
        scoring="f1_macro",
    )

    summary = []
    for idx, feat in enumerate(ALL_FEATURES):
        summary.append(
            {
                "feature": feat,
                "mdi_importance": round(float(grouped_mdi.get(feat, 0.0)), 4),
                "permutation_importance_f1": round(float(perm.importances_mean[idx]), 4),
                "permutation_std": round(float(perm.importances_std[idx]), 4),
            }
        )
    summary.sort(key=lambda item: item["mdi_importance"], reverse=True)
    return summary


def save_evaluation_plots(
    dt_cm: np.ndarray,
    rf_cm: np.ndarray,
    feature_importances: list[dict[str, Any]],
    figures_dir: Path,
) -> None:
    """Save side-by-side confusion matrices and feature importance charts."""
    labels = [ACTIVITY_LABELS[i] for i in (0, 1, 2)]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, cm, title in [
        (axes[0], dt_cm, "Decision Tree (Temporal Holdout 2024-2026)"),
        (axes[1], rf_cm, "Random Forest (Temporal Holdout 2024-2026)"),
    ]:
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(3), labels=labels)
        ax.set_yticks(range(3), labels=labels)
        ax.set_xlabel("Predicted Tier")
        ax.set_ylabel("Actual Historical Tier")
        ax.set_title(title, fontsize=11, fontweight="bold")
        for r in range(3):
            for c in range(3):
                val = int(cm[r, c])
                ax.text(c, r, f"{val}", ha="center", va="center", color="white" if val > cm.max() / 2 else "black", fontweight="bold")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(figures_dir / "06_confusion_matrices.png", dpi=150)
    plt.close(fig)

    top_feats = sorted(feature_importances, key=lambda x: x["mdi_importance"], reverse=True)[:12]
    top_feats_rev = list(reversed(top_feats))
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(
        [f["feature"] for f in top_feats_rev],
        [f["mdi_importance"] for f in top_feats_rev],
        color="#0f766e",
    )
    ax.set_title("Random Forest Feature Importance (MDI, Leakage-Free Features)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Normalized Importance")
    fig.tight_layout()
    fig.savefig(figures_dir / "07_feature_importance.png", dpi=150)
    plt.close(fig)


def build_district_baselines(panel_df: pd.DataFrame) -> dict[str, Any]:
    """Compute per-district latest baseline features and training medians for inference."""
    medians = {
        col: float(panel_df[col].median())
        for col in NUMERIC_FEATURES
        if pd.notna(panel_df[col].median())
    }
    medians["province_name"] = str(panel_df["province_name"].mode().iloc[0])

    districts_payload: dict[str, Any] = {}
    for dist_id, grp in panel_df.groupby("district_id"):
        grp_sorted = grp.sort_values("ym")
        latest = grp_sorted.iloc[-1]
        month_avgs = {
            str(int(m)): round(float(m_grp["incident_count"].mean()), 4)
            for m, m_grp in grp_sorted.groupby("month")
        }
        month_last_yr = {
            str(int(m)): float(m_grp.iloc[-1]["incident_count"])
            for m, m_grp in grp_sorted.groupby("month")
        }
        districts_payload[str(int(dist_id))] = {
            "district_id": int(dist_id),
            "district_name": str(latest["name_en"]),
            "province_name": str(latest["province_name"]),
            "centroid_lat": float(latest["centroid_lat"]),
            "centroid_lon": float(latest["centroid_lon"]),
            "mean_elev": float(latest["mean_elev"]) if pd.notna(latest["mean_elev"]) else medians["mean_elev"],
            "rain_stations": float(latest["rain_stations"]),
            "river_stations": float(latest["river_stations"]),
            "recent_1m_incidents": float(grp_sorted["incident_count"].tail(1).sum()),
            "recent_3m_incidents": float(grp_sorted["incident_count"].tail(3).sum()),
            "recent_12m_incidents": float(grp_sorted["incident_count"].tail(12).sum()),
            "month_historical_avgs": month_avgs,
            "month_last_year_counts": month_last_yr,
        }

    return {
        "feature_medians": medians,
        "districts": districts_payload,
    }


def run_training(
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifacts_dir: Path = ML_ARTIFACTS_DIR,
    figures_dir: Path = FIGURES_DIR,
    model_version: str = MODEL_VERSION,
) -> dict[str, Any]:
    """Train, validate, compare, and persist Decision Tree & Random Forest models."""
    ensure_directories()
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    inc_df = pd.read_csv(processed_dir / "incidents_cleaned.csv")
    dist_df = pd.read_csv(processed_dir / "districts.csv")
    stations_df = pd.read_csv(processed_dir / "environmental_stations.csv")

    panel_df = build_district_month_panel(inc_df, dist_df, stations_df)
    train_df = panel_df[panel_df["year"] <= 2023].copy()
    test_df = panel_df[panel_df["year"] >= 2024].copy()

    dummy_pipe = build_model_pipeline(DummyClassifier(strategy="most_frequent"))
    dt_pipe = build_model_pipeline(
        DecisionTreeClassifier(
            max_depth=6,
            min_samples_leaf=20,
            class_weight="balanced",
            random_state=RANDOM_SEED,
        )
    )
    rf_pipe = build_model_pipeline(
        RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=10,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        )
    )

    _, dummy_metrics, _ = evaluate_classifier("DummyMostFrequent", dummy_pipe, train_df, test_df, panel_df)
    dt_pipe, dt_metrics, dt_cm = evaluate_classifier("DecisionTreeClassifier", dt_pipe, train_df, test_df, panel_df)
    rf_pipe, rf_metrics, rf_cm = evaluate_classifier("RandomForestClassifier", rf_pipe, train_df, test_df, panel_df)

    # Select champion based on temporal Macro-F1
    if rf_metrics["temporal_holdout"]["f1_macro"] >= dt_metrics["temporal_holdout"]["f1_macro"]:
        champion_name = "RandomForestClassifier"
        champion_pipe = rf_pipe
    else:
        champion_name = "DecisionTreeClassifier"
        champion_pipe = dt_pipe

    feat_importances = compute_feature_importance_summary(rf_pipe, test_df)
    save_evaluation_plots(dt_cm, rf_cm, feat_importances, figures_dir)

    champion_path = artifacts_dir / f"model_{model_version}.joblib"
    dt_path = artifacts_dir / f"decision_tree_{model_version}.joblib"
    joblib.dump(champion_pipe, champion_path)
    joblib.dump(dt_pipe, dt_path)

    baselines = build_district_baselines(panel_df)
    baselines_path = artifacts_dir / f"district_feature_baselines_{model_version}.json"
    baselines_path.write_text(json.dumps(baselines, indent=2), encoding="utf-8")

    metadata = {
        "model_version": model_version,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "selected_model": champion_name,
        "task_definition": (
            "Experimental 3-class District-Month Historical Incident Activity Tier classification "
            "(Low=0, Moderate=1-2, Elevated=3+ reported incidents) using strictly lagged pre-month features."
        ),
        "class_labels": {str(k): v for k, v in ACTIVITY_LABELS.items()},
        "features": {
            "numeric": NUMERIC_FEATURES,
            "categorical": CATEGORICAL_FEATURES,
        },
        "dataset_summary": {
            "panel_rows_total": int(len(panel_df)),
            "train_rows_2017_2023": int(len(train_df)),
            "test_rows_2024_2026": int(len(test_df)),
            "districts_covered": int(panel_df["district_id"].nunique()),
            "class_distribution": {
                ACTIVITY_LABELS[int(k)]: int(v)
                for k, v in panel_df["activity_tier"].value_counts().sort_index().items()
            },
        },
        "evaluation": {
            "dummy_baseline": dummy_metrics,
            "decision_tree": dt_metrics,
            "random_forest": rf_metrics,
        },
        "feature_importance": feat_importances,
        "limitations": [
            "Trained on reported historical BIPAD incidents (presence-only reporting bias; rural minor events may be under-reported).",
            "Does not use real-time rainfall forecasts, soil saturation, or slope geotechnical maps.",
            "Outputs represent historical seasonal/district activity patterns, NOT an official disaster probability or emergency warning.",
        ],
        "artifacts": {
            "champion_model": str(champion_path),
            "decision_tree_model": str(dt_path),
            "baselines": str(baselines_path),
        },
    }

    meta_path = artifacts_dir / f"model_metadata_{model_version}.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Training complete. Selected model: %s | Saved to %s", champion_name, champion_path)
    return metadata


if __name__ == "__main__":
    result = run_training()
    print(json.dumps(result["evaluation"], indent=2))
