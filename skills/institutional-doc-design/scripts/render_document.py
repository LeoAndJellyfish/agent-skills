#!/usr/bin/env python3
"""Render structured Markdown + YAML frontmatter into standalone print-ready HTML and optional A4 PDF."""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
ASSETS_DIR = SKILL_ROOT / "assets"
THEMES_DIR = ASSETS_DIR / "themes"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _frontmatter import split_frontmatter

THEMES = ("un-official", "academic-journal", "legal-brief", "strategy-brief", "equity-research")

FOOTNOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")
FOOTNOTE_REF_RE = re.compile(r"\[\^([^\]]+)\]")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)$")
HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,})\s*$")
UL_RE = re.compile(r"^\s*[-*+]\s+(.+)$")
OL_RE = re.compile(r"^\s*\d+\.\s+(.+)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*$")
CALLOUT_RE = re.compile(r"^\[!(NOTE|SUMMARY|IMPORTANT|WARNING|TIP)\]\s*(.*)$", re.IGNORECASE)
EXHIBIT_RE = re.compile(r"^(?:Exhibit\s+\d+|Figure\s+\d+|表\s*\d+|图\s*\d+)\s*[：:.]", re.IGNORECASE)
SOURCE_RE = re.compile(r"^(?:Source|Note|Sources|Notes|来源|数据来源|注|口径)\s*[：:]", re.IGNORECASE)
NUMERIC_CELL_RE = re.compile(r"^[+-]?(?:[$¥€£])?\s*\(?\s*\d[\d,]*(?:\.\d+)?\s*(?:%|倍|天|年|x)?\s*\)?(?:%|倍|天|年|x)?$")
NEGATIVE_CELL_RE = re.compile(r"^\(\s*(?:[$¥€£])?\d[\d,]*(?:\.\d+)?%?\s*\)$|^-\s*(?:[$¥€£])?\d")
TOTAL_ROW_RE = re.compile(r"^(?:合计|总计|小计|(?:Total|Subtotal)\b)", re.IGNORECASE)


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _extract_footnotes(body: str) -> tuple[str, dict[str, str]]:
    lines = body.splitlines()
    kept: list[str] = []
    defs: dict[str, str] = {}
    current_id: str | None = None

    for line in lines:
        m = FOOTNOTE_DEF_RE.match(line)
        if m:
            current_id = m.group(1).strip()
            defs[current_id] = m.group(2).strip()
            continue
        if current_id is not None:
            if line.startswith(("    ", "\t")):
                defs[current_id] = (defs[current_id] + " " + line.strip()).strip()
                continue
            if line.strip() == "":
                current_id = None
                continue
            current_id = None
        kept.append(line)

    return "\n".join(kept), defs


class InlineRenderer:
    def __init__(self, footnote_defs: dict[str, str]) -> None:
        self.footnote_defs = footnote_defs
        self.footnote_order: list[str] = []

    def _ref_num(self, fn_id: str) -> int:
        if fn_id not in self.footnote_order:
            self.footnote_order.append(fn_id)
        return self.footnote_order.index(fn_id) + 1

    def render(self, text: str) -> str:
        # Protect inline code spans first
        code_tokens: list[str] = []

        def _stash_code(match: re.Match[str]) -> str:
            idx = len(code_tokens)
            code_tokens.append(f"<code>{_esc(match.group(1))}</code>")
            return f"\x00CODE{idx}\x00"

        work = re.sub(r"`([^`]+)`", _stash_code, text)
        work = _esc(work)

        # Links [label](url)
        work = re.sub(
            r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+)\)",
            r'<a href="\2">\1</a>',
            work,
        )
        # Bold & italic
        work = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", work)
        work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

        # Footnote references
        def _replace_fn(match: re.Match[str]) -> str:
            fid = match.group(1).strip()
            num = self._ref_num(fid)
            return f'<sup class="fn-ref"><a href="#fn-{num}" id="fnref-{num}">[{num}]</a></sup>'

        work = FOOTNOTE_REF_RE.sub(_replace_fn, work)

        for idx, code_html in enumerate(code_tokens):
            work = work.replace(f"\x00CODE{idx}\x00", code_html)
        return work

    def render_footnotes_section(self) -> str:
        if not self.footnote_order:
            return ""
        items: list[str] = []
        for idx, fid in enumerate(self.footnote_order, start=1):
            raw_def = self.footnote_defs.get(fid, f"Footnote {fid}")
            items.append(f'<li id="fn-{idx}">{self.render(raw_def)} <a href="#fnref-{idx}">&#8617;</a></li>')
        return '<section class="footnotes"><ol>' + "".join(items) + "</ol></section>"


def _split_pipe_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _render_table(header_line: str, body_lines: list[str], inline: InlineRenderer) -> str:
    headers = _split_pipe_row(header_line)
    rows = [_split_pipe_row(line) for line in body_lines]

    # Detect numeric columns across rows
    col_count = len(headers)
    numeric_cols: list[bool] = []
    for col_idx in range(col_count):
        vals = [r[col_idx] for r in rows if col_idx < len(r) and r[col_idx].strip() not in ("", "-", "—", "N/A")]
        is_num = bool(vals) and all(NUMERIC_CELL_RE.match(v.strip()) for v in vals)
        numeric_cols.append(is_num)

    parts = ['<div class="table-wrap"><table class="booktabs"><thead><tr>']
    for idx, hcell in enumerate(headers):
        cls = ' class="num"' if numeric_cols[idx] else ""
        parts.append(f"<th{cls}>{inline.render(hcell)}</th>")
    parts.append("</tr></thead><tbody>")

    for row in rows:
        first_cell = row[0].strip() if row else ""
        row_cls = ' class="total-row"' if TOTAL_ROW_RE.match(first_cell) else ""
        parts.append(f"<tr{row_cls}>")
        for idx in range(col_count):
            val = row[idx] if idx < len(row) else ""
            classes: list[str] = []
            if numeric_cols[idx]:
                classes.append("num")
            if NEGATIVE_CELL_RE.match(val.strip()):
                classes.append("neg")
            cls_attr = f' class="{" ".join(classes)}"' if classes else ""
            parts.append(f"<td{cls_attr}>{inline.render(val)}</td>")
        parts.append("</tr>")

    parts.append("</tbody></table></div>")
    return "".join(parts)


def _render_markdown_body(body: str, theme: str, fm_title: str, inline: InlineRenderer) -> str:
    lines = body.splitlines()
    out: list[str] = []
    i = 0
    para_counter = 0
    skipped_dup_h1 = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{_esc(chr(10).join(code_lines))}</code></pre>")
            continue

        if HR_RE.match(line):
            out.append("<hr />")
            i += 1
            continue

        hm = HEADING_RE.match(stripped)
        if hm:
            level = len(hm.group(1))
            htext = hm.group(2).strip()
            if level == 1 and not skipped_dup_h1 and htext == str(fm_title).strip():
                skipped_dup_h1 = True
                i += 1
                continue
            out.append(f"<h{level}>{inline.render(htext)}</h{level}>")
            i += 1
            continue

        # Table block
        if "|" in line and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]):
            t_rows: list[str] = []
            j = i + 2
            while j < len(lines) and "|" in lines[j] and lines[j].strip():
                t_rows.append(lines[j])
                j += 1
            out.append(_render_table(line, t_rows, inline))
            i = j
            continue

        # Blockquote / Callout
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip()[1:].lstrip())
                i += 1
            if q_lines:
                cm = CALLOUT_RE.match(q_lines[0])
                if cm:
                    ctype = cm.group(1).upper()
                    first_rest = cm.group(2).strip()
                    body_lines = ([first_rest] if first_rest else []) + q_lines[1:]
                    inner = " ".join(x for x in body_lines if x)
                    out.append(
                        f'<div class="callout"><div class="callout-label">{_esc(ctype)}</div>'
                        f"<p>{inline.render(inner)}</p></div>"
                    )
                else:
                    out.append(f"<blockquote><p>{inline.render(' '.join(q_lines))}</p></blockquote>")
            continue

        # Unordered list
        if UL_RE.match(line):
            items: list[str] = []
            while i < len(lines) and UL_RE.match(lines[i]):
                items.append(UL_RE.match(lines[i]).group(1).strip())  # type: ignore[union-attr]
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline.render(it)}</li>" for it in items) + "</ul>")
            continue

        # Ordered list
        if OL_RE.match(line):
            items = []
            while i < len(lines) and OL_RE.match(lines[i]):
                items.append(OL_RE.match(lines[i]).group(1).strip())  # type: ignore[union-attr]
                i += 1
            out.append("<ol>" + "".join(f"<li>{inline.render(it)}</li>" for it in items) + "</ol>")
            continue

        # Paragraph
        p_lines: list[str] = []
        while i < len(lines):
            cur = lines[i]
            cs = cur.strip()
            if not cs or cs.startswith(("#", ">", "```", "~~~")) or HR_RE.match(cur) or UL_RE.match(cur) or OL_RE.match(cur):
                break
            if "|" in cur and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]):
                break
            p_lines.append(cs)
            i += 1

        para_text = " ".join(p_lines)
        if EXHIBIT_RE.match(para_text):
            out.append(f'<div class="exhibit-title">{inline.render(para_text)}</div>')
        elif SOURCE_RE.match(para_text):
            out.append(f'<p class="source-note">{inline.render(para_text)}</p>')
        elif theme == "un-official":
            para_counter += 1
            out.append(
                f'<div class="un-para"><span class="para-num">{para_counter}.</span>'
                f"<p>{inline.render(para_text)}</p></div>"
            )
        else:
            out.append(f"<p>{inline.render(para_text)}</p>")

    return "\n".join(out)


def _render_kpi_strip(metrics: Any) -> str:
    if not isinstance(metrics, list) or not metrics:
        return ""
    cards: list[str] = []
    for item in metrics:
        if not isinstance(item, dict):
            continue
        label = _esc(item.get("label", ""))
        value = _esc(item.get("value", ""))
        note = item.get("note", "")
        note_html = f'<div class="kpi-note">{_esc(note)}</div>' if note else ""
        cards.append(
            f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div>{note_html}</div>'
        )
    if not cards:
        return ""
    return '<section class="kpi-grid">' + "".join(cards) + "</section>"


def _render_chrome(fm: dict[str, Any], theme: str, inline: InlineRenderer) -> str:
    title = _esc(fm.get("title") or "Untitled Document")
    subtitle = fm.get("subtitle")
    subtitle_html = f'<p class="subtitle">{_esc(subtitle)}</p>' if subtitle else ""
    eyebrow = _esc(fm.get("eyebrow") or "")
    doc_id = _esc(fm.get("doc_id") or "")
    issuer = _esc(fm.get("issuer") or "")
    date_str = _esc(fm.get("date") or "")
    classification = _esc(fm.get("classification") or "")
    author = _esc(fm.get("author") or fm.get("authors") or "")

    if theme == "un-official":
        dist = _esc(fm.get("distribution") or classification or "General")
        orig = _esc(fm.get("original_lang") or "Chinese")
        header = (
            '<header class="masthead-un">'
            f'<div><div class="issuer-org">{issuer or "Official Document"}</div>'
            f'<div class="eyebrow">{eyebrow}</div></div>'
            f'<div class="meta-box"><div class="doc-symbol">{doc_id}</div>'
            f"<div>Distribution: {dist}</div>"
            f"<div>Date: {date_str}</div>"
            f"<div>Original: {orig}</div></div>"
            "</header>"
            f'<div class="doc-title-block"><h1>{title}</h1>{subtitle_html}</div>'
        )
        if fm.get("summary"):
            header += (
                '<section class="summary-box"><div class="summary-box-title">Executive Summary</div>'
                f'<p>{inline.render(str(fm["summary"]))}</p></section>'
            )
        return header

    if theme == "academic-journal":
        doi = _esc(fm.get("doi") or "")
        kw = _esc(fm.get("keywords") or "")
        meta_parts = [p for p in (date_str, f"DOI: {doi}" if doi else "", f"Keywords: {kw}" if kw else "") if p]
        header = (
            '<header class="masthead-academic">'
            f'<div class="journal-strip"><span>{issuer or eyebrow or "Research Manuscript"}</span><span>{doc_id}</span></div>'
            f"<h1>{title}</h1>{subtitle_html}"
            + (f'<div class="authors">{author}</div>' if author else "")
            + (f'<div class="academic-meta">{" · ".join(meta_parts)}</div>' if meta_parts else "")
            + "</header>"
        )
        if fm.get("summary"):
            header += (
                '<section class="abstract-box"><div class="abstract-label">Abstract</div>'
                f'<p>{inline.render(str(fm["summary"]))}</p></section>'
            )
        return header

    if theme == "legal-brief":
        to_val = _esc(fm.get("to") or "Reviewing Counsel")
        from_val = _esc(fm.get("from") or author or issuer or "Legal Practice")
        re_val = _esc(fm.get("re") or fm.get("title") or "")
        matter = _esc(fm.get("matter_no") or doc_id)
        rows = [
            ("TO", to_val),
            ("FROM", from_val),
            ("DATE", date_str),
            ("RE", re_val),
        ]
        if matter:
            rows.append(("MATTER NO.", matter))
        grid = "".join(f'<div class="memo-k">{k}</div><div class="memo-v">{v}</div>' for k, v in rows)
        header = (
            '<header class="masthead-legal">'
            f'<div class="firm-eyebrow">{issuer or eyebrow or "MEMORANDUM"}</div>'
            f"<h1>{title}</h1>"
            f'<div class="memo-grid">{grid}</div>'
            "</header>"
        )
        if fm.get("summary"):
            header += (
                '<section class="summary-box"><div class="summary-box-title">Short Answer / Executive Conclusion</div>'
                f'<p>{inline.render(str(fm["summary"]))}</p></section>'
            )
        return header

    if theme == "equity-research":
        right_meta = " | ".join(p for p in (doc_id, date_str, classification) if p)
        byline = " · ".join(p for p in (issuer, author) if p)
        header = (
            '<div class="banner-equity">'
            f'<div class="banner-left">{eyebrow or issuer or "EQUITY & SECTOR RESEARCH"}</div>'
            f'<div class="banner-right">{right_meta}</div>'
            "</div>"
            f'<header class="equity-header"><h1>{title}</h1>{subtitle_html}'
            + (f'<div class="byline">{byline}</div>' if byline else "")
            + "</header>"
        )
        thesis = fm.get("thesis") or fm.get("summary") or ""
        sidebar = fm.get("sidebar") or fm.get("metrics") or []
        sb_rows = ""
        if isinstance(sidebar, list):
            for item in sidebar:
                if isinstance(item, dict):
                    sb_rows += f'<tr><td class="sb-k">{_esc(item.get("label", ""))}</td><td class="sb-v">{_esc(item.get("value", ""))}</td></tr>'
        if thesis or sb_rows:
            sb_html = (
                '<aside class="tear-sidebar"><div class="tear-sidebar-title">Key Snapshot</div>'
                f'<table class="sidebar-table">{sb_rows}</table></aside>'
                if sb_rows
                else ""
            )
            main_html = (
                f'<div class="tear-main"><p class="opening-thesis">{inline.render(str(thesis))}</p></div>'
                if thesis
                else '<div class="tear-main"></div>'
            )
            header += f'<section class="tear-sheet">{main_html}{sb_html}</section>'
        return header

    # Default: strategy-brief
    right_bits = " · ".join(p for p in (doc_id, date_str, classification) if p)
    byline = " · ".join(p for p in (issuer, author) if p)
    header = (
        '<header class="masthead-strategy">'
        f'<div class="meta-bar"><div class="eyebrow">{eyebrow or "EXECUTIVE BRIEF"}</div>'
        f'<div class="doc-meta-right">{right_bits}</div></div>'
        f"<h1>{title}</h1>{subtitle_html}"
        + (f'<div class="byline">{byline}</div>' if byline else "")
        + "</header>"
    )
    if fm.get("summary"):
        header += (
            '<section class="summary-box"><div class="summary-box-title">Executive Summary</div>'
            f'<p>{inline.render(str(fm["summary"]))}</p></section>'
        )
    header += _render_kpi_strip(fm.get("metrics"))
    return header


def render_html(markdown_text: str, theme: str | None = None) -> str:
    fm, raw_body = split_frontmatter(markdown_text)
    chosen_theme = theme or str(fm.get("archetype") or "strategy-brief")
    if chosen_theme not in THEMES:
        raise ValueError(f"Unsupported theme '{chosen_theme}'. Choose from: {', '.join(THEMES)}")

    clean_body, footnote_defs = _extract_footnotes(raw_body)
    inline = InlineRenderer(footnote_defs)

    base_css = (ASSETS_DIR / "base.css").read_text(encoding="utf-8")
    theme_css = (THEMES_DIR / f"{chosen_theme}.css").read_text(encoding="utf-8")

    chrome_html = _render_chrome(fm, chosen_theme, inline)
    body_html = _render_markdown_body(clean_body, chosen_theme, str(fm.get("title") or ""), inline)
    if chosen_theme != "strategy-brief" and chosen_theme != "equity-research":
        kpi_html = _render_kpi_strip(fm.get("metrics"))
    else:
        kpi_html = ""

    footnotes_html = inline.render_footnotes_section()
    disclaimer = fm.get("disclaimer")
    disclaimer_html = f'<footer class="doc-disclaimer">{inline.render(str(disclaimer))}</footer>' if disclaimer else ""

    title_str = _esc(fm.get("title") or "Institutional Document")
    id_str = _esc(fm.get("doc_id") or fm.get("date") or "")
    footer_str = _esc(fm.get("footer_left") or fm.get("issuer") or "")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title_str}</title>
  <style>
{base_css}
{theme_css}
  </style>
</head>
<body>
  <div class="running-meta-title" data-value="{title_str}"></div>
  <div class="running-meta-id" data-value="{id_str}"></div>
  <div class="running-meta-footer" data-value="{footer_str}"></div>
  <main class="doc-shell theme-{chosen_theme}">
    {chrome_html}
    {kpi_html}
    <article class="doc-body">
      {body_html}
    </article>
    {footnotes_html}
    {disclaimer_html}
  </main>
</body>
</html>
"""


def find_browser(explicit: str | None = None) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() else None
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    for cmd in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def export_pdf(html_path: Path, pdf_path: Path, browser_path: str | None = None) -> None:
    browser = find_browser(browser_path)
    if not browser:
        raise RuntimeError(
            "Headless Edge/Chrome not found. Open the generated HTML in a browser and print to PDF, "
            "or pass --browser <path-to-msedge-or-chrome>."
        )
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise RuntimeError(f"PDF export failed (code={proc.returncode}): {proc.stderr.strip()}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Markdown into publication-grade HTML and optional PDF.")
    parser.add_argument("input", type=Path, help="Input Markdown file")
    parser.add_argument("--theme", choices=THEMES, help="Override archetype theme")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output HTML path")
    parser.add_argument("--pdf", type=Path, help="Optional A4 PDF output path (via headless Edge/Chrome)")
    parser.add_argument("--browser", help="Explicit Edge/Chrome executable path for --pdf")
    args = parser.parse_args()

    md_text = args.input.read_text(encoding="utf-8")
    rendered = render_html(md_text, theme=args.theme)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Wrote HTML: {args.output}")

    if args.pdf:
        export_pdf(args.output, args.pdf, browser_path=args.browser)
        print(f"Wrote PDF:  {args.pdf} ({args.pdf.stat().st_size} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
