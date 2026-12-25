# Project 05: Multi-AI FinOps & LLM Observability Telemetry

## Overview
Sanitized production observability & FinOps case study for a **$0 3-family LLM orchestration architecture** (`Google Gemini 3.1` Architect → `Groq OpenAI GPT-OSS 120B` Builder → `Groq Qwen 3.8 27B` Reviewer, bounded at `max_revisions=2`, with SQLite exact-match caching and deterministic PII redaction).

- **Live Databricks AI/BI Lakeview Dashboard:** `01f1fa59b0aa1f79874acd391f5509c8`
- **Privacy Guarantee:** Only aggregate token, latency, offload %, and cost telemetry are ingested — zero raw prompts or PII.
