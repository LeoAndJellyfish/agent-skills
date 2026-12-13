#!/usr/bin/env python3
"""Audit Markdown drafts for AI-style formatting tells and missing institutional metadata."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _frontmatter import split_frontmatter

BULLET_RE = re.compile(r"^\s*[-*+]\s+")
BOLD_COLON_BULLET_RE = re.compile(r"^\s*[-*+]\s+\*\*[^*\r\n]+[：:]\*\*")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,})\s*$")
H2_RE = re.compile(r"^##\s+(.+)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*$")
SOURCE_LINE_RE = re.compile(r"^(?:Source|Note|Sources|Notes|来源|数据来源|注|口径)\s*[：:]", re.IGNORECASE)
ACTION_VERBS_RE = re.compile(
    r"(?:\d|%|[（(]\d|提升|下降|缩短|增长|扩大|收窄|承压|改善|驱动|优于|低于|保持|重塑|释放|建议|应|需|将|使|导致|显示|证明|对比|超越|削减)"
)


def audit_markdown_text(text: str, archetype: str | None = None) -> dict[str, Any]:
    fm, body = split_frontmatter(text)
    effective_archetype = archetype or str(fm.get("archetype") or "strategy-brief")

    issues: list[dict[str, str]] = []
    if not fm:
        issues.append({"code": "missing-frontmatter", "severity": "warn", "detail": "缺少 YAML Frontmatter 制度元数据外壳"})
    else:
        for required_key in ("title", "date"):
            if not fm.get(required_key):
                issues.append({"code": f"missing-{required_key}", "severity": "warn", "detail": f"Frontmatter 缺少 `{required_key}`"})
        if not any(fm.get(k) for k in ("issuer", "doc_id", "author", "from", "eyebrow")):
            issues.append({"code": "missing-attribution", "severity": "warn", "detail": "缺少签发主体/文号/作者等责任署名字段"})
        if not any(fm.get(k) for k in ("summary", "thesis")):
            issues.append({"code": "missing-summary", "severity": "warn", "detail": "建议在 Frontmatter 中补充 `summary` 或 `thesis` 摘要"})

    lines = body.splitlines()
    in_fence = False
    prose_lines = 0
    bullet_lines = 0
    bold_colon_bullets = 0
    emoji_count = 0
    exclamation_count = 0
    hr_count = 0
    hollow_h2: list[str] = []
    tables_without_source: list[int] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            i += 1
            continue

        emoji_count += len(EMOJI_RE.findall(line))
        exclamation_count += line.count("!") + line.count("！")

        if HR_RE.match(line):
            hr_count += 1
            i += 1
            continue

        h2_match = H2_RE.match(stripped)
        if h2_match:
            h2_text = h2_match.group(1).strip()
            if effective_archetype in ("strategy-brief", "equity-research"):
                if len(h2_text) < 14 and not ACTION_VERBS_RE.search(h2_text):
                    hollow_h2.append(h2_text)
            i += 1
            continue

        # Detect pipe table
        if "|" in line and i + 1 < len(lines) and TABLE_SEP_RE.match(lines[i + 1]):
            j = i + 2
            while j < len(lines) and "|" in lines[j] and lines[j].strip():
                j += 1
            # Check next 3 non-empty lines for Source:/Note:
            found_source = False
            checked = 0
            k = j
            while k < len(lines) and checked < 3:
                cand = lines[k].strip()
                if cand:
                    checked += 1
                    if SOURCE_LINE_RE.match(cand):
                        found_source = True
                        break
                k += 1
            if not found_source:
                tables_without_source.append(i + 1)
            i = j
            continue

        if stripped and not stripped.startswith(("#", "|", ">", "[^")):
            prose_lines += 1
            if BULLET_RE.match(line):
                bullet_lines += 1
                if BOLD_COLON_BULLET_RE.match(line):
                    bold_colon_bullets += 1
        i += 1

    bullet_ratio = round(bullet_lines / prose_lines, 3) if prose_lines else 0.0
    if prose_lines >= 3 and bullet_ratio > 0.30:
        issues.append({
            "code": "bullet-overload",
            "severity": "warn",
            "detail": f"无序列表占比过高（{bullet_lines}/{prose_lines} = {bullet_ratio:.0%} > 30%），建议合并为连贯论证段落",
        })
    if bold_colon_bullets > 0:
        issues.append({
            "code": "bold-colon-list",
            "severity": "warn",
            "detail": f"检测到 {bold_colon_bullets} 条 `* **概念：**` 典型 AI 列表句式，建议改写为推演段落",
        })
    if emoji_count > 0:
        issues.append({"code": "emoji-found", "severity": "warn", "detail": f"正文包含 {emoji_count} 个 Emoji，权威文档应全部清除"})
    if exclamation_count > 1:
        issues.append({"code": "exclamation-overuse", "severity": "warn", "detail": f"检测到 {exclamation_count} 个感叹号，建议使用冷静陈述句"})
    if hr_count > 3:
        issues.append({"code": "hr-overuse", "severity": "warn", "detail": f"正文含 {hr_count} 条水平分隔线，建议由二级标题网格替代"})
    if hollow_h2:
        issues.append({
            "code": "hollow-headings",
            "severity": "warn",
            "detail": f"发现疑似空洞名词标题（应改为结论式标题）：{', '.join(hollow_h2)}",
        })
    if tables_without_source:
        issues.append({
            "code": "table-missing-source",
            "severity": "warn",
            "detail": f"第 {', '.join(str(n) for n in tables_without_source)} 行附近的表格缺少紧邻的 `Source:` / `来源：` 说明",
        })

    return {
        "archetype": effective_archetype,
        "metrics": {
            "prose_lines": prose_lines,
            "bullet_lines": bullet_lines,
            "bullet_ratio": bullet_ratio,
            "bold_colon_bullets": bold_colon_bullets,
            "emoji_count": emoji_count,
            "exclamation_count": exclamation_count,
            "hr_count": hr_count,
            "hollow_h2_count": len(hollow_h2),
            "tables_missing_source": len(tables_without_source),
        },
        "issues": issues,
        "passed": len(issues) == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Markdown for AI clichés and missing institutional structure.")
    parser.add_argument("input", type=Path, help="Input Markdown file")
    parser.add_argument("--archetype", choices=["un-official", "academic-journal", "legal-brief", "strategy-brief", "equity-research"])
    parser.add_argument("--json", action="store_true", help="Print JSON report")
    parser.add_argument("--strict", action="store_true", help="Exit with code 2 when any issue is found")
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8")
    report = audit_markdown_text(text, archetype=args.archetype)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Audit target: {args.input} (archetype={report['archetype']})")
        m = report["metrics"]
        print(
            f"Metrics: prose={m['prose_lines']}, bullets={m['bullet_lines']} ({m['bullet_ratio']:.0%}), "
            f"bold_colon={m['bold_colon_bullets']}, emoji={m['emoji_count']}, missing_table_source={m['tables_missing_source']}"
        )
        if report["passed"]:
            print("Result: PASSED (no institutional editorial issues detected).")
        else:
            print(f"Result: {len(report['issues'])} warning(s) found:")
            for item in report["issues"]:
                print(f"  - [{item['code']}] {item['detail']}")

    if args.strict and not report["passed"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
