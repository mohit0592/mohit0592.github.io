CREATE SCHEMA IF NOT EXISTS workspace.portfolio_retail_bronze
COMMENT 'Bronze raw ingestion layer for Enterprise Retail & Supply Chain Lakehouse';

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_orders AS
SELECT
  o_orderkey,
  o_custkey,
  o_orderstatus,
  o_totalprice,
  o_orderdate,
  o_orderpriority,
  o_clerk,
  o_shippriority,
  current_timestamp() AS _ingested_at,
  'samples.tpch_sf1.orders' AS _source_table,
  'batch_2026_01' AS _batch_id
FROM samples.tpch_sf1.orders
WHERE o_orderdate >= DATE '1994-01-01';

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_lineitems AS
SELECT
  l.l_orderkey,
  l.l_partkey,
  l.l_suppkey,
  l.l_linenumber,
  l.l_quantity,
  l.l_extendedprice,
  l.l_discount,
  l.l_tax,
  l.l_returnflag,
  l.l_linestatus,
  l.l_shipdate,
  l.l_commitdate,
  l.l_receiptdate,
  l.l_shipmode,
  current_timestamp() AS _ingested_at,
  'samples.tpch_sf1.lineitem' AS _source_table,
  'batch_2026_01' AS _batch_id
FROM samples.tpch_sf1.lineitem l
INNER JOIN workspace.portfolio_retail_bronze.raw_orders o
  ON l.l_orderkey = o.o_orderkey;

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_customers AS
SELECT
  c_custkey,
  c_name,
  c_address,
  c_nationkey,
  c_phone,
  c_acctbal,
  c_mktsegment,
  current_timestamp() AS _ingested_at,
  'samples.tpch_sf1.customer' AS _source_table,
  'batch_2026_01' AS _batch_id
FROM samples.tpch_sf1.customer;

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_parts AS
SELECT
  p_partkey,
  p_name,
  p_mfgr,
  p_brand,
  p_type,
  p_size,
  p_container,
  p_retailprice,
  current_timestamp() AS _ingested_at
FROM samples.tpch_sf1.part;

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_nations AS
SELECT n.n_nationkey, n.n_name AS nation_name, r.r_name AS region_name
FROM samples.tpch_sf1.nation n
JOIN samples.tpch_sf1.region r ON n.n_regionkey = r.r_regionkey;

CREATE OR REPLACE TABLE workspace.portfolio_retail_bronze.raw_retail_loyalty AS
SELECT
  customer_id,
  customer_name,
  state,
  city,
  loyalty_segment,
  units_purchased,
  current_timestamp() AS _ingested_at
FROM databricks_simulated_retail_customer_data.v01.customers;
