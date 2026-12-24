# Architecture & Project Decisions (`DECISIONS.md`)

## ADR-001: Public Monorepo + Gitignored `private/` Vault
- **Date:** 2026-12-24
- **Decision:** Host the GitHub Pages site (`mohit0592.github.io`) and all 6 runnable project codebases in one public repository (`mohit0592/mohit0592.github.io`), while keeping all PII, resumes, job benchmarks, and LinkedIn drafts inside strictly gitignored `private/`.
- **Why:** Recruiters can inspect both live interactive dashboards and full production SQL/dbt/Python code in one click, while `tests/test_privacy_guard.py` guarantees zero PII leaks.

## ADR-002: Single-Threaded DuckDB-Wasm (`mvp`/`eh`) for GitHub Pages SQL Playground
- **Date:** 2026-12-24
- **Decision:** Use single-threaded DuckDB-Wasm (plus a pure-JS fallback) rather than multi-threaded `SharedArrayBuffer` workers on GitHub Pages.
- **Why:** GitHub Pages does not allow custom `Cross-Origin-Opener-Policy` / `Cross-Origin-Embedder-Policy` headers required for `SharedArrayBuffer`.
