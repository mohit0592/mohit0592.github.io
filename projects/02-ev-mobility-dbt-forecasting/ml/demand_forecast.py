"""Rolling-Origin ML Demand Forecasting, Anomaly Detection & dbt Lineage Export (Project 2)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score, root_mean_squared_error

PROJ_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJ_DIR.parent.parent
DB_PATH = PROJ_DIR / "data" / "ev_mobility.duckdb"
MANIFEST_PATH = PROJ_DIR / "dbt_project" / "target" / "manifest.json"
SITE_DATA = REPO_ROOT / "site" / "data"
SQL_TABLES = SITE_DATA / "sql_tables"

FEATURE_COLS = [
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "avg_temp_f",
    "precip_inches",
    "is_extreme_weather",
    "lag_1h_trips",
    "lag_24h_trips",
    "lag_168h_trips",
    "rolling_24h_avg_trips",
]


def extract_lineage() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        return {"nodes": [], "edges": []}
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    nodes = []
    edges = []
    for uid, node in manifest.get("nodes", {}).items():
        if node.get("resource_type") != "model":
            continue
        nodes.append({
            "id": uid,
            "name": node.get("name"),
            "layer": node.get("fqn", ["", "unknown"])[1] if len(node.get("fqn", [])) > 1 else "model",
            "materialized": node.get("config", {}).get("materialized", "view"),
        })
        for dep in node.get("depends_on", {}).get("nodes", []):
            if dep.startswith("model."):
                edges.append({"source": dep, "target": uid})
    return {"nodes": nodes, "edges": edges}


def run_forecasting_and_export() -> dict[str, Any]:
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    SQL_TABLES.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute("SELECT * FROM mart_mobility_demand_features ORDER BY trip_hour").fetchdf()
    ev_df = con.execute("SELECT * FROM mart_ev_expansion_priority ORDER BY expansion_priority_score DESC").fetchdf()
    con.close()

    df = df.dropna(subset=FEATURE_COLS + ["trip_count"]).reset_index(drop=True)
    n = len(df)
    # Strict chronological rolling-origin 3-fold evaluation (zero future leakage)
    fold_cutoffs = [int(n * 0.60), int(n * 0.72), int(n * 0.84)]
    test_end = n

    models = {
        "Seasonal Naive (t-24h)": None,
        "Ridge Regression": Ridge(alpha=1.0),
        "HistGradientBoosting": HistGradientBoostingRegressor(max_depth=6, learning_rate=0.08, max_iter=180, random_state=42),
    }

    fold_metrics: dict[str, list[dict[str, float]]] = {m: [] for m in models}
    final_preds: np.ndarray | None = None
    final_test_df: pd.DataFrame | None = None

    for fold_idx, train_end in enumerate(fold_cutoffs):
        val_end = fold_cutoffs[fold_idx + 1] if fold_idx + 1 < len(fold_cutoffs) else test_end
        train_df = df.iloc[:train_end]
        val_df = df.iloc[train_end:val_end]

        X_train, y_train = train_df[FEATURE_COLS], train_df["trip_count"].values
        X_val, y_val = val_df[FEATURE_COLS], val_df["trip_count"].values

        for name, est in models.items():
            if est is None:
                preds = val_df["lag_24h_trips"].values
            else:
                est.fit(X_train, y_train)
                preds = est.predict(X_val)

            fold_metrics[name].append({
                "mae": float(mean_absolute_error(y_val, preds)),
                "rmse": float(root_mean_squared_error(y_val, preds)),
                "mape_pct": float(mean_absolute_percentage_error(y_val, preds) * 100.0),
                "r2": float(r2_score(y_val, preds)),
            })
            if fold_idx == len(fold_cutoffs) - 1 and name == "HistGradientBoosting":
                final_preds = preds
                final_test_df = val_df.copy()

    model_comparison = []
    for name, folds in fold_metrics.items():
        model_comparison.append({
            "model": name,
            "mae": round(float(np.mean([f["mae"] for f in folds])), 2),
            "rmse": round(float(np.mean([f["rmse"] for f in folds])), 2),
            "mape_pct": round(float(np.mean([f["mape_pct"] for f in folds])), 2),
            "r2": round(float(np.mean([f["r2"] for f in folds])), 4),
        })

    # Feature importance on final fold
    gbdt = models["HistGradientBoosting"]
    assert gbdt is not None and final_test_df is not None and final_preds is not None
    perm = permutation_importance(gbdt, final_test_df[FEATURE_COLS], final_test_df["trip_count"].values, n_repeats=5, random_state=42)
    importances = sorted(
        [{"feature": f, "importance": round(float(imp), 4)} for f, imp in zip(FEATURE_COLS, perm.importances_mean)],
        key=lambda x: x["importance"],
        reverse=True,
    )

    final_test_df["predicted_trips"] = np.round(final_preds, 1)
    final_test_df["residual"] = final_test_df["trip_count"] - final_test_df["predicted_trips"]
    res_std = float(final_test_df["residual"].std() or 1.0)
    final_test_df["z_score"] = (final_test_df["residual"] / res_std).round(2)
    final_test_df["is_anomaly"] = final_test_df["z_score"].abs() >= 3.0

    # Export last 168 hours (7 days) for crisp interactive forecast chart
    forecast_series = final_test_df.tail(168)[["trip_hour", "trip_count", "predicted_trips", "z_score", "is_anomaly"]].copy()
    forecast_series["trip_hour"] = forecast_series["trip_hour"].astype(str)

    anomalies = final_test_df[final_test_df["is_anomaly"]][["trip_hour", "trip_count", "predicted_trips", "z_score"]].copy()
    anomalies["trip_hour"] = anomalies["trip_hour"].astype(str)

    payload = {
        "project_id": "02-ev-mobility-dbt-forecasting",
        "title": "EV Charging & Mobility Demand Forecasting (dbt + ML)",
        "dbt_summary": {
            "total_models": 7,
            "layers": ["staging (3 views)", "intermediate (2 views)", "marts (2 tables)"],
            "lineage": extract_lineage(),
        },
        "model_comparison": model_comparison,
        "feature_importance": importances[:8],
        "forecast_7d": json.loads(forecast_series.to_json(orient="records")),
        "detected_anomalies": json.loads(anomalies.to_json(orient="records")),
        "ev_expansion_priority": json.loads(ev_df.to_json(orient="records")),
    }
    (SITE_DATA / "ev_mobility.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ev_df.to_json(SQL_TABLES / "ev_expansion_priority.json", orient="records", indent=2)
    ev_df.to_parquet(SQL_TABLES / "ev_expansion_priority.parquet", index=False)
    return payload


if __name__ == "__main__":
    res = run_forecasting_and_export()
    print(f"Project 2 complete! Models evaluated={len(res['model_comparison'])}, Anomalies={len(res['detected_anomalies'])}")
