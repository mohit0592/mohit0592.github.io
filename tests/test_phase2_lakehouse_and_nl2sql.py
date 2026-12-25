"""Tests for Phase 2 projects (Retail Lakehouse, SEC NL2SQL Copilot, Multi-AI FinOps)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DATA = REPO_ROOT / "site" / "data"


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_project1_retail_gold_integrity() -> None:
    data = json.loads((SITE_DATA / "retail_gold.json").read_text(encoding="utf-8"))
    counts = data["pipeline_counts"]
    assert counts["bronze_orders"] > 0
    assert counts["silver_lines"] > 0
    assert counts["dq_quarantined"] > 0
    assert counts["scd2_closed_versions"] > 0
    assert len(data["cohort_retention"]) > 0
    assert any(row["return_rate_pct"] > 0 for row in data["monthly_kpis"])


def test_project4_nl2sql_guardrails_and_sec_data() -> None:
    nl2sql = _load_module(
        "nl2sql_engine",
        "projects/04-sec-genai-financial-lakehouse/copilot/nl2sql_engine.py",
    )
    ok_select, _ = nl2sql.validate_readonly_sql("SELECT ticker, revenue_busd FROM fact_maang_financials")
    assert ok_select is True

    for bad_sql in (
        "DROP TABLE fact_maang_financials;",
        "DELETE FROM fact_maang_financials;",
        "SELECT * FROM fact_maang_financials; DROP TABLE fact_maang_financials;",
        "SELECT * FROM secret_users;",
    ):
        ok, _ = nl2sql.validate_readonly_sql(bad_sql)
        assert ok is False, f"Guardrail failed to block: {bad_sql}"

    sec_path = SITE_DATA / "sec_financials.json"
    if sec_path.exists():
        sec = json.loads(sec_path.read_text(encoding="utf-8"))
        assert sec["company_count"] == 8
        assert sec["row_count"] >= 40
        assert len(sec["nl2sql_traces"]) >= 8
        assert sec["guardrail_demo_blocked"]["verified"] is False


def test_project5_finops_integrity() -> None:
    data = json.loads((SITE_DATA / "ai_finops.json").read_text(encoding="utf-8"))
    assert data["summary"]["actual_cost_usd"] == 0.0
    assert data["summary"]["total_runs"] >= 1
    assert len(data["pareto_strategies"]) >= 4
