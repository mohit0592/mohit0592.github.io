# AGENTS.md — Mohit Portfolio (`mohit0592.github.io`)

> **Mandatory Context Protocol:** Every AI agent and human collaborator MUST read `docs/context/STATE.md` and `docs/context/DECISIONS.md` before making changes, and update `STATE.md` + `TASKS.md` when completing a milestone.

## Core Rules
1. **Strict `$0` Policy:** Zero paid APIs, zero paid cloud tiers, zero paid software installs.
2. **Privacy & PII Hard Line:**
   - Never commit `private/`, `.venv/`, `*.env`, personal phone numbers, home street addresses, or family documents.
   - Public pages (`index.html`, `site/`, `projects/`, `README.md`) must show only safe public info (`Mohit Agrawal`, `Houston, TX`, `linkedin.com/in/mohitagrawal27`, `github.com/mohit0592`, `mohit0592.github.io`).
   - Run `.venv\Scripts\python.exe -m pytest tests/test_privacy_guard.py -v` before every commit.
3. **Strict PR Workflow:** Never push directly to `main` after initial repo bootstrap. Create `feat/...` / `fix/...` / `docs/...` branches, run tests, open a PR (`gh pr create`), and squash-merge only when verified.
4. **Data Honesty:** All portfolio metrics and charts must come from verified Databricks/Python/SEC/USCIS/dbt outputs or explicitly documented deterministic seeded telemetry. Never fabricate metrics.
