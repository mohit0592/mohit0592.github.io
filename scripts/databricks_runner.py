"""Shared Databricks Free Edition SQL & Lakeview API runner.

Uses `databricks api ... --json @-` over stdin to avoid Windows PowerShell quoting bugs,
and polls `PENDING`/`RUNNING` statements so cold-starting Serverless warehouses succeed reliably.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

DEFAULT_PROFILE = "ai-ecosystem"
DEFAULT_WAREHOUSE_ID = "225e9fd2d531a67a"
DEFAULT_PARENT_PATH = "/Users/agrawal.mohit592@gmail.com"
DATABRICKS_HOST = "https://dbc-2cc8bf86-4a17.cloud.databricks.com"


def find_databricks_cli() -> str:
    on_path = shutil.which("databricks")
    if on_path:
        return on_path
    winget_root = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if winget_root.exists():
        matches = list(winget_root.rglob("databricks.exe"))
        if matches:
            return str(matches[0])
    raise FileNotFoundError("databricks CLI not found")


def run_dbx(args: list[str], payload: dict[str, Any] | None = None, profile: str = DEFAULT_PROFILE) -> dict[str, Any]:
    dbx = find_databricks_cli()
    cmd = [dbx, *args, "--profile", profile]
    stdin_text = None
    if payload is not None:
        cmd.extend(["--json", "@-"])
        stdin_text = json.dumps(payload)

    proc = subprocess.run(cmd, input=stdin_text, text=True, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Databricks CLI failed ({' '.join(cmd)}):\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")

    out = proc.stdout.strip()
    start_idx = min([i for i in (out.find("{"), out.find("[")) if i != -1], default=-1)
    if start_idx == -1:
        return {"raw": out}
    parsed = json.loads(out[start_idx:])
    return {"items": parsed} if isinstance(parsed, list) else parsed


def exec_sql(
    sql: str,
    profile: str = DEFAULT_PROFILE,
    warehouse_id: str = DEFAULT_WAREHOUSE_ID,
    max_wait_s: int = 240,
) -> dict[str, Any]:
    res = run_dbx(
        ["api", "post", "/api/2.0/sql/statements"],
        payload={"warehouse_id": warehouse_id, "statement": sql, "wait_timeout": "50s"},
        profile=profile,
    )
    stmt_id = res.get("statement_id")
    state = res.get("status", {}).get("state")
    deadline = time.time() + max_wait_s
    while state in ("PENDING", "RUNNING") and stmt_id and time.time() < deadline:
        time.sleep(3)
        res = run_dbx(["api", "get", f"/api/2.0/sql/statements/{stmt_id}"], profile=profile)
        state = res.get("status", {}).get("state")

    if state != "SUCCEEDED":
        err = res.get("status", {}).get("error", {})
        raise RuntimeError(f"SQL failed (state={state}): {err or json.dumps(res, indent=2)}")
    return res


def exec_sql_script(sql_text: str, profile: str = DEFAULT_PROFILE, warehouse_id: str = DEFAULT_WAREHOUSE_ID) -> list[dict[str, Any]]:
    statements = _split_sql_statements(sql_text)
    results = []
    for stmt in statements:
        results.append(exec_sql(stmt, profile=profile, warehouse_id=warehouse_id))
    return results


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL statements cleanly while respecting $$...$$ YAML blocks and single quotes."""
    stmts: list[str] = []
    buf: list[str] = []
    in_dollar = False
    in_quote = False
    i = 0
    n = len(sql_text)
    while i < n:
        ch = sql_text[i]
        if not in_quote and sql_text[i : i + 2] == "$$":
            in_dollar = not in_dollar
            buf.append("$$")
            i += 2
            continue
        if not in_dollar and ch == "'":
            in_quote = not in_quote
            buf.append(ch)
            i += 1
            continue
        if not in_dollar and not in_quote and ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                stmts.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts


def query_rows(sql: str, profile: str = DEFAULT_PROFILE, warehouse_id: str = DEFAULT_WAREHOUSE_ID) -> list[dict[str, Any]]:
    res = exec_sql(sql, profile=profile, warehouse_id=warehouse_id)
    cols = [c["name"] for c in res.get("manifest", {}).get("schema", {}).get("columns", [])]
    rows = res.get("result", {}).get("data_array", []) or []
    return [dict(zip(cols, row)) for row in rows]


def deploy_lakeview_dashboard(
    display_name: str,
    lvdash_path: Path,
    profile: str = DEFAULT_PROFILE,
    warehouse_id: str = DEFAULT_WAREHOUSE_ID,
    parent_path: str = DEFAULT_PARENT_PATH,
) -> tuple[str, str]:
    serialized = lvdash_path.read_text(encoding="utf-8")
    existing_resp = run_dbx(["lakeview", "list", "--output", "json"], profile=profile)
    dashboards = existing_resp.get("items") or existing_resp.get("dashboards") or []
    existing_id = None
    for d in dashboards:
        if d.get("display_name") == display_name and d.get("lifecycle_state") != "TRASHED":
            existing_id = d.get("dashboard_id")
            break

    if existing_id:
        res = run_dbx(
            ["api", "patch", f"/api/2.0/lakeview/dashboards/{existing_id}"],
            payload={"display_name": display_name, "serialized_dashboard": serialized, "warehouse_id": warehouse_id},
            profile=profile,
        )
        dashboard_id = res["dashboard_id"]
    else:
        res = run_dbx(
            ["api", "post", "/api/2.0/lakeview/dashboards"],
            payload={
                "display_name": display_name,
                "parent_path": parent_path,
                "serialized_dashboard": serialized,
                "warehouse_id": warehouse_id,
            },
            profile=profile,
        )
        dashboard_id = res["dashboard_id"]

    run_dbx(
        ["api", "post", f"/api/2.0/lakeview/dashboards/{dashboard_id}/published"],
        payload={"embed_credentials": True, "warehouse_id": warehouse_id},
        profile=profile,
    )
    url = f"{DATABRICKS_HOST}/dashboardsv3/{dashboard_id}/published"
    return dashboard_id, url


def upload_workspace_file(
    local_path: Path,
    workspace_path: str,
    language: str = "SQL",
    profile: str = DEFAULT_PROFILE,
) -> str:
    """Upload a local SQL/Python script into Databricks Workspace so it is live alongside Lakeview."""
    dbx = find_databricks_cli()
    parent_dir = workspace_path.rsplit("/", 1)[0]
    subprocess.run(
        [dbx, "workspace", "mkdirs", parent_dir, "--profile", profile],
        capture_output=True,
        text=True,
    )
    proc = subprocess.run(
        [
            dbx,
            "workspace",
            "import",
            workspace_path,
            "--file",
            str(local_path),
            "--format",
            "SOURCE",
            "--language",
            language,
            "--overwrite",
            "--profile",
            profile,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Workspace import failed for {workspace_path}: {proc.stderr}")
    return workspace_path
