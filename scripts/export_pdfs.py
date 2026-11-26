"""
Convert University Markdown Documentation to Styled PDFs
========================================================
Converts PORTFOLIO_REPORT.md, TEST_CASE_DOCUMENTATION.md, and
STUDENT_UNDERTAKING.md into clean PDF files under docs/pdf/ using
styled print-ready HTML and headless Chrome/Edge.
"""

import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
PDF_DIR = DOCS_DIR / "pdf"

TARGETS = [
    ("PORTFOLIO_REPORT.md", "PORTFOLIO_REPORT.pdf", "Portfolio of Work — Abdul Razzaq (326271)"),
    ("TEST_CASE_DOCUMENTATION.md", "TEST_CASE_DOCUMENTATION.pdf", "Test Specification & Execution Matrix"),
    ("STUDENT_UNDERTAKING.md", "STUDENT_UNDERTAKING.pdf", "Student Undertaking — Abdul Razzaq (326271)"),
]

ARCHITECTURE_SVG = """
<div class="diagram-box">
<svg viewBox="0 0 820 475" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial, sans-serif">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>

  <!-- Tier 1: Verification Suites -->
  <rect x="15" y="10" width="790" height="104" rx="8" fill="#e1f5fe" stroke="#0288d1" stroke-width="1.5"/>
  <text x="30" y="31" font-size="12" font-weight="700" fill="#01579b">Pytest + Hypothesis Verification Suite (264 / 264 Passed)</text>

  <rect x="28" y="44" width="142" height="54" rx="6" fill="#ffffff" stroke="#0288d1" stroke-width="1.2"/>
  <text x="99" y="66" font-size="9.4" font-weight="700" text-anchor="middle" fill="#0f172a">test_modules.py</text>
  <text x="99" y="83" font-size="8.8" text-anchor="middle" fill="#334155">33 Module Tests</text>

  <rect x="180" y="44" width="166" height="54" rx="6" fill="#ffffff" stroke="#0288d1" stroke-width="1.2"/>
  <text x="263" y="66" font-size="9.4" font-weight="700" text-anchor="middle" fill="#0f172a">test_classes_methods.py</text>
  <text x="263" y="83" font-size="8.8" text-anchor="middle" fill="#334155">129 Class &amp; Method</text>

  <rect x="356" y="44" width="140" height="54" rx="6" fill="#ffffff" stroke="#0288d1" stroke-width="1.2"/>
  <text x="426" y="66" font-size="9.4" font-weight="700" text-anchor="middle" fill="#0f172a">test_functions.py</text>
  <text x="426" y="83" font-size="8.8" text-anchor="middle" fill="#334155">91 Parametrized</text>

  <rect x="506" y="44" width="150" height="54" rx="6" fill="#ffffff" stroke="#0288d1" stroke-width="1.2"/>
  <text x="581" y="66" font-size="9.4" font-weight="700" text-anchor="middle" fill="#0f172a">test_property_fuzzing.py</text>
  <text x="581" y="83" font-size="8.8" text-anchor="middle" fill="#334155">6 Hypothesis Fuzz</text>

  <rect x="666" y="44" width="126" height="54" rx="6" fill="#ffffff" stroke="#0288d1" stroke-width="1.2"/>
  <text x="729" y="66" font-size="9.4" font-weight="700" text-anchor="middle" fill="#0f172a">test_novel_engines.py</text>
  <text x="729" y="83" font-size="8.8" text-anchor="middle" fill="#334155">5 Engine Gates</text>

  <!-- Tier 2: Flask-RESTX Backend -->
  <rect x="15" y="146" width="790" height="148" rx="8" fill="#f3e5f5" stroke="#7b1fa2" stroke-width="1.5"/>
  <text x="30" y="167" font-size="12" font-weight="700" fill="#4a148c">Cloud Self-Service Portal Backend (100% Line &amp; Branch Coverage)</text>

  <rect x="35" y="182" width="175" height="48" rx="6" fill="#ffffff" stroke="#7b1fa2" stroke-width="1.2"/>
  <text x="122" y="203" font-size="9.8" font-weight="700" text-anchor="middle" fill="#0f172a">app/__init__.py &amp; models.py</text>
  <text x="122" y="219" font-size="8.8" text-anchor="middle" fill="#334155">Factory, Handlers &amp; 12 Models</text>

  <rect x="230" y="182" width="175" height="48" rx="6" fill="#ffffff" stroke="#7b1fa2" stroke-width="1.2"/>
  <text x="317" y="203" font-size="10.8" font-weight="700" text-anchor="middle" fill="#0f172a">app/resources.py</text>
  <text x="317" y="219" font-size="9.3" text-anchor="middle" fill="#334155">11 Endpoints &amp; Error Mapper</text>

  <rect x="425" y="182" width="180" height="48" rx="6" fill="#ffffff" stroke="#7b1fa2" stroke-width="1.2"/>
  <text x="515" y="203" font-size="10.8" font-weight="700" text-anchor="middle" fill="#0f172a">app/validators.py</text>
  <text x="515" y="219" font-size="9.3" text-anchor="middle" fill="#334155">5 Pure Validation &amp; RBAC</text>

  <rect x="625" y="182" width="165" height="48" rx="6" fill="#ffffff" stroke="#7b1fa2" stroke-width="1.2"/>
  <text x="707" y="203" font-size="10.8" font-weight="700" text-anchor="middle" fill="#0f172a">/api/v1 Namespaces</text>
  <text x="707" y="219" font-size="9.3" text-anchor="middle" fill="#334155">Auth, VM, Vol, Net, Quota</text>

  <rect x="195" y="244" width="430" height="36" rx="6" fill="#ffffff" stroke="#7b1fa2" stroke-width="1.2"/>
  <text x="410" y="266" font-size="10.5" font-weight="700" text-anchor="middle" fill="#0f172a">app/services.py — AuthToken, Quota, Compute, Storage, Network Services</text>

  <!-- Tier 3: 4 Novel QA Engines & Dashboard -->
  <rect x="15" y="328" width="790" height="132" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="1.5"/>
  <text x="30" y="349" font-size="12" font-weight="700" fill="#92400e">Novel QA &amp; Verification Engines (tools/) &amp; Visual Telemetry</text>

  <rect x="30" y="364" width="180" height="52" rx="6" fill="#ffffff" stroke="#d97706" stroke-width="1.2"/>
  <text x="120" y="385" font-size="10.3" font-weight="700" text-anchor="middle" fill="#0f172a">mutation_tester.py</text>
  <text x="120" y="402" font-size="9.3" text-anchor="middle" fill="#334155">70/70 Mutants Killed (100%)</text>

  <rect x="225" y="364" width="185" height="52" rx="6" fill="#ffffff" stroke="#d97706" stroke-width="1.2"/>
  <text x="317" y="385" font-size="10.3" font-weight="700" text-anchor="middle" fill="#0f172a">dead_code_eliminator.py</text>
  <text x="317" y="402" font-size="9.3" text-anchor="middle" fill="#334155">AST + Coverage Fusion Pruner</text>

  <rect x="425" y="364" width="180" height="52" rx="6" fill="#ffffff" stroke="#d97706" stroke-width="1.2"/>
  <text x="515" y="385" font-size="10.3" font-weight="700" text-anchor="middle" fill="#0f172a">chaos_schema_gate.py</text>
  <text x="515" y="402" font-size="9.3" text-anchor="middle" fill="#334155">0 Drifts | 6/6 Chaos Rollbacks</text>

  <rect x="620" y="364" width="170" height="52" rx="6" fill="#ffffff" stroke="#16a34a" stroke-width="1.4"/>
  <text x="705" y="385" font-size="10.3" font-weight="700" text-anchor="middle" fill="#14532d">build_dashboard.py</text>
  <text x="705" y="402" font-size="9.3" text-anchor="middle" fill="#166534">reports/qa_dashboard.html</text>

  <text x="410" y="445" font-size="10" font-weight="600" text-anchor="middle" fill="#78350f">JSON Telemetry: coverage.json + mutation_report.json + dead_code_report.json + chaos_drift_report.json</text>

  <!-- Connectors -->
  <line x1="263" y1="98" x2="263" y2="144" stroke="#475569" stroke-width="1.4" marker-end="url(#arrow)"/>
  <line x1="581" y1="98" x2="581" y2="144" stroke="#475569" stroke-width="1.4" marker-end="url(#arrow)"/>
  <line x1="317" y1="230" x2="317" y2="242" stroke="#475569" stroke-width="1.3" marker-end="url(#arrow)"/>
  <line x1="410" y1="280" x2="410" y2="326" stroke="#475569" stroke-width="1.4" marker-end="url(#arrow)"/>
</svg>
</div>
"""


def find_browser() -> str:
    """Locate headless Chrome or Edge executable on Windows."""
    candidates = [
        shutil.which("chrome"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    raise RuntimeError("No headless Chromium/Edge browser found for PDF export.")


def format_inline(text: str) -> str:
    """Convert inline markdown (code, bold, italic, links) safely to HTML."""
    code_tokens = []

    def _save_code(match):
        code_tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _save_code, text)
    text = text.replace("&nbsp;", "\x00NBSP\x00")
    text = html.escape(text)
    text = text.replace("\x00NBSP\x00", "&nbsp;")
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)

    for idx, token in enumerate(code_tokens):
        text = text.replace(f"\x00CODE{idx}\x00", token)
    return text


def md_to_html_body(md_text: str) -> str:
    """Convert subset of GitHub-Flavored Markdown used in docs into HTML."""
    lines = md_text.splitlines()
    out = []
    i = 0
    in_ul = False
    in_ol = False
    ol_counter = 0

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Fenced code blocks & mermaid diagrams
        if stripped.startswith("```"):
            close_lists()
            ol_counter = 0
            lang = stripped[3:].strip().lower()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if lang == "mermaid":
                out.append(ARCHITECTURE_SVG)
            else:
                out.append(f'<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>')
            i += 1
            continue

        # Blank line (keep ordered list numbering across blank lines)
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", stripped):
            close_lists()
            ol_counter = 0
            out.append("<hr>")
            i += 1
            continue

        # Headings
        h_match = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if h_match:
            close_lists()
            ol_counter = 0
            level = len(h_match.group(1))
            out.append(f"<h{level}>{format_inline(h_match.group(2))}</h{level}>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            close_lists()
            ol_counter = 0
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote>{'<br>'.join(format_inline(q) for q in quote_lines)}</blockquote>")
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            close_lists()
            ol_counter = 0
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            alignments = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            i += 2
            table_html = ["<table><thead><tr>"]
            for idx, h in enumerate(headers):
                align = "right" if idx < len(alignments) and alignments[idx].endswith(":") and not alignments[idx].startswith(":") else "left"
                table_html.append(f'<th style="text-align:{align}">{format_inline(h)}</th>')
            table_html.append("</tr></thead><tbody>")
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                table_html.append("<tr>")
                for idx, cell in enumerate(cells):
                    align = "right" if idx < len(alignments) and alignments[idx].endswith(":") and not alignments[idx].startswith(":") else "left"
                    table_html.append(f'<td style="text-align:{align}">{format_inline(cell)}</td>')
                table_html.append("</tr>")
                i += 1
            table_html.append("</tbody></table>")
            out.append("".join(table_html))
            continue

        # Ordered list (check indentation: top-level numbered items)
        ol_match = re.match(r"^(\d+)\.\s+(.+)$", line)
        if ol_match:
            if in_ul:
                out.append("</ul>")
                in_ul = False
            num = int(ol_match.group(1))
            if not in_ol:
                ol_counter = num
                out.append(f'<ol start="{ol_counter}">')
                in_ol = True
            else:
                ol_counter += 1
            out.append(f"<li>{format_inline(ol_match.group(2))}")
            # Collect any nested bullet sub-items immediately following
            i += 1
            nested = []
            while i < len(lines):
                sub = re.match(r"^\s{2,}[-*]\s+(.+)$", lines[i])
                if not sub:
                    break
                nested.append(sub.group(1))
                i += 1
            if nested:
                out.append("<ul>" + "".join(f"<li>{format_inline(n)}</li>" for n in nested) + "</ul>")
            out.append("</li>")
            continue

        # Top-level unordered list
        ul_match = re.match(r"^[-*]\s+(.+)$", stripped)
        if ul_match:
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{format_inline(ul_match.group(1))}</li>")
            i += 1
            continue

        # Paragraph
        close_lists()
        ol_counter = 0
        para_lines = [stripped]
        start_idx = i
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", "|", ">", "```")) or re.match(r"^[-*]\s+", nxt) or re.match(r"^-{3,}$", nxt) or re.match(r"^\d+\.\s+", nxt):
                break
            para_lines.append(nxt)
            i += 1
        use_br = len(para_lines) > 1 and any(lines[j].endswith("  ") for j in range(start_idx, i - 1))
        joined = "<br>".join(format_inline(p) for p in para_lines) if use_br else " ".join(format_inline(p) for p in para_lines)
        out.append(f"<p>{joined}</p>")

    close_lists()
    return "\n".join(out)


def build_html_document(title: str, body_html: str, landscape: bool = False, compact: bool = False) -> str:
    """Wrap rendered HTML body in an academic print stylesheet."""
    page_size = "A4 landscape" if landscape else "A4 portrait"
    font_pt = "9.3pt" if compact else "10pt"
    table_pt = "7.9pt" if landscape else ("8.8pt" if compact else "9pt")
    cell_pad = "3.5px 5px" if landscape else ("4px 6px" if compact else "5px 7px")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  @page {{
    size: {page_size};
    margin: 11mm 12mm 12mm 12mm;
  }}
  body {{
    font-family: "Segoe UI", Arial, Helvetica, sans-serif;
    font-size: {font_pt};
    line-height: 1.42;
    color: #1e293b;
    margin: 0;
  }}
  h1 {{
    font-size: 17pt;
    color: #0f172a;
    border-bottom: 2px solid #0284c7;
    padding-bottom: 5px;
    margin: 0 0 6px 0;
  }}
  h2 {{
    font-size: 12.2pt;
    color: #0369a1;
    margin: 12px 0 5px 0;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.6pt;
    color: #1e293b;
    margin: 10px 0 4px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  p, li {{
    margin: 3px 0;
    orphans: 3;
    widows: 3;
  }}
  ul, ol {{
    margin: 3px 0 6px 0;
    padding-left: 20px;
  }}
  hr {{
    border: none;
    border-top: 1px solid #cbd5e1;
    margin: 9px 0;
  }}
  blockquote {{
    margin: 6px 0;
    padding: 7px 11px;
    background: #f1f5f9;
    border-left: 3px solid #0284c7;
    color: #334155;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.4pt;
    background: #f1f5f9;
    padding: 1px 3px;
    border-radius: 3px;
    color: #0f172a;
  }}
  pre {{
    background: #0f172a;
    color: #f8fafc;
    padding: 9px 11px;
    border-radius: 6px;
    font-size: 8.2pt;
    line-height: 1.36;
    overflow-x: auto;
    white-space: pre-wrap;
    page-break-inside: avoid;
  }}
  pre code {{
    background: transparent;
    color: inherit;
    padding: 0;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 10px 0;
    font-size: {table_pt};
  }}
  thead {{
    display: table-header-group;
  }}
  tr {{
    page-break-inside: avoid;
  }}
  th {{
    background: #0369a1;
    color: #ffffff;
    font-weight: 600;
    padding: {cell_pad};
    border: 1px solid #0284c7;
    text-align: left;
  }}
  td {{
    padding: {cell_pad};
    border: 1px solid #cbd5e1;
    vertical-align: top;
    overflow-wrap: break-word;
    word-break: normal;
  }}
  td:first-child {{
    white-space: nowrap;
  }}
  tbody tr:nth-child(even) {{
    background: #f8fafc;
  }}
  .diagram-box {{
    margin: 8px 0 12px 0;
    page-break-inside: avoid;
  }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    browser = find_browser()

    with tempfile.TemporaryDirectory() as tmpdir:
        for md_name, pdf_name, title in TARGETS:
            md_path = DOCS_DIR / md_name
            pdf_path = PDF_DIR / pdf_name
            md_text = md_path.read_text(encoding="utf-8")
            body_html = md_to_html_body(md_text)
            landscape = md_name == "TEST_CASE_DOCUMENTATION.md"
            compact = md_name == "STUDENT_UNDERTAKING.md"
            full_html = build_html_document(title, body_html, landscape=landscape, compact=compact)

            html_path = Path(tmpdir) / f"{md_path.stem}.html"
            html_path.write_text(full_html, encoding="utf-8")

            cmd = [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                html_path.as_uri(),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            size_kb = pdf_path.stat().st_size / 1024
            print(f"Exported {pdf_path.name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
