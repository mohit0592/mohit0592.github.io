"""Build BOTH 1-Page and 2-Page ATS-clean resumes (DOCX + PDF) from YAML.

Usage:
    .venv\\Scripts\\python.exe scripts/build_resumes.py
    .venv\\Scripts\\python.exe scripts/build_resumes.py --sample --out-dir tmp/sample_resumes
"""

from __future__ import annotations

import argparse
import html
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_YAML = REPO_ROOT / "private" / "resumes" / "resume_master.yaml"
DEFAULT_OUT = REPO_ROOT / "private" / "resumes"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

SAMPLE_DATA: dict[str, Any] = {
    "header": {
        "name": "Alex Rivera",
        "title": "Analytics Engineer & BI Engineer",
        "location": "Austin, TX (Open to US Tech Hubs & Remote)",
        "email": "alex.rivera@example.com",
        "phone": "(555) 010-9999",
        "links": [
            {"label": "Portfolio", "url": "https://example.github.io"},
            {"label": "LinkedIn", "url": "https://linkedin.com/in/example"},
            {"label": "GitHub", "url": "https://github.com/example"},
        ],
    },
    "summary_1page": "Analytics & BI Engineer with 6+ years building enterprise semantic models, Databricks Lakehouse ETL, and executive BI.",
    "summary_2page": "Analytics & BI Engineer with 6+ years building enterprise semantic models, Databricks Lakehouse ETL, and executive BI across cloud platforms.",
    "skills": [
        {"category": "BI & Semantic Layer", "items": ["Power BI (DAX, RLS/OLS)", "Tableau", "Databricks AI/BI Lakeview"]},
        {"category": "Data & Analytics Eng.", "items": ["SQL", "Databricks", "PySpark", "dbt", "Delta Lake", "SCD Type 2"]},
        {"category": "Cloud & AI", "items": ["AWS", "Azure Data Factory", "Python", "ML Forecasting", "NL2SQL"]},
    ],
    "experience": [
        {
            "company": "Example Corp",
            "location": "Austin, TX",
            "roles": [
                {
                    "title": "Analytics Engineer III",
                    "dates": "2024 – Present",
                    "bullets_1page": ["Architected centralized semantic layer reducing dataset redundancy by 70%."],
                    "bullets_2page": ["Architected centralized semantic layer reducing dataset redundancy by 70% across 50+ users."],
                }
            ],
        }
    ],
    "projects": [
        {
            "name": "Enterprise Retail Lakehouse (Databricks)",
            "tech": "Databricks SQL, Delta Lake, Metric Views",
            "bullets_1page": ["Built Bronze->Silver->Gold Medallion pipeline with SCD Type 2 MERGE and Metric Views."],
            "bullets_2page": ["Built Bronze->Silver->Gold Medallion pipeline with SCD Type 2 MERGE and Unity Catalog Metric Views."],
        }
    ],
    "education": [
        {"degree": "M.S. in Technology Management (GPA 3.89)", "school": "University of Illinois Urbana-Champaign", "dates": "2019 – 2020"}
    ],
    "leadership": ["Executive Board Member, SQL Server User Group (2,000+ members)"],
    "certifications": ["Microsoft Power BI Data Modeling with DAX", "AWS Data Analytics"],
}


def _add_bottom_border(paragraph: Any, hex_color: str = "1E3A5F") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), hex_color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _add_section_heading(doc: Document, title: str, compact: bool) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(5 if compact else 8)
    p.paragraph_format.space_after = Pt(2 if compact else 3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(title.upper())
    run.bold = True
    run.font.name = "Calibri"
    run.font.size = Pt(9.5 if compact else 10.5)
    run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
    _add_bottom_border(p)


def build_docx(data: dict[str, Any], out_path: Path, variant: str) -> Path:
    compact = variant == "1page"
    bullet_key = "bullets_1page" if compact else "bullets_2page"
    doc = Document()
    for section in doc.sections:
        margin = 0.42 if compact else 0.55
        section.top_margin = Inches(margin)
        section.bottom_margin = Inches(margin)
        section.left_margin = Inches(0.48 if compact else 0.58)
        section.right_margin = Inches(0.48 if compact else 0.58)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(9.0 if compact else 9.8)
    normal.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

    hdr = data["header"]
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_before = Pt(0)
    p_name.paragraph_format.space_after = Pt(1)
    r_name = p_name.add_run(hdr["name"])
    r_name.bold = True
    r_name.font.size = Pt(16 if compact else 18)
    r_name.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_after = Pt(3 if compact else 5)
    links_str = " | ".join(f"{l['label']}: {l['url'].replace('https://', '')}" for l in hdr["links"])
    p_contact.add_run(f"{hdr['location']} | {hdr['email']} | {hdr['phone']}\n{links_str}").font.size = Pt(8.5 if compact else 9.0)

    _add_section_heading(doc, "Executive Summary", compact)
    p_sum = doc.add_paragraph(data["summary_1page" if compact else "summary_2page"])
    p_sum.paragraph_format.space_after = Pt(2)

    _add_section_heading(doc, "Core Technical Skills", compact)
    for sk in data["skills"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1 if compact else 2)
        r_cat = p.add_run(f"{sk['category']}: ")
        r_cat.bold = True
        p.add_run(" • ".join(sk["items"]))

    _add_section_heading(doc, "Professional Experience", compact)
    for exp in data["experience"]:
        for idx, role in enumerate(exp["roles"]):
            bullets = role.get(bullet_key) or []
            if not bullets:
                continue
            p_role = doc.add_paragraph()
            p_role.paragraph_format.space_before = Pt(3 if compact else 5)
            p_role.paragraph_format.space_after = Pt(1)
            p_role.paragraph_format.keep_with_next = True
            r_title = p_role.add_run(f"{role['title']} — {exp['company']}")
            r_title.bold = True
            p_role.add_run(f"  |  {exp['location']}  |  {role['dates']}")
            for b in bullets:
                pb = doc.add_paragraph(style="List Bullet")
                pb.paragraph_format.space_before = Pt(0)
                pb.paragraph_format.space_after = Pt(1 if compact else 2)
                pb.add_run(b)

    _add_section_heading(doc, "Flagship Portfolio Projects (mohit0592.github.io)", compact)
    for proj in data["projects"]:
        bullets = proj.get(bullet_key) or []
        if not bullets:
            continue
        p_proj = doc.add_paragraph()
        p_proj.paragraph_format.space_before = Pt(2 if compact else 4)
        p_proj.paragraph_format.space_after = Pt(1)
        p_proj.paragraph_format.keep_with_next = True
        r_pn = p_proj.add_run(proj["name"])
        r_pn.bold = True
        p_proj.add_run(f"  ({proj['tech']})")
        for b in bullets:
            pb = doc.add_paragraph(style="List Bullet")
            pb.paragraph_format.space_before = Pt(0)
            pb.paragraph_format.space_after = Pt(1 if compact else 2)
            pb.add_run(b)

    _add_section_heading(doc, "Education, Community Leadership & Certifications", compact)
    for ed in data["education"]:
        pe = doc.add_paragraph()
        pe.paragraph_format.space_after = Pt(1)
        r_ed = pe.add_run(ed["school"])
        r_ed.bold = True
        pe.add_run(f" — {ed['degree']} ({ed['dates']})")
    for ld in data.get("leadership", []):
        pl = doc.add_paragraph()
        pl.paragraph_format.space_after = Pt(1)
        r_ld = pl.add_run("Leadership: ")
        r_ld.bold = True
        pl.add_run(ld)
    if data.get("certifications"):
        pc = doc.add_paragraph()
        pc.paragraph_format.space_after = Pt(0)
        r_c = pc.add_run("Certifications & Training: ")
        r_c.bold = True
        pc.add_run(" | ".join(data["certifications"]))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return out_path


def render_html(data: dict[str, Any], variant: str) -> str:
    compact = variant == "1page"
    bullet_key = "bullets_1page" if compact else "bullets_2page"
    hdr = data["header"]
    e = html.escape

    links_html = " &nbsp;|&nbsp; ".join(
        f'<a href="{e(l["url"])}">{e(l["label"])}: {e(l["url"].replace("https://", ""))}</a>'
        for l in hdr["links"]
    )

    skills_html = "\n".join(
        f'<div class="skill-row"><strong>{e(sk["category"])}:</strong> {e(" • ".join(sk["items"]))}</div>'
        for sk in data["skills"]
    )

    exp_blocks: list[str] = []
    for exp in data["experience"]:
        for role in exp["roles"]:
            bullets = role.get(bullet_key) or []
            if not bullets:
                continue
            li_html = "".join(f"<li>{e(b)}</li>" for b in bullets)
            exp_blocks.append(
                f"""
                <div class="entry">
                  <div class="entry-head">
                    <div><strong>{e(role['title'])}</strong> &mdash; {e(exp['company'])} <span class="muted">({e(exp['location'])})</span></div>
                    <div class="dates">{e(role['dates'])}</div>
                  </div>
                  <ul>{li_html}</ul>
                </div>"""
            )

    proj_blocks: list[str] = []
    for proj in data["projects"]:
        bullets = proj.get(bullet_key) or []
        if not bullets:
            continue
        li_html = "".join(f"<li>{e(b)}</li>" for b in bullets)
        proj_blocks.append(
            f"""
            <div class="entry">
              <div class="entry-head">
                <div><strong>{e(proj['name'])}</strong> <span class="muted">({e(proj['tech'])})</span></div>
              </div>
              <ul>{li_html}</ul>
            </div>"""
        )

    ed_html = "".join(
        f'<div class="meta-line"><strong>{e(ed["school"])}</strong> &mdash; {e(ed["degree"])} <span class="muted">({e(ed["dates"])})</span></div>'
        for ed in data["education"]
    )
    lead_html = "".join(f'<div class="meta-line"><strong>Community Leadership:</strong> {e(ld)}</div>' for ld in data.get("leadership", []))
    cert_html = (
        f'<div class="meta-line"><strong>Selected Training &amp; Certifications:</strong> {e(" | ".join(data["certifications"]))}</div>'
        if data.get("certifications")
        else ""
    )

    font_size = "8.7pt" if compact else "9.6pt"
    line_height = "1.22" if compact else "1.34"
    page_margin = "0.34in 0.42in" if compact else "0.48in 0.55in"
    section_gap = "6px" if compact else "10px"
    summary_text = e(data["summary_1page" if compact else "summary_2page"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(hdr['name'])} - Resume ({e(variant)})</title>
<style>
  @page {{ size: letter; margin: {page_margin}; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", Calibri, Arial, sans-serif;
    font-size: {font_size};
    line-height: {line_height};
    color: #111827;
    margin: 0;
    padding: 0;
  }}
  .header {{ text-align: center; margin-bottom: {section_gap}; }}
  .name {{ font-size: {"16pt" if compact else "18pt"}; font-weight: 700; letter-spacing: 0.3px; color: #0f172a; }}
  .title-line {{ font-size: {"9.2pt" if compact else "10pt"}; font-weight: 600; color: #1e3a5f; margin-top: 1px; }}
  .contact {{ font-size: {"8.1pt" if compact else "8.8pt"}; color: #374151; margin-top: 2px; }}
  .contact a {{ color: #1e3a5f; text-decoration: none; }}
  h2 {{
    font-size: {"9.2pt" if compact else "10.2pt"};
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: #1e3a5f;
    border-bottom: 1.2px solid #1e3a5f;
    margin: {section_gap} 0 3px 0;
    padding-bottom: 1px;
    page-break-after: avoid;
  }}
  .summary {{ margin: 0 0 2px 0; }}
  .skill-row {{ margin-bottom: {"1.5px" if compact else "2.5px"}; }}
  .entry {{ margin-bottom: {"4px" if compact else "7px"}; page-break-inside: avoid; }}
  .entry-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }}
  .dates {{ font-weight: 600; color: #374151; white-space: nowrap; font-size: {"8.3pt" if compact else "9pt"}; }}
  .muted {{ color: #4b5563; font-weight: 400; }}
  ul {{ margin: 1.5px 0 0 15px; padding: 0; }}
  li {{ margin-bottom: {"1px" if compact else "2.5px"}; }}
  .meta-line {{ margin-bottom: {"1.5px" if compact else "2.5px"}; }}
</style>
</head>
<body>
  <div class="header">
    <div class="name">{e(hdr['name'])}</div>
    <div class="title-line">{e(hdr['title'])}</div>
    <div class="contact">{e(hdr['location'])} &nbsp;|&nbsp; {e(hdr['email'])} &nbsp;|&nbsp; {e(hdr['phone'])}<br>{links_html}</div>
  </div>
  <h2>Executive Summary</h2>
  <p class="summary">{summary_text}</p>
  <h2>Technical Skills</h2>
  {skills_html}
  <h2>Professional Experience</h2>
  {"".join(exp_blocks)}
  <h2>Selected Portfolio &amp; Data Engineering Projects</h2>
  {"".join(proj_blocks)}
  <h2>Education, Community Leadership &amp; Certifications</h2>
  {ed_html}
  {lead_html}
  {cert_html}
</body>
</html>
"""


def build_pdf_via_edge(html_path: Path, pdf_path: Path) -> None:
    if not EDGE_EXE.exists():
        raise FileNotFoundError(f"Microsoft Edge not found at {EDGE_EXE}")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as profile_dir:
        cmd = [
            str(EDGE_EXE),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Edge PDF export failed: {proc.stderr}\n{proc.stdout}")


def generate_all(data: dict[str, Any], out_dir: Path, render_pdf: bool = True) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}
    for variant, label in [("1page", "1Page"), ("2page", "2Page")]:
        docx_path = out_dir / f"Mohit_Agrawal_Base_Resume_{label}.docx"
        html_path = out_dir / f"_tmp_resume_{label}.html"
        pdf_path = out_dir / f"Mohit_Agrawal_Base_Resume_{label}.pdf"
        build_docx(data, docx_path, variant)
        html_path.write_text(render_html(data, variant), encoding="utf-8")
        outputs[f"docx_{variant}"] = docx_path
        outputs[f"html_{variant}"] = html_path
        if render_pdf and EDGE_EXE.exists():
            build_pdf_via_edge(html_path, pdf_path)
            outputs[f"pdf_{variant}"] = pdf_path
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 1-Page & 2-Page ATS resumes (DOCX + PDF)")
    parser.add_argument("--yaml", type=Path, default=DEFAULT_YAML)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sample", action="store_true", help="Use built-in anonymized sample data")
    parser.add_argument("--no-pdf", action="store_true", help="Skip headless Edge PDF export")
    args = parser.parse_args()

    data = SAMPLE_DATA if args.sample else yaml.safe_load(args.yaml.read_text(encoding="utf-8"))
    outputs = generate_all(data, args.out_dir, render_pdf=not args.no_pdf)
    for k, path in outputs.items():
        print(f"Generated {k}: {path}")


if __name__ == "__main__":
    main()
