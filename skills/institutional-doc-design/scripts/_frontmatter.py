#!/usr/bin/env python3
"""Minimal stdlib YAML frontmatter parser for editorial Markdown documents."""

from __future__ import annotations

from typing import Any


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return (frontmatter_dict, body_markdown) without third-party YAML packages."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
    data: dict[str, Any] = {}

    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if line.startswith((" ", "\t")) or ":" not in line:
            i += 1
            continue

        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()

        if val in ("|", ">", "|-", ">-"):
            block: list[str] = []
            j = i + 1
            while j < len(fm_lines):
                nxt = fm_lines[j]
                if nxt.strip() == "" or nxt.startswith((" ", "\t")):
                    block.append(nxt.strip())
                    j += 1
                else:
                    break
            joiner = "\n" if val.startswith("|") else " "
            data[key] = joiner.join(part for part in block if part).strip()
            i = j
            continue

        if val == "":
            # Parse nested list (either scalar items or dict items)
            items: list[Any] = []
            j = i + 1
            current_map: dict[str, str] | None = None
            while j < len(fm_lines):
                nxt = fm_lines[j]
                nxt_strip = nxt.strip()
                if not nxt_strip or nxt_strip.startswith("#"):
                    j += 1
                    continue
                if not nxt.startswith((" ", "\t")):
                    break
                if nxt_strip.startswith("- "):
                    if current_map is not None:
                        items.append(current_map)
                        current_map = None
                    item_rest = nxt_strip[2:].strip()
                    if ":" in item_rest and not item_rest.startswith(("http://", "https://")):
                        ik, iv = item_rest.split(":", 1)
                        current_map = {ik.strip(): _strip_quotes(iv)}
                    else:
                        items.append(_strip_quotes(item_rest))
                elif current_map is not None and ":" in nxt_strip:
                    ik, iv = nxt_strip.split(":", 1)
                    current_map[ik.strip()] = _strip_quotes(iv)
                j += 1
            if current_map is not None:
                items.append(current_map)
            data[key] = items
            i = j
            continue

        data[key] = _strip_quotes(val)
        i += 1

    return data, body
