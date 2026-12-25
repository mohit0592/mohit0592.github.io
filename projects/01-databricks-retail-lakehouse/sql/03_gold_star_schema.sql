CREATE SCHEMA IF NOT EXISTS workspace.portfolio_retail_gold
COMMENT 'Gold governed star schema, Genie-ready dimensions, and executive marts';

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.dim_product
COMMENT 'Conformed product dimension with brand and category attributes for Genie/BI' AS
SELECT
  p_partkey AS product_key,
  p_name AS product_name,
  p_mfgr AS manufacturer,
  p_brand AS brand,
  SPLIT(p_type, ' ')[0] AS category_tier,
  p_type AS product_type,
  p_size AS package_size,
  CAST(p_retailprice AS DOUBLE) AS list_price
FROM workspace.portfolio_retail_bronze.raw_parts;

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.dim_geography
COMMENT 'Conformed nation and region hierarchy for executive slicing' AS
SELECT
  n_nationkey AS nation_key,
  nation_name,
  region_name
FROM workspace.portfolio_retail_bronze.raw_nations;

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.fact_order_lines
COMMENT 'Gold order-line fact table joined to current SCD2 customer, product, and region' AS
SELECT
  s.order_key,
  s.line_number,
  c.customer_sk,
  s.customer_key,
  c.market_segment,
  g.region_name,
  g.nation_name,
  p.brand,
  p.category_tier,
  s.order_date,
  s.order_month,
  s.order_priority,
  s.ship_mode,
  s.return_flag,
  s.is_on_time,
  s.sla_variance_days,
  s.quantity,
  s.gross_revenue,
  s.net_revenue,
  s.total_billed_amount,
  s.discount_rate
FROM workspace.portfolio_retail_silver.silver_order_lines s
INNER JOIN workspace.portfolio_retail_silver.dim_customer_scd2 c
  ON s.customer_key = c.customer_key AND c.is_current = TRUE
INNER JOIN workspace.portfolio_retail_gold.dim_product p
  ON s.product_key = p.product_key
INNER JOIN workspace.portfolio_retail_gold.dim_geography g
  ON c.nation_key = g.nation_key;

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.mart_monthly_kpis
COMMENT 'Monthly executive retail KPIs: revenue, orders, on-time SLA, return rate, AOV' AS
SELECT
  CAST(DATE_FORMAT(order_month, 'yyyy-MM-dd') AS STRING) AS order_month,
  region_name,
  market_segment,
  COUNT(DISTINCT order_key) AS total_orders,
  COUNT(*) AS total_line_items,
  ROUND(SUM(net_revenue) / 1e6, 3) AS net_revenue_musd,
  ROUND(SUM(gross_revenue) / 1e6, 3) AS gross_revenue_musd,
  ROUND(AVG(discount_rate) * 100.0, 2) AS avg_discount_pct,
  ROUND(AVG(is_on_time) * 100.0, 2) AS on_time_sla_pct,
  ROUND(AVG(CASE WHEN return_flag = 'R' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS return_rate_pct
FROM workspace.portfolio_retail_gold.fact_order_lines
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.mart_supply_chain_sla
COMMENT 'Supply chain carrier & shipping mode SLA performance mart' AS
SELECT
  ship_mode,
  region_name,
  COUNT(*) AS shipments,
  ROUND(AVG(is_on_time) * 100.0, 2) AS on_time_pct,
  ROUND(AVG(sla_variance_days), 2) AS avg_sla_variance_days,
  ROUND(SUM(net_revenue) / 1e6, 3) AS net_revenue_musd
FROM workspace.portfolio_retail_gold.fact_order_lines
GROUP BY 1, 2;

CREATE OR REPLACE TABLE workspace.portfolio_retail_gold.mart_cohort_retention
COMMENT 'Customer first-order cohort retention across subsequent quarters' AS
WITH first_orders AS (
  SELECT customer_key, DATE_TRUNC('quarter', MIN(order_date)) AS cohort_quarter
  FROM workspace.portfolio_retail_gold.fact_order_lines
  GROUP BY customer_key
),
activity AS (
  SELECT DISTINCT
    f.customer_key,
    fo.cohort_quarter,
    CAST(MONTHS_BETWEEN(DATE_TRUNC('quarter', f.order_date), fo.cohort_quarter) / 3 AS INT) AS quarter_offset
  FROM workspace.portfolio_retail_gold.fact_order_lines f
  JOIN first_orders fo ON f.customer_key = fo.customer_key
),
cohort_sizes AS (
  SELECT cohort_quarter, COUNT(DISTINCT customer_key) AS cohort_customers
  FROM first_orders
  GROUP BY cohort_quarter
)
SELECT
  CAST(DATE_FORMAT(a.cohort_quarter, 'yyyy-MM-dd') AS STRING) AS cohort_quarter,
  a.quarter_offset,
  cs.cohort_customers,
  COUNT(DISTINCT a.customer_key) AS active_customers,
  ROUND(COUNT(DISTINCT a.customer_key) * 100.0 / cs.cohort_customers, 2) AS retention_pct
FROM activity a
JOIN cohort_sizes cs ON a.cohort_quarter = cs.cohort_quarter
WHERE a.quarter_offset BETWEEN 0 AND 8
GROUP BY 1, 2, 3
ORDER BY 1, 2;
