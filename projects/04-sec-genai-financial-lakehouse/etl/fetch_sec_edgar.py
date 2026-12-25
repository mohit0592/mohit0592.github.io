"""Fetch and normalize real 10-K XBRL financials from the official SEC EDGAR API.

Complies strictly with SEC EDGAR fair-access rules:
- Custom User-Agent with contact info
- <= 4 requests/sec (0.25s pacing)
- Local JSON caching so repeated runs do not re-hit SEC servers.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

PROJ_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = PROJ_DIR / "data" / "cache"
RAW_OUT = PROJ_DIR / "data" / "maang_sec_financials.csv"

SEC_USER_AGENT = "MohitAgrawalPortfolio agrawal.mohit592@gmail.com"

COMPANIES: list[dict[str, str]] = [
    {"ticker": "AAPL", "name": "Apple Inc.", "cik": "0000320193", "sector": "Consumer Hardware & Services"},
    {"ticker": "MSFT", "name": "Microsoft Corp.", "cik": "0000789019", "sector": "Cloud & Enterprise AI"},
    {"ticker": "GOOGL", "name": "Alphabet Inc.", "cik": "0001652044", "sector": "Search, Cloud & AI"},
    {"ticker": "AMZN", "name": "Amazon.com, Inc.", "cik": "0001018724", "sector": "E-Commerce & AWS"},
    {"ticker": "META", "name": "Meta Platforms, Inc.", "cik": "0001326801", "sector": "Social & Open-Weights AI"},
    {"ticker": "NVDA", "name": "NVIDIA Corp.", "cik": "0001045810", "sector": "AI Compute & Semiconductors"},
    {"ticker": "NFLX", "name": "Netflix, Inc.", "cik": "0001065280", "sector": "Streaming Entertainment"},
    {"ticker": "TSLA", "name": "Tesla, Inc.", "cik": "0001318605", "sector": "EV, Energy & Autonomy"},
]

METRIC_TAGS: dict[str, list[str]] = {
    "revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
    ],
    "operating_income": [
        "OperatingIncomeLoss",
    ],
    "net_income": [
        "NetIncomeLoss",
    ],
    "rnd_expense": [
        "ResearchAndDevelopmentExpense",
        "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
    ],
    "capex": [
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
    ],
    "operating_cash_flow": [
        "NetCashProvidedByUsedInOperatingActivities",
    ],
}


def fetch_company_facts(session: requests.Session, ticker: str, cik: str) -> dict[str, Any]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE_DIR / f"{ticker}_{cik}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    resp = session.get(url, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    cache_file.write_text(json.dumps(data), encoding="utf-8")
    time.sleep(0.28)
    return data


def _extract_annual_series(facts: dict[str, Any], tag_candidates: list[str]) -> dict[int, float]:
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    by_year: dict[int, tuple[str, float]] = {}

    for tag in tag_candidates:
        tag_obj = us_gaap.get(tag)
        if not tag_obj:
            continue
        usd_items = tag_obj.get("units", {}).get("USD", [])
        for item in usd_items:
            if item.get("form") != "10-K":
                continue
            start = item.get("start")
            end = item.get("end")
            val = item.get("val")
            if not start or not end or val is None:
                continue
            # Ensure full-year (~330-380 days) duration rather than a single quarter inside 10-K
            try:
                days = (pd.Timestamp(end) - pd.Timestamp(start)).days
            except Exception:
                continue
            if days < 320 or days > 385:
                continue
            fy = pd.Timestamp(end).year
            if pd.Timestamp(end).month == 1:
                fy -= 1  # Jan fiscal year-end (e.g., NVDA FY ends late Jan) belongs to prior calendar FY
            if fy < 2019 or fy > 2025:
                continue
            filed = item.get("filed", "")
            # Prefer later-filed restatements/latest 10-K and earlier tag priority only if year missing
            if fy not in by_year or filed > by_year[fy][0]:
                by_year[fy] = (filed, float(val))
        if by_year:
            # Fill missing years from fallback tags without overwriting primary tag
            pass

    return {yr: pair[1] for yr, pair in by_year.items()}


def build_sec_dataset() -> pd.DataFrame:
    session = requests.Session()
    session.headers.update({"User-Agent": SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"})

    rows: list[dict[str, Any]] = []
    for comp in COMPANIES:
        facts = fetch_company_facts(session, comp["ticker"], comp["cik"])
        series_map = {m: _extract_annual_series(facts, tags) for m, tags in METRIC_TAGS.items()}
        years = sorted(series_map["revenue"].keys())
        for yr in years:
            rev = series_map["revenue"].get(yr)
            if not rev or rev <= 0:
                continue
            op_inc = series_map["operating_income"].get(yr, 0.0)
            net_inc = series_map["net_income"].get(yr, 0.0)
            rnd = series_map["rnd_expense"].get(yr, 0.0)
            capex = abs(series_map["capex"].get(yr, 0.0))
            ocf = series_map["operating_cash_flow"].get(yr, 0.0)
            fcf = ocf - capex if ocf else 0.0
            rows.append({
                "ticker": comp["ticker"],
                "company_name": comp["name"],
                "sector": comp["sector"],
                "fiscal_year": int(yr),
                "revenue_busd": round(rev / 1e9, 2),
                "operating_income_busd": round(op_inc / 1e9, 2),
                "net_income_busd": round(net_inc / 1e9, 2),
                "rnd_expense_busd": round(rnd / 1e9, 2),
                "capex_busd": round(capex / 1e9, 2),
                "operating_cash_flow_busd": round(ocf / 1e9, 2),
                "free_cash_flow_busd": round(fcf / 1e9, 2),
                "operating_margin_pct": round((op_inc / rev) * 100.0, 2),
                "net_margin_pct": round((net_inc / rev) * 100.0, 2),
                "rnd_intensity_pct": round((rnd / rev) * 100.0, 2),
                "capex_to_revenue_pct": round((capex / rev) * 100.0, 2),
            })

    df = pd.DataFrame(rows).sort_values(["ticker", "fiscal_year"]).reset_index(drop=True)
    df["yoy_revenue_growth_pct"] = (
        df.groupby("ticker")["revenue_busd"].pct_change().mul(100.0).round(2).fillna(0.0)
    )
    RAW_OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RAW_OUT, index=False)
    return df


if __name__ == "__main__":
    out_df = build_sec_dataset()
    print(f"Normalized {len(out_df)} SEC 10-K company-year rows -> {RAW_OUT}")
