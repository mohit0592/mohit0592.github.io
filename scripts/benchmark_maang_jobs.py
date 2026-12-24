"""Benchmark live US-wide MAANG & AI job postings from $0 keyless public ATS APIs.

Outputs strictly local, gitignored files under `private/market_benchmark/`:
- `us_maang_jobs_benchmark.json`
- `KEYWORD_BENCHMARK.md`
"""

from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "private" / "market_benchmark"

USER_AGENT = "MohitPortfolioBenchmark/1.0 (https://mohit0592.github.io)"

GREENHOUSE_BOARDS = [
    ("Databricks", "databricks"),
    ("Stripe", "stripe"),
    ("Airbnb", "airbnb"),
    ("Waymo", "waymo"),
    ("Anthropic", "anthropic"),
    ("DoorDash", "doordashusa"),
    ("Figma", "figma"),
    ("Scale AI", "scaleai"),
    ("Coinbase", "coinbase"),
]

ASHBY_BOARDS = [
    ("OpenAI", "openai"),
    ("Notion", "notion"),
    ("Ramp", "ramp"),
    ("Snowflake", "snowflake"),
]

ROLE_PATTERNS = {
    "BIE": re.compile(r"\b(business intelligence|bi engineer|bi analyst|bi developer|product analyst|data analyst)\b", re.I),
    "AE": re.compile(r"\b(analytics engineer|analytics engineering|data modeling|semantic)\b", re.I),
    "DE": re.compile(r"\b(data engineer|data platform|etl engineer|lakehouse)\b", re.I),
}

US_HUB_PATTERN = re.compile(
    r"\b(united states|usa|us\b|remote|houston|austin|dallas|texas|tx\b|seattle|bellevue|san francisco|bay area|menlo park|mountain view|palo alto|cupertino|california|ca\b|new york|nyc)\b",
    re.I,
)

SKILL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("SQL", re.compile(r"\bsql\b", re.I)),
    ("Python", re.compile(r"\bpython\b", re.I)),
    ("dbt", re.compile(r"\bdbt\b", re.I)),
    ("Databricks", re.compile(r"\bdatabricks\b", re.I)),
    ("Spark / PySpark", re.compile(r"\b(spark|pyspark)\b", re.I)),
    ("Snowflake", re.compile(r"\bsnowflake\b", re.I)),
    ("AWS", re.compile(r"\b(aws|amazon web services|redshift|s3|glue)\b", re.I)),
    ("Azure", re.compile(r"\b(azure|adf|synapse)\b", re.I)),
    ("Airflow / Orchestration", re.compile(r"\b(airflow|dagster|prefect|orchestration)\b", re.I)),
    ("Power BI / DAX", re.compile(r"\b(power bi|powerbi|dax)\b", re.I)),
    ("Tableau", re.compile(r"\btableau\b", re.I)),
    ("Looker / Semantic Layer", re.compile(r"\b(looker|semantic layer|metric view|lookml)\b", re.I)),
    ("Data Modeling (Star/SCD2)", re.compile(r"\b(data modeling|dimensional modeling|star schema|kimball|scd)\b", re.I)),
    ("Experimentation / A/B", re.compile(r"\b(a/b test|experimentation|causal|statistical|hypothesis)\b", re.I)),
    ("AI / ML / GenAI / LLM", re.compile(r"\b(machine learning|llm|genai|generative ai|rag|ai-driven|forecasting)\b", re.I)),
    ("CI/CD & Git", re.compile(r"\b(ci/cd|github actions|gitlab|git\b)\b", re.I)),
    ("Data Quality / Governance", re.compile(r"\b(data quality|governance|unity catalog|lineage|rls|row-level security)\b", re.I)),
]


def _classify_track(title: str) -> str | None:
    for track, pat in ROLE_PATTERNS.items():
        if pat.search(title):
            return track
    return None


def _strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw or "")


def fetch_greenhouse(session: requests.Session, company: str, token: str) -> list[dict[str, Any]]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    resp = session.get(url, timeout=20)
    resp.raise_for_status()
    jobs = resp.json().get("jobs", [])
    results: list[dict[str, Any]] = []
    for j in jobs:
        title = j.get("title", "")
        loc = (j.get("location") or {}).get("name", "")
        track = _classify_track(title)
        if track and US_HUB_PATTERN.search(loc):
            results.append({
                "company": company,
                "track": track,
                "title": title,
                "location": loc,
                "url": j.get("absolute_url", ""),
                "text": _strip_html(j.get("content", "")),
            })
    return results


def fetch_ashby(session: requests.Session, company: str, token: str) -> list[dict[str, Any]]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"
    resp = session.get(url, timeout=20)
    resp.raise_for_status()
    jobs = resp.json().get("jobs", [])
    results: list[dict[str, Any]] = []
    for j in jobs:
        title = j.get("title", "")
        loc = j.get("location", "") or ""
        track = _classify_track(title)
        if track and US_HUB_PATTERN.search(loc):
            results.append({
                "company": company,
                "track": track,
                "title": title,
                "location": loc,
                "url": j.get("jobUrl", ""),
                "text": _strip_html(j.get("descriptionHtml", "") or j.get("descriptionPlain", "")),
            })
    return results


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    matched_jobs: list[dict[str, Any]] = []
    errors: list[str] = []

    for company, token in GREENHOUSE_BOARDS:
        try:
            matched_jobs.extend(fetch_greenhouse(session, company, token))
        except Exception as exc:
            errors.append(f"Greenhouse/{company}: {exc}")
        time.sleep(0.25)

    for company, token in ASHBY_BOARDS:
        try:
            matched_jobs.extend(fetch_ashby(session, company, token))
        except Exception as exc:
            errors.append(f"Ashby/{company}: {exc}")
        time.sleep(0.25)

    overall_skills: Counter[str] = Counter()
    track_skills: dict[str, Counter[str]] = defaultdict(Counter)
    track_counts: Counter[str] = Counter()
    company_counts: Counter[str] = Counter()

    for job in matched_jobs:
        track = job["track"]
        track_counts[track] += 1
        company_counts[job["company"]] += 1
        haystack = f"{job['title']} {job['text']}"
        for skill, pat in SKILL_PATTERNS:
            if pat.search(haystack):
                overall_skills[skill] += 1
                track_skills[track][skill] += 1

    summary = {
        "total_matched_us_jobs": len(matched_jobs),
        "track_counts": dict(track_counts),
        "company_counts": dict(company_counts),
        "overall_skills": dict(overall_skills.most_common()),
        "track_skills": {k: dict(v.most_common()) for k, v in track_skills.items()},
        "errors": errors,
        "sample_jobs": [
            {k: v for k, v in j.items() if k != "text"}
            for j in matched_jobs[:60]
        ],
    }

    json_path = OUT_DIR / "us_maang_jobs_benchmark.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md_lines = [
        "# US-Wide MAANG & AI Job Market Keyword Benchmark",
        "",
        f"- **Matched US Hub Postings:** {len(matched_jobs)}",
        f"- **Track Breakdown:** {dict(track_counts)}",
        f"- **Companies Sampled:** {dict(company_counts.most_common())}",
        "",
        "## Skill Frequency Across All Matched Roles",
        "",
        "| Skill / Capability | Mentions | Share (%) |",
        "|---|---:|---:|",
    ]
    total = max(len(matched_jobs), 1)
    for skill, count in overall_skills.most_common():
        md_lines.append(f"| {skill} | {count} | {round(100 * count / total, 1)}% |")

    if errors:
        md_lines.extend(["", "## Endpoint Notes", *[f"- {e}" for e in errors]])

    (OUT_DIR / "KEYWORD_BENCHMARK.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Benchmarked {len(matched_jobs)} US MAANG/AI jobs -> {json_path}")


if __name__ == "__main__":
    main()
