"""Verify live Databricks Free Edition profile, Lakeview dashboards, and Serverless SQL status."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.databricks_runner import exec_sql, run_dbx


def main() -> None:
    try:
        me = run_dbx(["current-user", "me"])
        print(f"Databricks Auth: ACTIVE ({me.get('userName')})")
    except Exception as exc:
        print(f"Databricks Auth: NEEDS REFRESH -> run `databricks auth login --profile ai-ecosystem`\nDetail: {exc}")
        return

    try:
        dashboards = run_dbx(["lakeview", "list", "--output", "json"]).get("items", [])
        portfolio_dashboards = [d for d in dashboards if "Portfolio:" in d.get("display_name", "") or "Multi-AI" in d.get("display_name", "")]
        print(f"Published Dashboards Found: {len(portfolio_dashboards)}")
        for d in portfolio_dashboards:
            print(f"  - {d.get('display_name')} ({d.get('dashboard_id')}) [{d.get('lifecycle_state')}]")
    except Exception as exc:
        print(f"Lakeview list note: {exc}")

    try:
        exec_sql("SELECT 1 AS ok")
        print("Databricks Serverless Warehouse: ONLINE & SUCCEEDED")
    except Exception as exc:
        print(f"Databricks Serverless Warehouse: UNAVAILABLE ({exc})")


if __name__ == "__main__":
    main()
