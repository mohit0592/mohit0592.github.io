CREATE OR REPLACE VIEW workspace.portfolio_retail_gold.mv_retail_executive_kpis
WITH METRICS LANGUAGE YAML
AS $$
version: 1.1
comment: "Governed Unity Catalog Metric View for Enterprise Retail & Supply Chain KPIs"
source: workspace.portfolio_retail_gold.fact_order_lines
dimensions:
  - name: order_month
    expr: order_month
    comment: "Order month"
  - name: region_name
    expr: region_name
    comment: "Global sales region"
  - name: market_segment
    expr: market_segment
    comment: "SCD Type 2 current customer segment"
  - name: ship_mode
    expr: ship_mode
    comment: "Shipping carrier mode"
measures:
  - name: total_orders
    expr: COUNT(DISTINCT order_key)
    comment: "Distinct orders placed"
  - name: net_revenue
    expr: SUM(net_revenue)
    comment: "Net discounted revenue in USD"
  - name: on_time_sla_pct
    expr: AVG(is_on_time) * 100.0
    comment: "Percentage of shipments delivered on or before commit date"
  - name: return_rate_pct
    expr: AVG(CASE WHEN return_flag = 'R' THEN 1.0 ELSE 0.0 END) * 100.0
    comment: "Line item return rate percentage"
$$;
