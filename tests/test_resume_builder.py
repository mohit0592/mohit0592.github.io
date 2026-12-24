"""Tests for scripts/build_resumes.py using anonymized sample data only."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from scripts.build_resumes import SAMPLE_DATA, generate_all


def test_build_resumes_generates_1page_and_2page_docx_and_html(tmp_path: Path) -> None:
    outputs = generate_all(SAMPLE_DATA, tmp_path, render_pdf=False)
    for key in ("docx_1page", "docx_2page", "html_1page", "html_2page"):
        assert key in outputs
        assert outputs[key].exists()
        assert outputs[key].stat().st_size > 500

    doc_1 = Document(outputs["docx_1page"])
    text_1 = "\n".join(p.text for p in doc_1.paragraphs)
    assert "Alex Rivera" in text_1
    assert "Executive Summary" in text_1 or "EXECUTIVE SUMMARY" in text_1

    html_2 = outputs["html_2page"].read_text(encoding="utf-8")
    assert "Enterprise Retail Lakehouse" in html_2
