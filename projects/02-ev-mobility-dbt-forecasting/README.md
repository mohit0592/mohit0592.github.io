# Project 02: EV Charging & Mobility Demand Forecasting (`dbt` + Rolling-Origin ML)

## Overview
Production **dbt-duckdb** Analytics Engineering warehouse + rolling-origin Machine Learning forecasting & anomaly detection:
- **dbt Models (`dbt_project/models/`):** `staging` (`stg_ev_stations`, `stg_mobility_trips`, `stg_weather_daily`) → `intermediate` (`int_hourly_mobility_weather`, `int_ev_metro_density`) → `marts` (`mart_mobility_demand_features`, `mart_ev_expansion_priority`).
- **Automated Data Quality:** `not_null` / `unique` schema tests + singular SQL assertions (`assert_non_negative_demand.sql`, `assert_valid_ev_utilization.sql`) executed via `dbt build`.
- **Zero-Leakage ML (`ml/demand_forecast.py`):** 3-fold chronological rolling-origin cross-validation comparing Seasonal Naive vs Ridge Regression vs HistGradientBoostingRegressor + z-score anomaly detection.
