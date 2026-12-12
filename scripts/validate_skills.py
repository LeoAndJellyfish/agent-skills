#!/usr/bin/env python3
"""Validate Agent Skills structure, frontmatter, links, Python syntax, and marketplace index."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
MARKETPLACE_PATH = ROOT / ".claude-plugin" / "marketplace.json"

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
GITHUB_REPO_RE = re.compile(r"^[^/\s]+/[^/\s]+$")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def parse_frontmatter(text: str, rel_path: str, errors: list[str]) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"{rel_path}: missing opening YAML frontmatter '---'")
        return {}, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        errors.append(f"{rel_path}: missing closing YAML frontmatter '---'")
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])

    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if line.startswith((" ", "\t")):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()

        if val in ("|", ">", "|-", ">-"):
            block_lines: list[str] = []
            j = i + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if nxt.strip() == "" or nxt.startswith((" ", "\t")):
                    block_lines.append(nxt.strip())
                    j += 1
                else:
                    break
            data[key] = " ".join(part for part in block_lines if part).strip()
            i = j
            continue

        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        data[key] = val
        i += 1

    return data, body


def strip_fenced_code(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


def validate_skill_dir(skill_dir: Path, errors: list[str]) -> None:
    rel_dir = skill_dir.relative_to(ROOT).as_posix()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{rel_dir}: missing SKILL.md")
        return

    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"{rel_dir}/SKILL.md: invalid UTF-8 ({exc})")
        return

    line_count = len(text.splitlines())
    if line_count > 500:
        errors.append(f"{rel_dir}/SKILL.md: exceeds 500 lines ({line_count})")

    fm, body = parse_frontmatter(text, f"{rel_dir}/SKILL.md", errors)
    name = fm.get("name", "")
    desc = fm.get("description", "")

    if not name:
        errors.append(f"{rel_dir}/SKILL.md: frontmatter missing 'name'")
    else:
        if len(name) > 64:
            errors.append(f"{rel_dir}/SKILL.md: name exceeds 64 chars ({len(name)})")
        if not NAME_RE.match(name):
            errors.append(f"{rel_dir}/SKILL.md: invalid name format '{name}'")
        if name != skill_dir.name:
            errors.append(f"{rel_dir}/SKILL.md: name '{name}' != directory '{skill_dir.name}'")

    if not desc:
        errors.append(f"{rel_dir}/SKILL.md: frontmatter missing 'description'")
    elif len(desc) > 1024:
        errors.append(f"{rel_dir}/SKILL.md: description exceeds 1024 chars ({len(desc)})")

    for match in MD_LINK_RE.finditer(strip_fenced_code(body)):
        target = match.group(1).strip().split()[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target_no_anchor = target.split("#", 1)[0]
        if not target_no_anchor or ("/" not in target_no_anchor and "." not in target_no_anchor):
            continue
        resolved = (skill_dir / target_no_anchor).resolve()
        if not resolved.exists():
            errors.append(f"{rel_dir}/SKILL.md: broken relative link '{target}'")

    for item in skill_dir.rglob("*"):
        if item.name == "__pycache__" or item.suffix == ".pyc":
            errors.append(f"{item.relative_to(ROOT).as_posix()}: compiled cache artifact should not be committed")
        elif item.is_file() and item.suffix == ".py":
            try:
                compile(item.read_text(encoding="utf-8"), str(item), "exec")
            except SyntaxError as exc:
                errors.append(f"{item.relative_to(ROOT).as_posix()}: Python syntax error ({exc.msg})")


def validate_marketplace(skill_dirs: dict[str, Path], errors: list[str]) -> int:
    if not MARKETPLACE_PATH.is_file():
        errors.append("missing .claude-plugin/marketplace.json")
        return 0

    try:
        data = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f".claude-plugin/marketplace.json: invalid JSON ({exc})")
        return 0

    if not isinstance(data, dict):
        errors.append(".claude-plugin/marketplace.json: root must be a JSON object")
        return 0

    if not data.get("name"):
        errors.append(".claude-plugin/marketplace.json: missing top-level 'name'")
    owner = data.get("owner")
    if not isinstance(owner, dict) or not owner.get("name"):
        errors.append(".claude-plugin/marketplace.json: missing 'owner.name'")

    plugins = data.get("plugins")
    if not isinstance(plugins, list) or not plugins:
        errors.append(".claude-plugin/marketplace.json: 'plugins' must be a non-empty list")
        return 0

    seen_names: set[str] = set()
    covered_local_skills: set[str] = set()

    for idx, plugin in enumerate(plugins):
        label = f"plugins[{idx}]"
        if not isinstance(plugin, dict):
            errors.append(f"{label}: entry must be an object")
            continue
        pname = plugin.get("name", "")
        if not pname or not NAME_RE.match(pname):
            errors.append(f"{label}: invalid or missing plugin name '{pname}'")
        elif pname in seen_names:
            errors.append(f"{label}: duplicate plugin name '{pname}'")
        seen_names.add(pname)

        if not plugin.get("description"):
            errors.append(f"{label} ({pname}): missing 'description'")

        source = plugin.get("source")
        if source == "./":
            pskills = plugin.get("skills")
            if not isinstance(pskills, list) or not pskills:
                errors.append(f"{label} ({pname}): local plugin must declare non-empty 'skills' list")
                continue
            for sp in pskills:
                resolved = (ROOT / sp).resolve()
                if not resolved.is_dir() or not (resolved / "SKILL.md").is_file():
                    errors.append(f"{label} ({pname}): skill path '{sp}' missing SKILL.md")
                elif resolved.parent == SKILLS_DIR:
                    covered_local_skills.add(resolved.name)
        elif isinstance(source, dict) and source.get("source") == "github":
            repo = source.get("repo", "")
            if not GITHUB_REPO_RE.match(repo):
                errors.append(f"{label} ({pname}): invalid GitHub repo '{repo}'")
        else:
            errors.append(f"{label} ({pname}): unsupported source {source!r}")

    for sname in sorted(skill_dirs):
        if sname not in covered_local_skills:
            errors.append(f"skills/{sname}: not referenced in .claude-plugin/marketplace.json")

    return len(plugins)


def main() -> int:
    errors: list[str] = []
    if not SKILLS_DIR.is_dir():
        print("ERROR: missing skills/ directory", file=sys.stderr)
        return 1

    skill_dirs = {p.name: p for p in sorted(SKILLS_DIR.iterdir()) if p.is_dir()}
    if not skill_dirs:
        errors.append("skills/: no skill directories found")

    for sdir in skill_dirs.values():
        validate_skill_dir(sdir, errors)

    plugin_count = validate_marketplace(skill_dirs, errors)

    if errors:
        print(f"Validation FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"Validation PASSED: {len(skill_dirs)} local skills, {plugin_count} marketplace plugins.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
