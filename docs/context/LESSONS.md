# Lessons Learned (`LESSONS.md`)

- **PowerShell + Databricks CLI JSON:** Always pass JSON payloads via `--json @-` (`stdin`) from Python `subprocess.run` rather than inline PowerShell strings to avoid Windows quoting issues.
- **Databricks Serverless Cold Start:** Always pass `wait_timeout: "50s"` and poll `GET /api/2.0/sql/statements/{id}` when state is `PENDING` or `RUNNING`.
