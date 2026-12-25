"""Static site integrity, link verification, and JSON data contract tests."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HTML_FILES = [
    REPO_ROOT / "index.html",
    REPO_ROOT / "site" / "sql-playground.html",
    REPO_ROOT / "site" / "projects" / "retail-lakehouse.html",
    REPO_ROOT / "site" / "projects" / "ev-mobility-dbt.html",
    REPO_ROOT / "site" / "projects" / "streaming-ab-churn.html",
    REPO_ROOT / "site" / "projects" / "sec-genai-copilot.html",
    REPO_ROOT / "site" / "projects" / "multi-ai-finops.html",
    REPO_ROOT / "site" / "projects" / "us-tech-labor-bi.html",
]

PLACEHOLDER_TOKENS = ("ADD METRIC", "LOREM IPSUM", "TBD_PLACEHOLDER")


def _check_no_nan(obj: object, path: str) -> None:
    if isinstance(obj, float):
        assert not math.isnan(obj) and not math.isinf(obj), f"NaN/Inf in {path}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _check_no_nan(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _check_no_nan(v, f"{path}[{i}]")


def test_html_pages_exist_and_links_resolve() -> None:
    link_re = re.compile(r'(?:href|src)="([^"]+)"')
    for html_path in HTML_FILES:
        assert html_path.exists(), f"Missing HTML page: {html_path}"
        content = html_path.read_text(encoding="utf-8")
        for tok in PLACEHOLDER_TOKENS:
            assert tok not in content, f"Placeholder '{tok}' found in {html_path}"
        for raw_link in link_re.findall(content):
            if raw_link.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = raw_link.split("#", 1)[0].split("?", 1)[0]
            if not clean:
                continue
            target = (html_path.parent / clean).resolve()
            assert target.exists(), f"Broken relative link '{raw_link}' in {html_path} -> {target}"


def test_all_site_json_valid_and_non_empty() -> None:
    json_files = list((REPO_ROOT / "site" / "data").rglob("*.json"))
    assert len(json_files) >= 11
    for jf in json_files:
        parsed = json.loads(jf.read_text(encoding="utf-8"))
        assert parsed, f"Empty JSON in {jf}"
        _check_no_nan(parsed, jf.name)
