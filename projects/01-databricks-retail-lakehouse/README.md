# Project 01: Enterprise Retail & Supply Chain Lakehouse (Databricks Medallion + Metric Views)

## Business Problem & Architecture
Modern retail & supply chain teams struggle with conflicting KPI definitions across regions, silent data-quality regressions, and lost customer-segment history. This project implements a full **Bronze → Silver → Gold** Delta Lake architecture on Databricks Unity Catalog:

- **Bronze (`sql/01_bronze.sql`):** Raw ingestion from `samples.tpch_sf1` + `databricks_simulated_retail_customer_data.v01` with ingestion lineage metadata (`_ingested_at`, `_source_table`, `_batch_id`).
- **Silver (`sql/02_silver_dq_scd2.sql`):**
  - Explicit **Data Quality Quarantine** (`silver_dq_quarantine`) isolating discount/SLA anomalies before downstream consumption.
  - **SCD Type 2 Customer Dimension** (`dim_customer_scd2`) using SHA-256 `record_hash`, `effective_from`, `effective_to`, `is_current`, and incremental Delta `MERGE`.
- **Gold (`sql/03_gold_star_schema.sql`):** Governed Star Schema (`fact_order_lines`, `dim_product`, `dim_geography`) + Executive Marts (`mart_monthly_kpis`, `mart_supply_chain_sla`, `mart_cohort_retention`) with full Unity Catalog `COMMENT`s for AI/BI Genie.
- **Semantic Layer (`sql/04_metric_view.sql`):** Unity Catalog Metric View (`workspace.portfolio_retail_gold.mv_retail_executive_kpis`) using `WITH METRICS LANGUAGE YAML` and `MEASURE()`.
- **BI Layer (`databricks/retail_lakehouse.lvdash.json`):** Published Databricks AI/BI Lakeview Dashboard (`01f1ff786dd81950b4af38dc67e36e47`).

## Run Locally
```powershell
.venv\Scripts\python.exe projects/01-databricks-retail-lakehouse/run_pipeline.py
```
