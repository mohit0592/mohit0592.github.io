CREATE SCHEMA IF NOT EXISTS workspace.portfolio_sec_gold
COMMENT 'Gold SEC EDGAR 10-K Financial Lakehouse for AAPL, MSFT, GOOGL, AMZN, META, NVDA, NFLX, TSLA';

CREATE OR REPLACE VIEW workspace.portfolio_sec_gold.mv_maang_financial_kpis
WITH METRICS LANGUAGE YAML
AS $$
version: 1.1
comment: "Governed Unity Catalog Metric View for MAANG Revenue, AI CapEx, R&D Intensity & FCF"
source: workspace.portfolio_sec_gold.fact_maang_financials
dimensions:
  - name: ticker
    expr: ticker
    comment: "Stock ticker symbol"
  - name: company_name
    expr: company_name
    comment: "SEC registrant name"
  - name: fiscal_year
    expr: fiscal_year
    comment: "10-K Fiscal Year"
measures:
  - name: total_revenue_busd
    expr: SUM(revenue_busd)
    comment: "Total Revenue in USD Billions"
  - name: total_capex_busd
    expr: SUM(capex_busd)
    comment: "Capital Expenditures (AI / Cloud Infra) in USD Billions"
  - name: total_rnd_busd
    expr: SUM(rnd_expense_busd)
    comment: "R&D Expense in USD Billions"
  - name: total_fcf_busd
    expr: SUM(free_cash_flow_busd)
    comment: "Free Cash Flow in USD Billions"
  - name: avg_operating_margin_pct
    expr: AVG(operating_margin_pct)
    comment: "Average Operating Margin (%)"
$$;
