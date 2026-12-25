CREATE SCHEMA IF NOT EXISTS workspace.portfolio_retail_silver
COMMENT 'Silver cleansed, DQ-quarantined, and SCD Type 2 conformed layer';

CREATE OR REPLACE TABLE workspace.portfolio_retail_silver.silver_dq_quarantine AS
SELECT
  l_orderkey,
  l_linenumber,
  l_partkey,
  l_quantity,
  l_extendedprice,
  l_discount,
  l_shipdate,
  o.o_orderdate,
  CASE
    WHEN l_orderkey IS NULL OR l_partkey IS NULL THEN 'NULL_KEY'
    WHEN l_extendedprice <= 0 OR l_quantity <= 0 THEN 'NON_POSITIVE_AMOUNT_OR_QTY'
    WHEN l_discount < 0 OR l_discount > 0.25 THEN 'DISCOUNT_OUT_OF_RANGE'
    WHEN l_shipdate < o.o_orderdate THEN 'SHIP_BEFORE_ORDER'
    ELSE 'VALID'
  END AS dq_rule_violated,
  current_timestamp() AS _quarantined_at
FROM workspace.portfolio_retail_bronze.raw_lineitems l
LEFT JOIN workspace.portfolio_retail_bronze.raw_orders o
  ON l.l_orderkey = o.o_orderkey
WHERE l_orderkey IS NULL
   OR l_partkey IS NULL
   OR l_extendedprice <= 0
   OR l_quantity <= 0
   OR l_discount < 0
   OR l_discount > 0.25
   OR l_shipdate < o.o_orderdate;

CREATE OR REPLACE TABLE workspace.portfolio_retail_silver.silver_order_lines AS
SELECT
  l.l_orderkey AS order_key,
  l.l_linenumber AS line_number,
  o.o_custkey AS customer_key,
  l.l_partkey AS product_key,
  o.o_orderdate AS order_date,
  DATE_TRUNC('month', o.o_orderdate) AS order_month,
  o.o_orderstatus AS order_status,
  o.o_orderpriority AS order_priority,
  l.l_shipmode AS ship_mode,
  l.l_returnflag AS return_flag,
  l.l_shipdate AS ship_date,
  l.l_commitdate AS commit_date,
  l.l_receiptdate AS receipt_date,
  DATEDIFF(l.l_receiptdate, l.l_commitdate) AS sla_variance_days,
  CASE WHEN l.l_receiptdate <= l.l_commitdate THEN 1 ELSE 0 END AS is_on_time,
  CAST(l.l_quantity AS DOUBLE) AS quantity,
  CAST(l.l_extendedprice AS DOUBLE) AS gross_revenue,
  CAST(l.l_extendedprice * (1.0 - l.l_discount) AS DOUBLE) AS net_revenue,
  CAST(l.l_extendedprice * (1.0 - l.l_discount) * (1.0 + l.l_tax) AS DOUBLE) AS total_billed_amount,
  CAST(l.l_discount AS DOUBLE) AS discount_rate
FROM workspace.portfolio_retail_bronze.raw_lineitems l
INNER JOIN workspace.portfolio_retail_bronze.raw_orders o
  ON l.l_orderkey = o.o_orderkey
WHERE l.l_extendedprice > 0
  AND l.l_quantity > 0
  AND l.l_discount BETWEEN 0 AND 0.25
  AND l.l_shipdate >= o.o_orderdate;

-- SCD Type 2 Customer Dimension: Initial Load + Simulated Incremental MERGE Batch
CREATE OR REPLACE TABLE workspace.portfolio_retail_silver.dim_customer_scd2 (
  customer_sk STRING,
  customer_key BIGINT,
  customer_name STRING,
  nation_key BIGINT,
  market_segment STRING,
  acct_balance DOUBLE,
  record_hash STRING,
  effective_from TIMESTAMP,
  effective_to TIMESTAMP,
  is_current BOOLEAN
);

INSERT INTO workspace.portfolio_retail_silver.dim_customer_scd2
SELECT
  SHA2(CONCAT(CAST(c_custkey AS STRING), '|2026-01-01'), 256) AS customer_sk,
  c_custkey AS customer_key,
  c_name AS customer_name,
  c_nationkey AS nation_key,
  c_mktsegment AS market_segment,
  CAST(c_acctbal AS DOUBLE) AS acct_balance,
  SHA2(CONCAT_WS('|', c_name, CAST(c_nationkey AS STRING), c_mktsegment), 256) AS record_hash,
  TIMESTAMP '2026-01-01 00:00:00' AS effective_from,
  TIMESTAMP '9999-12-31 23:59:59' AS effective_to,
  TRUE AS is_current
FROM workspace.portfolio_retail_bronze.raw_customers;

CREATE OR REPLACE TEMP VIEW stg_customer_updates AS
SELECT
  c_custkey AS customer_key,
  c_name AS customer_name,
  c_nationkey AS nation_key,
  CASE WHEN c_custkey % 20 = 0 THEN 'ENTERPRISE_VIP' ELSE c_mktsegment END AS market_segment,
  CAST(c_acctbal AS DOUBLE) AS acct_balance,
  SHA2(CONCAT_WS('|', c_name, CAST(c_nationkey AS STRING), CASE WHEN c_custkey % 20 = 0 THEN 'ENTERPRISE_VIP' ELSE c_mktsegment END), 256) AS record_hash
FROM workspace.portfolio_retail_bronze.raw_customers;

MERGE INTO workspace.portfolio_retail_silver.dim_customer_scd2 AS tgt
USING stg_customer_updates AS src
ON tgt.customer_key = src.customer_key AND tgt.is_current = TRUE
WHEN MATCHED AND tgt.record_hash <> src.record_hash THEN
  UPDATE SET
    tgt.effective_to = TIMESTAMP '2026-02-01 00:00:00',
    tgt.is_current = FALSE;

INSERT INTO workspace.portfolio_retail_silver.dim_customer_scd2
SELECT
  SHA2(CONCAT(CAST(src.customer_key AS STRING), '|2026-02-01'), 256) AS customer_sk,
  src.customer_key,
  src.customer_name,
  src.nation_key,
  src.market_segment,
  src.acct_balance,
  src.record_hash,
  TIMESTAMP '2026-02-01 00:00:00' AS effective_from,
  TIMESTAMP '9999-12-31 23:59:59' AS effective_to,
  TRUE AS is_current
FROM stg_customer_updates src
LEFT JOIN workspace.portfolio_retail_silver.dim_customer_scd2 cur
  ON src.customer_key = cur.customer_key AND cur.is_current = TRUE
WHERE cur.customer_key IS NULL;
