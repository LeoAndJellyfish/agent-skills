#!/usr/bin/env python3
"""Unit tests for institutional-doc-design audit and rendering scripts."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
SAMPLE_MD = SKILL_ROOT / "assets" / "sample-brief.md"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from audit_markdown import audit_markdown_text
from render_document import THEMES, render_html


class InstitutionalDocDesignTests(unittest.TestCase):
    def test_audit_flags_ai_markdown_cliches(self) -> None:
        bad_md = """# 风险分析 🚀

- **供应链：** 交付时间不稳定！
- **成本：** 费用持续上涨！
- **结论：** 需要进一步观察

| 指标 | 数值 |
| --- | --- |
| 毛利率 | 18.2% |
"""
        report = audit_markdown_text(bad_md, archetype="strategy-brief")
        codes = {issue["code"] for issue in report["issues"]}
        self.assertFalse(report["passed"])
        self.assertIn("missing-frontmatter", codes)
        self.assertIn("bullet-overload", codes)
        self.assertIn("bold-colon-list", codes)
        self.assertIn("emoji-found", codes)
        self.assertIn("table-missing-source", codes)

    def test_audit_passes_sample_brief(self) -> None:
        text = SAMPLE_MD.read_text(encoding="utf-8")
        report = audit_markdown_text(text, archetype="strategy-brief")
        self.assertTrue(report["passed"], msg=f"Unexpected issues: {report['issues']}")

    def test_render_all_five_themes(self) -> None:
        text = SAMPLE_MD.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            for theme in THEMES:
                html_out = render_html(text, theme=theme)
                out_file = Path(tmp) / f"{theme}.html"
                out_file.write_text(html_out, encoding="utf-8")
                self.assertIn("<!DOCTYPE html>", html_out)
                self.assertIn(f"theme-{theme}", html_out)
                self.assertIn('table class="booktabs"', html_out)
                self.assertIn('class="num neg"', html_out)
                self.assertIn('class="total-row"', html_out)
                self.assertIn('class="footnotes"', html_out)
                self.assertIn('class="exhibit-title"', html_out)
                self.assertIn('class="source-note"', html_out)

                if theme == "un-official":
                    self.assertIn('class="un-para"', html_out)
                    self.assertIn('<span class="para-num">1.</span>', html_out)
                elif theme == "equity-research":
                    self.assertIn('class="tear-sheet"', html_out)
                    self.assertIn('class="opening-thesis"', html_out)
                    self.assertIn('class="tear-sidebar"', html_out)
                elif theme == "strategy-brief":
                    self.assertIn('class="kpi-grid"', html_out)
                elif theme == "legal-brief":
                    self.assertIn('class="memo-grid"', html_out)
                elif theme == "academic-journal":
                    self.assertIn('class="abstract-box"', html_out)


if __name__ == "__main__":
    unittest.main()
