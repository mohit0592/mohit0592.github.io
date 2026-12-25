"""Tests for Phase 3 projects (dbt EV/Mobility, Streaming CUPED A/B + Churn ML, US Tech Labor BI)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DATA = REPO_ROOT / "site" / "data"


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_project2_dbt_and_ml_beats_naive() -> None:
    data = json.loads((SITE_DATA / "ev_mobility.json").read_text(encoding="utf-8"))
    assert data["dbt_summary"]["total_models"] == 7
    assert len(data["dbt_summary"]["lineage"]["nodes"]) == 7
    by_model = {m["model"]: m for m in data["model_comparison"]}
    assert by_model["HistGradientBoosting"]["rmse"] < by_model["Seasonal Naive (t-24h)"]["rmse"]
    assert len(data["detected_anomalies"]) >= 1
    assert len(data["ev_expansion_priority"]) >= 10


def test_project3_cuped_reduces_variance_and_srm_works() -> None:
    p3 = _load_module("p3", "projects/03-streaming-ab-experimentation-churn/run_pipeline.py")
    df = p3.generate_streaming_users(n_users=4000, seed=7)
    res = p3.run_ab_experiment(df)
    assert res["srm_check"]["srm_detected"] is False
    pm = res["primary_metric_watch_mins"]
    assert pm["variance_reduction_pct"] > 25.0
    assert abs(pm["cuped_lift"] - pm["raw_lift"]) < 5.0

    # Skewed 60/40 split must trigger SRM alert
    skewed = pd.concat([df[df["variant"] == "control"].iloc[:1200], df[df["variant"] == "treatment"].iloc[:800]])
    res_skewed = p3.run_ab_experiment(skewed)
    assert res_skewed["srm_check"]["srm_detected"] is True

    # JSON export integrity
    exported = json.loads((SITE_DATA / "streaming_ab_churn.json").read_text(encoding="utf-8"))
    assert exported["churn_ml"]["models"][1]["roc_auc"] > 0.70


def test_project6_entity_resolution_no_false_positives() -> None:
    p6 = _load_module("p6", "projects/06-us-tech-labor-market-bi/etl/build_labor_market.py")
    assert p6.resolve_canonical_company("Amazon Web Services Inc.") == "Amazon"
    assert p6.resolve_canonical_company("Waymo LLC") == "Google"
    assert p6.resolve_canonical_company("Meta Platforms, Inc.") == "Meta"
    # Unrelated company containing 'visa' or partial string shouldn't falsely match Amazon/Google
    assert p6.resolve_canonical_company("Advisor Group LLC") == "Advisor Group LLC"

    exported = json.loads((SITE_DATA / "us_tech_labor.json").read_text(encoding="utf-8"))
    assert exported["resolved_companies_count"] >= 15
