"""Automated privacy & PII leak guard for tracked Git files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATH_PREFIXES = (
    "private/",
    ".venv/",
    ".dbt/",
)

FORBIDDEN_PATTERNS = [
    (re.compile(r"819[-.\s]?9036"), "Personal phone number fragment"),
    (re.compile(r"217[-.\s]?819[-.\s]?9036"), "Personal phone number"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}"), "OpenAI-style API key"),
    (re.compile(r"\bgsk_[A-Za-z0-9]{20,}"), "Groq API key"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}"), "Google API key"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}"), "GitHub PAT"),
    (re.compile(r"\bdapi[0-9a-f]{20,}"), "Databricks PAT"),
]

BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".pdf",
    ".docx", ".xlsx", ".parquet", ".woff", ".woff2", ".ttf",
}


def _get_tracked_files() -> list[str]:
    proc = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def test_no_private_or_env_files_tracked() -> None:
    tracked = _get_tracked_files()
    violations = [
        path for path in tracked
        if path.startswith(FORBIDDEN_PATH_PREFIXES) or Path(path).name.startswith(".env")
    ]
    assert not violations, f"Forbidden files tracked in Git: {violations}"


def test_no_pii_or_secrets_in_tracked_files() -> None:
    tracked = _get_tracked_files()
    findings: list[str] = []
    for rel_path in tracked:
        if rel_path == "tests/test_privacy_guard.py":
            continue
        full_path = REPO_ROOT / rel_path
        if not full_path.is_file() or full_path.suffix.lower() in BINARY_SUFFIXES:
            continue
        content = full_path.read_text(encoding="utf-8", errors="ignore")
        for pattern, label in FORBIDDEN_PATTERNS:
            if pattern.search(content):
                findings.append(f"{rel_path}: matched {label}")
    assert not findings, f"Privacy/secret violations found: {findings}"
