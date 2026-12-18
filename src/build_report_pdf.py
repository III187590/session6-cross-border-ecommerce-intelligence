"""Build the PDF version of the business insights report.

The written report lives in reports/insight_report.md. This script renders it
to a print-ready HTML file (with native SVG charts from the processed data)
and uses the locally installed Microsoft Edge in headless mode to export a PDF.
Page footers and page numbers are then stamped with PyMuPDF.

Usage:
    python src/build_report_pdf.py
"""

from __future__ import annotations

import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import markdown
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = ROOT / "reports" / "insight_report.md"
REPORT_HTML = ROOT / "reports" / "insight_report.html"
REPORT_PDF = ROOT / "reports" / "Cross-Border_E-commerce_Insight_Report.pdf"
PROCESSED = ROOT / "data" / "processed"

TEAL = "#157A76"
TEAL_LIGHT = "#DDF1EF"
BLUE = "#2D5B8F"
NAVY = "#0B1F33"
GRAY = "#5D7285"
GRID = "#DCE5EE"


def find_edge() -> Path:
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("Microsoft Edge was not found; install Edge or edit find_edge().")


def priority_chart_svg() -> str:
    priority = pd.read_csv(PROCESSED / "market_priority_ranking.csv").head(10)
    width, height = 690, 306
    left, right, top, bottom = 142, 54, 22, 34
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_score = 100.0
    row_h = plot_h / len(priority)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Top 10 priority markets">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#FFFFFF"/>',
        f'<text x="0" y="12" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="{NAVY}">Top 10 priority markets (0–100 score)</text>',
    ]
    for tick in range(0, 101, 20):
        x = left + plot_w * tick / max_score
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 14}" font-family="Segoe UI, Arial, sans-serif" font-size="8.5" fill="{GRAY}" text-anchor="middle">{tick}</text>')

    for i, row in enumerate(priority.itertuples(index=False)):
        y = top + i * row_h + 2
        bar_h = row_h - 5
        bar_w = plot_w * float(row.priority_score) / max_score
        color = TEAL if str(row.tier).startswith("Tier 1") else BLUE
        parts.append(f'<text x="{left - 8}" y="{y + bar_h * 0.68:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="9.2" fill="{NAVY}" text-anchor="end">{html.escape(str(row.country))}</text>')
        parts.append(f'<rect x="{left}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="2.5" fill="{color}"/>')
        parts.append(f'<text x="{left + bar_w + 5:.1f}" y="{y + bar_h * 0.68:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="8.8" font-weight="700" fill="{color}">{float(row.priority_score):.1f}</text>')

    parts.append(f'<rect x="{width - 120}" y="0" width="10" height="10" rx="2" fill="{TEAL}"/><text x="{width - 106}" y="9" font-family="Segoe UI, Arial, sans-serif" font-size="8.5" fill="{GRAY}">Tier 1</text>')
    parts.append(f'<rect x="{width - 62}" y="0" width="10" height="10" rx="2" fill="{BLUE}"/><text x="{width - 48}" y="9" font-family="Segoe UI, Arial, sans-serif" font-size="8.5" fill="{GRAY}">Tier 2</text>')
    parts.append("</svg>")
    return "".join(parts)


def weight_chart_svg() -> str:
    curve = pd.read_csv(PROCESSED / "epacket_weight_curve.csv").sort_values("weight_oz")
    width, height = 690, 268
    left, right, top, bottom = 50, 20, 26, 38
    plot_w = width - left - right
    plot_h = height - top - bottom
    max_x = float(curve["weight_oz"].max())
    max_y = 40.0

    def sx(v: float) -> float:
        return left + plot_w * (v / max_x)

    def sy(v: float) -> float:
        return top + plot_h * (1 - v / max_y)

    pts = " ".join(f"{sx(float(r.weight_oz)):.1f},{sy(float(r.median_rate_usd)):.1f}" for r in curve.itertuples(index=False))
    area_pts = f"{sx(0):.1f},{sy(0):.1f} " + pts + f" {sx(max_x):.1f},{sy(0):.1f}"

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Median ePacket shipping rate by parcel weight">',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#FFFFFF"/>',
        f'<text x="0" y="12" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="{NAVY}">Median ePacket rate by parcel weight (41 destinations)</text>',
    ]
    for tick in [0, 10, 20, 30, 40]:
        y = sy(tick)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{left - 7}" y="{y + 3:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="8.2" fill="{GRAY}" text-anchor="end">${tick}</text>')
    for tick in [1, 8, 16, 32, 48, 64]:
        x = sx(tick)
        parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" stroke="#EDF2F7" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 20}" font-family="Segoe UI, Arial, sans-serif" font-size="8.2" fill="{GRAY}" text-anchor="middle">{tick} oz</text>')

    parts.append(f'<polygon points="{area_pts}" fill="{TEAL_LIGHT}"/>')
    parts.append(f'<polyline points="{pts}" fill="none" stroke="{TEAL}" stroke-width="2.6" stroke-linejoin="round"/>')

    for weight in [1, 8, 16, 32, 70.4]:
        row = curve[curve["weight_oz"] == weight].iloc[0]
        x, y = sx(float(row.weight_oz)), sy(float(row.median_rate_usd))
        label = f"${float(row.median_rate_usd):.2f}"
        text_y = y - 9 if weight not in (1, 70.4) else y - 10
        anchor = "middle"
        if weight == 1:
            anchor = "start"
        if weight == 70.4:
            anchor = "end"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.3" fill="{NAVY}"/>')
        parts.append(f'<text x="{x:.1f}" y="{text_y:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="8.6" font-weight="700" fill="{NAVY}" text-anchor="{anchor}">{label}</text>')

    parts.append(f'<text x="{left + plot_w / 2:.1f}" y="{height - 5}" font-family="Segoe UI, Arial, sans-serif" font-size="8.5" fill="{GRAY}" text-anchor="middle">Parcel weight (oz) · slope $8.01/lb · fixed base $5.48 · R² 0.72</text>')
    parts.append("</svg>")
    return "".join(parts)


CSS = f"""
@page {{ size: A4; margin: 15mm 14mm 16mm 14mm; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{
  font-family: "Segoe UI", "Helvetica Neue", Arial, "Microsoft YaHei", sans-serif;
  color: {NAVY};
  font-size: 9.7pt;
  line-height: 1.48;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
.cover {{
  height: 254mm;
  padding: 25mm 19mm 17mm 19mm;
  border-radius: 14px;
  color: #FFFFFF;
  background: linear-gradient(140deg, #081A2C 0%, #0F3D50 48%, {TEAL} 100%);
  page-break-after: always;
  position: relative;
  overflow: hidden;
}}
.cover .watermark {{
  position: absolute;
  right: -35mm;
  bottom: -35mm;
  width: 150mm;
  height: 150mm;
  border-radius: 50%;
  border: 26mm solid rgba(255,255,255,0.055);
}}
.cover .eyebrow {{
  font-size: 8.6pt;
  letter-spacing: 1.8px;
  text-transform: uppercase;
  color: #9FDAD5;
  font-weight: 700;
}}
.cover h1 {{
  margin: 13mm 0 4mm 0;
  font-size: 29pt;
  line-height: 1.13;
  font-weight: 800;
  letter-spacing: -0.4px;
  max-width: 150mm;
}}
.cover .subtitle {{
  font-size: 11.2pt;
  line-height: 1.55;
  color: #CFE5EA;
  max-width: 138mm;
}}
.cover .rule {{ width: 30mm; height: 2.4mm; border-radius: 2mm; background: #5BC9BF; margin: 9mm 0 8mm 0; }}
.cover .meta {{
  font-size: 9.5pt;
  line-height: 1.7;
  color: #E7F2F5;
}}
.cover .meta b {{ color: #FFFFFF; }}
.cover .kpi-row {{
  display: flex;
  gap: 3.2mm;
  margin-top: 12mm;
}}
.cover .kpi {{
  flex: 1;
  padding: 4.2mm 4mm;
  border: 1px solid rgba(255,255,255,0.22);
  background: rgba(255,255,255,0.08);
  border-radius: 3mm;
}}
.cover .kpi .value {{ font-size: 17pt; font-weight: 800; line-height: 1.15; }}
.cover .kpi .label {{ font-size: 7.4pt; color: #BFDDE2; margin-top: 1.2mm; line-height: 1.35; }}
.cover .foot {{
  position: absolute;
  left: 19mm;
  right: 19mm;
  bottom: 14mm;
  border-top: 1px solid rgba(255,255,255,0.22);
  padding-top: 4mm;
  font-size: 8.2pt;
  color: #BFDDE2;
  display: flex;
  justify-content: space-between;
}}
.content {{ padding-top: 1mm; }}
.report-line {{
  display: flex;
  justify-content: space-between;
  border-bottom: 1px solid {GRID};
  padding-bottom: 2.5mm;
  margin-bottom: 5mm;
  color: {GRAY};
  font-size: 8.4pt;
}}
h2 {{
  break-before: page;
  page-break-before: always;
  font-size: 16.5pt;
  line-height: 1.25;
  color: {NAVY};
  margin: 0 0 3mm 0;
  padding-bottom: 2mm;
  border-bottom: 2.2px solid {TEAL};
}}
h2:first-of-type {{ break-before: auto; page-break-before: auto; }}
h3 {{ font-size: 11.4pt; margin: 6mm 0 2mm 0; color: #123A4D; break-after: avoid; page-break-after: avoid; }}
h4 {{ font-size: 10pt; margin: 4mm 0 1.5mm 0; color: #123A4D; }}
p {{ margin: 0 0 2.4mm 0; }}
ul, ol {{ margin: 0 0 2.8mm 0; padding-left: 5.2mm; }}
li {{ margin-bottom: 1.2mm; }}
strong {{ color: #0A2A3D; }}
hr {{ border: none; border-top: 1px solid {GRID}; margin: 4mm 0; }}
table {{
  width: 100%;
  border-collapse: collapse;
  margin: 2.5mm 0 4.2mm 0;
  font-size: 8.25pt;
  line-height: 1.35;
  page-break-inside: auto;
}}
thead {{ display: table-header-group; }}
tr {{ page-break-inside: avoid; }}
th {{
  background: #EAF3F4;
  color: #0C3140;
  text-align: left;
  padding: 2mm 1.7mm;
  border-bottom: 1.4px solid #9BC9C5;
  font-weight: 700;
}}
td {{
  padding: 1.65mm 1.7mm;
  border-bottom: 0.6px solid {GRID};
  vertical-align: top;
  overflow-wrap: anywhere;
}}
tbody tr:nth-child(even) td {{ background: #F8FBFC; }}
code, pre {{
  font-family: Consolas, "Courier New", monospace;
}}
pre {{
  background: #0D2436;
  color: #E3F2F4;
  padding: 3mm 3.5mm;
  border-radius: 2.2mm;
  font-size: 8.2pt;
  line-height: 1.5;
  white-space: pre-wrap;
  page-break-inside: avoid;
}}
pre code {{ color: inherit; background: transparent; }}
.chart-card {{
  border: 1px solid {GRID};
  border-radius: 3mm;
  padding: 4mm 4mm 2mm 4mm;
  margin: 3mm 0 4.5mm 0;
  background: #FFFFFF;
  page-break-inside: avoid;
}}
.chart-caption {{ font-size: 7.8pt; color: {GRAY}; margin-top: 1.2mm; line-height: 1.35; }}
.callout {{
  background: #EAF6F5;
  border-left: 3.5px solid {TEAL};
  border-radius: 0 2mm 2mm 0;
  padding: 3mm 4mm;
  margin: 3mm 0 4mm 0;
  page-break-inside: avoid;
}}
.callout p:last-child {{ margin-bottom: 0; }}
a {{ color: {TEAL}; text-decoration: none; }}
"""


def build_html() -> str:
    raw = REPORT_MD.read_text(encoding="utf-8")
    body_md = raw.split("## Executive summary", 1)[1]
    body_md = "## Executive summary" + body_md
    body_html = markdown.markdown(body_md, extensions=["tables", "sane_lists"])

    priority_block = (
        '<div class="chart-card">'
        + priority_chart_svg()
        + '<div class="chart-caption">Priority score = 60% market opportunity + 25% historical retail demand + 15% shipping cost score. '
          'Tier 1 (teal) = top five test-and-learn markets; Tier 2 (blue) = next seven scale markets.</div></div>'
    )
    weight_block = (
        '<div class="chart-card">'
        + weight_chart_svg()
        + '<div class="chart-caption">Median of 41 destination tariffs at each of 71 weight tiers. The fixed base fee dominates light parcels; '
          'doubling from 8 oz to 16 oz adds 37%, while 1 oz to 16 oz adds 135%.</div></div>'
    )
    body_html = body_html.replace("<h2>1. Data collection</h2>", priority_block + "<h2>1. Data collection</h2>", 1)
    body_html = body_html.replace("<h3>3.5 Are there seasonal patterns?</h3>", weight_block + "<h3>3.5 Are there seasonal patterns?</h3>", 1)

    cover = f"""
    <section class="cover">
      <div class="watermark"></div>
      <div class="eyebrow">Data Engineering · Session 6 · Business Insight Report</div>
      <h1>Cross-Border<br/>E-commerce Data Intelligence</h1>
      <div class="subtitle">A working intelligence platform turning five real public data sources into a two-wave market and product strategy for a Chinese small-parcel exporter.</div>
      <div class="rule"></div>
      <div class="meta">
        <b>Author:</b> 张家好<br/>
        <b>Course:</b> Data Engineering · Session 6<br/>
        <b>Date:</b> 18 December 2026<br/>
        <b>Deliverables:</b> PDF report · Streamlit dashboard · reproducible pipeline
      </div>
      <div class="kpi-row">
        <div class="kpi"><div class="value">5</div><div class="label">real public data sources</div></div>
        <div class="kpi"><div class="value">978,793</div><div class="label">clean transaction rows analysed</div></div>
        <div class="kpi"><div class="value">150</div><div class="label">economies scored</div></div>
        <div class="kpi"><div class="value">41</div><div class="label">ePacket destinations benchmarked</div></div>
      </div>
      <div class="foot">
        <span>Cross-Border E-commerce Intelligence Platform</span>
        <span>Data Engineering · Session 6</span>
      </div>
    </section>
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Cross-Border E-commerce Data Intelligence — Business Insight Report</title>
<style>{CSS}</style>
</head>
<body>
{cover}
<main class="content">
  <div class="report-line">
    <span>Business Insight Report · Cross-Border E-commerce Data Intelligence</span>
    <span>张家好 · 18 December 2026</span>
  </div>
  {body_html}
</main>
</body>
</html>
"""


def export_pdf() -> None:
    edge = find_edge()
    html_text = build_html()
    REPORT_HTML.write_text(html_text, encoding="utf-8", newline="\n")

    with tempfile.TemporaryDirectory(prefix="ecom_report_") as profile_dir:
        cmd = [
            str(edge),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile_dir}",
            f"--print-to-pdf={REPORT_PDF}",
            REPORT_HTML.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0 or not REPORT_PDF.exists():
            raise RuntimeError(f"Edge PDF export failed: {result.stderr[-1000:]}")


def stamp_footers() -> int:
    import pymupdf

    doc = pymupdf.open(REPORT_PDF)
    doc.set_metadata({
        "title": "Cross-Border E-commerce Data Intelligence — Business Insight Report",
        "author": "张家好",
        "subject": "Data Engineering Session 6 — Cross-Border E-commerce Intelligence Platform",
        "keywords": "cross-border e-commerce, data engineering, market prioritization, Streamlit",
    })
    page_count = doc.page_count
    for index, page in enumerate(doc):
        if index == 0:
            continue
        width, height = page.rect.width, page.rect.height
        y = height - 22
        page.draw_line((40, y - 9), (width - 40, y - 9), color=(0.85, 0.88, 0.91), width=0.5)
        page.insert_text((40, y + 1), "Cross-Border E-commerce Data Intelligence · Data Engineering Session 6",
                         fontsize=7.2, color=(0.36, 0.45, 0.52))
        label = f"Page {index + 1} of {page_count}"
        page.insert_text((width - 40 - pymupdf.get_text_length(label, fontname="helv", fontsize=7.2), y + 1),
                         label, fontsize=7.2, color=(0.36, 0.45, 0.52))
    temp_path = REPORT_PDF.with_suffix(".tmp.pdf")
    doc.save(temp_path, garbage=4, deflate=True)
    doc.close()
    temp_path.replace(REPORT_PDF)
    return page_count


def main() -> None:
    REPORT_PDF.parent.mkdir(parents=True, exist_ok=True)
    export_pdf()
    pages = stamp_footers()
    print(f"Wrote {REPORT_PDF} ({pages} pages)")
    print(f"Wrote {REPORT_HTML}")


if __name__ == "__main__":
    main()