# Project 04: MAANG SEC Financial Lakehouse + Governed NL2SQL Copilot

## Architecture & Highlights
- **Official Data Source (`etl/fetch_sec_edgar.py`):** Pulls live 10-K XBRL Company Facts from `data.sec.gov` (compliant `User-Agent`, `0.28s` pacing, local JSON cache) for **AAPL, MSFT, GOOGL, AMZN, META, NVDA, NFLX, TSLA** (FY2019–FY2025).
- **Databricks Semantic Layer (`sql/01_sec_medallion_and_metric_view.sql`):** Unity Catalog Metric View (`mv_maang_financial_kpis`) + published Lakeview Dashboard (`Portfolio: MAANG Financial Intelligence & AI CapEx Tracker`).
- **Governed NL2SQL Engine (`copilot/nl2sql_engine.py`):**
  - Compiles executive natural-language questions against `semantic/maang_metrics_contract.yaml`.
  - Enforces strict read-only SQL guardrails via `sqlparse` AST + regex allowlisting (blocks DDL/DML/multi-statement injection).
  - Grounds every numeric citation directly in executed query rows (zero hallucination).
