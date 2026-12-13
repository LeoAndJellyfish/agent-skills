#!/usr/bin/env python3
"""Obsidian 3D Editorial — Studio prompt compiler and HTML/PNG cover compositor.

Zero third-party dependencies. Renders standalone HTML covers from assets/tokens.css
and optionally exports crisp 2x PNG images via local headless Edge or Chrome.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import math
import mimetypes
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
TOKENS_CSS_PATH = SKILL_ROOT / "assets" / "tokens.css"

SIZE_PRESETS: dict[str, tuple[int, int]] = {
    "1200x630": (1200, 630),
    "1280x720": (1280, 720),
    "1920x1080": (1920, 1080),
    "1080x1080": (1080, 1080),
}
SIZE_RE = re.compile(r"^(\d{3,4})x(\d{3,4})$")

ACCENT_PALETTE: dict[str, dict[str, str]] = {
    "none": {"hex": "#E4E4E7", "soft": "rgba(255, 255, 255, 0.14)", "label": "achromatic silver"},
    "emerald": {"hex": "#22C55E", "soft": "rgba(34, 197, 94, 0.22)", "label": "Forge emerald (#22C55E)"},
    "amber": {"hex": "#F59E0B", "soft": "rgba(245, 158, 11, 0.22)", "label": "telemetry amber (#F59E0B)"},
    "crimson": {"hex": "#EF4444", "soft": "rgba(239, 68, 68, 0.22)", "label": "alert crimson (#EF4444)"},
}

ARCHETYPES: dict[str, dict[str, Any]] = {
    "hardware-monolith": {
        "label": "CNC Obsidian Hardware Monolith",
        "supports_blender": True,
        "safe_zone": "Centered hardware unit with pure #000000 upper/lateral margin for editorial title",
        "geometry": (
            "a single CNC-machined rounded-square obsidian hardware monolith with stacked horizontal "
            "cooling louvers along the top edge, brushed dark titanium nameplate, micro-perforated "
            "acoustic vent grid, corner hex screws, and a recessed hexagonal chamber catching a razor-thin "
            "white chamfer rim highlight"
        ),
        "materials": "bead-blasted matte charcoal metal, brushed dark titanium, piano-black inner bezel",
        "lighting": "overhead narrow-spread cool-white softbox key light and crisp silver edge rim light",
        "chinese_brief": "居中 CNC 黑曜石精密硬件主机，搭配顶部百叶鳍片、六边形内腔银白扫光与点阵铭牌；适合架构发布或核心引擎上线。",
    },
    "refractive-glass-coin": {
        "label": "Refractive Crystal Coin & Matte Discs",
        "supports_blender": True,
        "safe_zone": "Left 45% completely empty pure #000000 negative space for Display Serif headline",
        "geometry": (
            "five overlapping matte charcoal circular pucks receding into darkness on the right 55% "
            "of the frame, anchored by one thick beveled transparent optical crystal coin in the foreground"
        ),
        "materials": "coarse bead-blasted matte obsidian discs contrasted with high-IOR refractive optical glass (IOR 1.52)",
        "lighting": "focused top-right studio softbox producing bright glass rim caustics while keeping left 45% pitch black",
        "chinese_brief": "右侧错落叠放喷砂哑光炭黑圆盘，前景置一枚厚光学折射玻璃币包裹发光徽标；左侧保留 45% 纯黑负空间排布衬线标题。",
    },
    "ribbed-conduit": {
        "label": "Ribbed Industrial Conduit & Volumetric Shaft",
        "supports_blender": True,
        "safe_zone": "Bottom-left 45% pure #000000 negative space for pill badge and serif title",
        "geometry": (
            "a sweeping curved industrial bellows conduit with precision segmented ribs emerging from "
            "the top-right corner and curving down toward the lower center"
        ),
        "materials": "satin-matte anodized dark metal and dense industrial black elastomer rings",
        "lighting": "a narrow diagonal volumetric light beam from top-left carving silver crescent specular ridges across each rib",
        "chinese_brief": "右上角探出弯曲褶皱工业风管，左上角打下一束克制的体积光扫出银色半月棱线；左下角留出 45% 纯黑安全区。",
    },
    "chamfered-badge": {
        "label": "Tilted 24-Deg Chamfered Obsidian Tile",
        "supports_blender": True,
        "safe_zone": "Left 45% pure #000000 negative space for Display Serif headline",
        "geometry": (
            "a single heavy rounded-square obsidian hardware tile tilted 24 degrees on the right half "
            "of the canvas, featuring a thick chamfered outer bezel and a recessed mirror-gloss inner square"
        ),
        "materials": "grainy bead-blasted charcoal frame surrounding an ultra-glossy piano-black glass resin faceplate",
        "lighting": "minimal dual specular corner highlights kissing the inner chamfer while background drops to #000000",
        "chinese_brief": "右侧放置一枚 24° 倾斜大倒角黑曜石硬件徽章，宽哑光外框包裹钢琴黑镜面内芯；左侧 45% 纯黑排布标题。",
    },
    "obsidian-sphere-field": {
        "label": "Sculpted Satin Obsidian Sphere Field",
        "supports_blender": True,
        "safe_zone": "Full-bleed dark sphere cluster behind centered metallic-silver Display Serif numerals",
        "geometry": (
            "a dense multi-depth field of smooth dark obsidian spheres packed edge-to-edge, "
            "with shallow depth of field softly blurring foreground and deep background spheres"
        ),
        "materials": "velvety satin-matte obsidian spheres (low specular clutter, smooth tonal rolloff)",
        "lighting": "directional overhead studio spotlight illuminating one lower-right sphere crown with a silver rim arc",
        "chinese_brief": "全幅景深错落的丝绒哑光黑曜石球阵，仅有 1–2 颗承接顶光拉出银白轮廓弧，前层正中叠放金属银衬线大数字。",
    },
    "floating-ui-glass": {
        "label": "Floating Obsidian Glass UI / Code Card",
        "supports_blender": False,
        "safe_zone": "Upper 42% centered title over blurred dark 3D capsule bokeh; lower 58% cropped glass card",
        "geometry": (
            "subtle out-of-focus dark glossy 3D capsules floating in #000000 space behind a crisp "
            "bottom-cropped dark obsidian glass UI dialog or minimal monospace code card"
        ),
        "materials": "deep obsidian frosted glass (#0B0B0D) with a 1px bright top-edge specular hairline",
        "lighting": "subtle top rim sheen on the card edge and faint neutral ambient depth",
        "chinese_brief": "虚化暗黑胶囊景深背景之上，居中排布轻衬线大标题与底部被画框优雅裁切的暗黑玻璃弹窗或等宽代码卡。",
    },
    "halftone-telemetry": {
        "label": "Halftone Matrix & Monochrome Telemetry",
        "supports_blender": False,
        "safe_zone": "Upper editorial display header over fine micro-dot halftone matrix; lower telemetry stage",
        "geometry": (
            "an infinite #000000 field overlaid with a precision 8px halftone micro-dot matrix, subtle "
            "arrow lattice dividers, and either a monochrome dotted 3D globe or tabular telemetry strip"
        ),
        "materials": "crisp matte terminal ink on pure void with restrained single-accent status indicators",
        "lighting": "flat architectural precision with high-contrast silver display ink",
        "chinese_brief": "纯黑画布铺设微点矩阵与极细箭头分割线，搭载单色点阵 3D 地球或客观等宽数据遥测条。",
    },
}

NEGATIVE_CONSTRAINTS = (
    "no purple or cyan neon glow, no cyberpunk magenta/blue rim light, no grey muddy studio floor, "
    "no rainbow gradients, no cheap glossy plastic toy look, no lens flares, no watermarks"
)


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def parse_size(size_str: str) -> tuple[int, int]:
    if size_str in SIZE_PRESETS:
        return SIZE_PRESETS[size_str]
    m = SIZE_RE.match(size_str.strip())
    if not m:
        raise ValueError(
            f"Invalid --size '{size_str}'. Use a preset ({', '.join(SIZE_PRESETS)}) or WxH like 1600x900."
        )
    w, h = int(m.group(1)), int(m.group(2))
    if w < 320 or h < 320 or w > 4096 or h > 4096:
        raise ValueError(f"Size {w}x{h} out of supported range (320..4096).")
    return w, h


def build_prompt_bundle(
    archetype: str,
    title: str | None = None,
    badge: str | None = None,
    motif: str | None = None,
    accent: str = "none",
    aspect: str = "16:9",
    clean_plate: bool = True,
) -> dict[str, Any]:
    if archetype not in ARCHETYPES:
        raise ValueError(f"Unknown archetype: {archetype}")
    if accent not in ACCENT_PALETTE:
        raise ValueError(f"Unknown accent: {accent}")

    spec = ARCHETYPES[archetype]
    acc = ACCENT_PALETTE[accent]
    motif_clean = (motif or "").strip()

    motif_clause = ""
    if motif_clean:
        if archetype == "hardware-monolith":
            motif_clause = f', featuring crisp white dot-matrix LED characters reading "{motif_clean}" on its brushed nameplate'
        elif archetype == "refractive-glass-coin":
            motif_clause = f', enclosing a softly glowing white emblem reading "{motif_clean}" inside the refractive crystal'
        elif archetype == "chamfered-badge":
            motif_clause = f', displaying a clean minimalist silver mark "{motif_clean}" on the recessed glossy faceplate'

    accent_clause = (
        f" Accent discipline: strictly monochrome black, charcoal, and cool silver except for restrained {acc['label']} telemetry detail."
        if accent != "none"
        else " Accent discipline: 100% strictly achromatic monochrome black, charcoal, white, and cool silver."
    )

    if clean_plate:
        text_clause = (
            f"Composition safe zone: {spec['safe_zone']}. "
            "Clean plate render ONLY: do NOT render any headline typography, paragraph copy, or pill UI badges inside the image."
        )
    else:
        title_str = title or spec["label"]
        badge_str = f' and a small dark pill tag "{badge}"' if badge else ""
        text_clause = (
            f"Composition safe zone: {spec['safe_zone']}. "
            f'Include refined light-weight (400) high-contrast editorial serif typography reading "{title_str}"{badge_str} inside the dark safe zone.'
        )

    positive_prompt = (
        f"Blender Cycles physically based studio render, AgX high contrast color management, "
        f"aspect ratio {aspect}. Subject: {spec['geometry']}{motif_clause}. "
        f"Materials: {spec['materials']}. "
        f"Lighting & backdrop: isolated in an infinite pure #000000 pitch-black void with zero visible horizon, "
        f"{spec['lighting']}. "
        f"Camera: 100mm telephoto macro lens, subtle shallow depth of field, sharp CNC chamfered edges, subtle film micro-grain. "
        f"{text_clause}{accent_clause}"
    )

    neg_extra = ", no headline text, no typography, no words, no letters outside hardware mark" if clean_plate else ", no garbled serif letters, no 3D extruded bold text"
    negative_prompt = NEGATIVE_CONSTRAINTS + neg_extra

    blender_cmd = None
    if spec["supports_blender"]:
        blender_cmd = (
            f"blender --background --python scripts/blender_obsidian_scene.py -- "
            f"--archetype {archetype} --output render_{archetype}.png --samples 128 --accent {accent}"
        )

    compose_parts = [
        "python -B scripts/compose_cover.py compose",
        f"--archetype {archetype}",
        f'--title "{title or spec["label"]}"',
    ]
    if badge:
        compose_parts.append(f'--badge "{badge}"')
    if motif_clean:
        compose_parts.append(f'--motif "{motif_clean}"')
    if accent != "none":
        compose_parts.append(f"--accent {accent}")
    compose_parts.append("--image render.png --output cover.html --png cover.png")

    return {
        "archetype": archetype,
        "label": spec["label"],
        "aspect": aspect,
        "clean_plate": clean_plate,
        "accent": accent,
        "chinese_art_direction": spec["chinese_brief"],
        "positive_prompt": positive_prompt,
        "negative_prompt": negative_prompt,
        "blender_command": blender_cmd,
        "compose_command": " ".join(compose_parts),
    }


def format_prompt_markdown(bundle: dict[str, Any]) -> str:
    lines = [
        f"# Obsidian 3D Prompt — `{bundle['archetype']}`",
        "",
        f"- **视觉原型**：{bundle['label']} (`{bundle['archetype']}`)",
        f"- **画幅 / 模式**：`{bundle['aspect']}` · {'Clean Plate（无大标题干净底图，推荐）' if bundle['clean_plate'] else 'Direct Title（含内置标题）'}",
        f"- **功能信号色**：`{bundle['accent']}`",
        f"- **中文美术指导**：{bundle['chinese_art_direction']}",
        "",
        "## Positive Prompt",
        "```text",
        bundle["positive_prompt"],
        "```",
        "",
        "## Negative Constraints",
        "```text",
        bundle["negative_prompt"],
        "```",
        "",
        "## 下一步合成命令",
        "```sh",
        bundle["compose_command"],
        "```",
    ]
    if bundle["blender_command"]:
        lines.extend([
            "",
            "## 本机 Blender Cycles 渲染命令（可选）",
            "```sh",
            bundle["blender_command"],
            "```",
        ])
    return "\n".join(lines) + "\n"


def _encode_image_data_uri(image_path: Path) -> str:
    if not image_path.is_file():
        raise FileNotFoundError(f"Image file not found: {image_path}")
    mime, _ = mimetypes.guess_type(str(image_path))
    if not mime:
        mime = "image/png"
    raw = image_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _svg_dot_matrix_text(text: str, x: float, y: float, dot_step: float = 4.6, r: float = 1.55) -> str:
    """Render clean crisp dot-matrix style SVG lettering or fallback crisp monospace LED."""
    clean = _esc((text or "FORGE").upper()[:12])
    return (
        f'<text x="{x}" y="{y}" fill="#F8FAFC" '
        f'font-family="Commit Mono, JetBrains Mono, Consolas, monospace" '
        f'font-size="23" font-weight="600" letter-spacing="4" '
        f'filter="url(#ledGlow)">{clean}</text>'
    )


def _render_telemetry_bars(accent_hex: str, side: str = "left") -> str:
    heights = [26, 42, 34, 62, 54, 78, 48, 66, 86, 60, 74, 44, 58, 36]
    if side == "right":
        heights = list(reversed(heights))
    bars = []
    for idx, h in enumerate(heights):
        bx = idx * 14
        by = 96 - h
        op = 0.35 + (h / 100.0) * 0.55
        bars.append(
            f'<rect x="{bx}" y="{by}" width="7" height="{h}" rx="1.5" '
            f'fill="{accent_hex}" fill-opacity="{op:.2f}"/>'
        )
    return "\n".join(bars)


def _render_procedural_stage(
    archetype: str,
    motif: str,
    accent: str,
    subtitle: str,
    code_snippet: str,
    cta_text: str,
    width: int,
    height: int,
) -> dict[str, str]:
    """Return procedural visual HTML/SVG and layout mode when no --image is provided."""
    acc_hex = ACCENT_PALETTE[accent]["hex"]
    acc_soft = ACCENT_PALETTE[accent]["soft"]
    safe_motif = _esc((motif or ("GO" if archetype == "refractive-glass-coin" else "FORGE")).strip())

    if archetype == "hardware-monolith":
        eq_left = ""
        eq_right = ""
        if accent != "none":
            eq_left = f'<g transform="translate(88, 220)">{_render_telemetry_bars(acc_hex, "left")}</g>'
            eq_right = f'<g transform="translate(796, 220)">{_render_telemetry_bars(acc_hex, "right")}</g>'
        fin_letters = list((motif or "FORGE").upper()[:5].ljust(5))
        fin_svg = []
        for idx in range(4):
            fy = 44 + idx * 16
            ch = _esc(fin_letters[idx] if idx < len(fin_letters) else "")
            fin_svg.append(
                f'<rect x="366" y="{fy}" width="348" height="12" rx="4" fill="url(#finGrad)" stroke="rgba(255,255,255,0.08)" stroke-width="0.8"/>'
                f'<text x="540" y="{fy + 9.5}" text-anchor="middle" fill="rgba(255,255,255,0.16)" font-family="Commit Mono, monospace" font-size="8">{ch}</text>'
            )
        # Wave etching lines top-right of chassis
        waves = []
        for wi in range(10):
            wy = 122 + wi * 7
            waves.append(
                f'<path d="M 556 {wy} Q 608 {wy - 10}, 640 {wy + 6} T 706 {wy}" fill="none" stroke="rgba(255,255,255,0.13)" stroke-width="0.9"/>'
            )
        # Perforated grid bottom-left
        vents = []
        for vr in range(5):
            for vc in range(10):
                vents.append(f'<circle cx="{388 + vc * 7}" cy="{292 + vr * 7}" r="1.4" fill="#050506"/>')

        svg = f"""
        <svg class="ob-stage-svg" viewBox="0 0 1080 460" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
          <defs>
            <linearGradient id="chassisGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#222328"/>
              <stop offset="45%" stop-color="#121316"/>
              <stop offset="100%" stop-color="#08080A"/>
            </linearGradient>
            <linearGradient id="finGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#2C2D33"/>
              <stop offset="100%" stop-color="#111215"/>
            </linearGradient>
            <linearGradient id="plateGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#4A4B52"/>
              <stop offset="60%" stop-color="#2B2C31"/>
              <stop offset="100%" stop-color="#1D1E22"/>
            </linearGradient>
            <linearGradient id="hexSweep" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="rgba(255,255,255,0.12)"/>
              <stop offset="48%" stop-color="rgba(255,255,255,0.95)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0.15)"/>
            </linearGradient>
            <filter id="ledGlow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="4.5" result="blur"/>
              <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>
          {eq_left}
          {eq_right}
          <g>
            <!-- Outer CNC Block -->
            <rect x="356" y="34" width="368" height="392" rx="22" fill="url(#chassisGrad)" stroke="rgba(255,255,255,0.16)" stroke-width="1.2"/>
            {''.join(fin_svg)}
            <!-- Main Faceplate -->
            <rect x="368" y="108" width="344" height="306" rx="14" fill="#101114" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
            <!-- Top-right wave etchings -->
            <rect x="548" y="114" width="158" height="92" rx="6" fill="#16171B"/>
            {''.join(waves)}
            <!-- Recessed Hexagonal Chamber -->
            <polygon points="540,188 614,230 614,314 540,356 466,314 466,230" fill="#0B0C0E" stroke="url(#hexSweep)" stroke-width="2.6"/>
            <polygon points="540,214 590,243 590,301 540,330 490,301 490,243" fill="#070709" stroke="rgba(255,255,255,0.06)" stroke-width="1"/>
            <!-- Top-left Brushed Nameplate -->
            <rect x="374" y="148" width="152" height="126" rx="6" fill="url(#plateGrad)" stroke="rgba(255,255,255,0.22)" stroke-width="1"/>
            {_svg_dot_matrix_text(motif or "FORGE", 390, 194)}
            <text x="390" y="216" fill="rgba(255,255,255,0.58)" font-family="Inter, sans-serif" font-size="8.5">Precision obsidian unit</text>
            <rect x="506" y="168" width="4" height="24" rx="2" fill="#09090B"/>
            <!-- Micro-perforated vents -->
            <rect x="378" y="284" width="84" height="46" rx="5" fill="#18191D" stroke="rgba(255,255,255,0.07)"/>
            {''.join(vents)}
            <!-- Corner hex screws -->
            <circle cx="380" cy="120" r="3.5" fill="#09090B" stroke="rgba(255,255,255,0.22)" stroke-width="0.9"/>
            <circle cx="700" cy="120" r="3.5" fill="#09090B" stroke="rgba(255,255,255,0.22)" stroke-width="0.9"/>
            <circle cx="380" cy="402" r="3.5" fill="#09090B" stroke="rgba(255,255,255,0.22)" stroke-width="0.9"/>
            <circle cx="700" cy="402" r="3.5" fill="#09090B" stroke="rgba(255,255,255,0.22)" stroke-width="0.9"/>
          </g>
        </svg>
        """
        return {"layout": "monolith-center", "visual_html": svg}

    if archetype == "refractive-glass-coin":
        svg = f"""
        <svg class="ob-stage-svg" viewBox="0 0 720 630" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <radialGradient id="puckMatte" cx="38%" cy="32%" r="72%">
              <stop offset="0%" stop-color="#27272B"/>
              <stop offset="55%" stop-color="#121215"/>
              <stop offset="100%" stop-color="#050507"/>
            </radialGradient>
            <radialGradient id="glassCoinBody" cx="35%" cy="30%" r="75%">
              <stop offset="0%" stop-color="rgba(255,255,255,0.22)"/>
              <stop offset="35%" stop-color="rgba(160,165,175,0.10)"/>
              <stop offset="78%" stop-color="rgba(20,22,26,0.65)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0.34)"/>
            </radialGradient>
            <linearGradient id="coinRim" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="rgba(255,255,255,0.92)"/>
              <stop offset="35%" stop-color="rgba(255,255,255,0.18)"/>
              <stop offset="70%" stop-color="rgba(255,255,255,0.12)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0.85)"/>
            </linearGradient>
            <filter id="emblemGlow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="7" result="g"/>
              <feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>
          <!-- Matte bead-blasted discs -->
          <circle cx="220" cy="145" r="146" fill="url(#puckMatte)" stroke="rgba(255,255,255,0.08)" stroke-width="1.2"/>
          <circle cx="520" cy="120" r="158" fill="url(#puckMatte)" stroke="rgba(255,255,255,0.07)" stroke-width="1"/>
          <circle cx="195" cy="495" r="168" fill="url(#puckMatte)" stroke="rgba(255,255,255,0.09)" stroke-width="1.2"/>
          <circle cx="575" cy="485" r="165" fill="url(#puckMatte)" stroke="rgba(255,255,255,0.07)" stroke-width="1"/>
          <circle cx="430" cy="300" r="148" fill="#0B0B0D" stroke="rgba(255,255,255,0.05)" stroke-width="1"/>
          <!-- Hero thick refractive optical glass coin -->
          <g transform="translate(415, 295) rotate(-8)">
            <circle cx="14" cy="18" r="162" fill="rgba(0,0,0,0.85)"/>
            <circle cx="0" cy="0" r="160" fill="url(#glassCoinBody)" stroke="url(#coinRim)" stroke-width="5"/>
            <circle cx="0" cy="0" r="144" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1.5"/>
            <!-- Subtle speed streaks + glowing motif -->
            <line x1="-102" y1="-16" x2="-66" y2="-16" stroke="rgba(255,255,255,0.45)" stroke-width="4" stroke-linecap="round"/>
            <line x1="-112" y1="0" x2="-70" y2="0" stroke="rgba(255,255,255,0.65)" stroke-width="4" stroke-linecap="round"/>
            <line x1="-98" y1="16" x2="-66" y2="16" stroke="rgba(255,255,255,0.40)" stroke-width="4" stroke-linecap="round"/>
            <text x="16" y="26" text-anchor="middle" fill="#FFFFFF" font-family="ABC Favorit, Inter, sans-serif" font-size="78" font-weight="800" letter-spacing="-3" filter="url(#emblemGlow)">{safe_motif[:6]}</text>
          </g>
        </svg>
        """
        return {"layout": "split-left", "visual_html": svg}

    if archetype == "ribbed-conduit":
        rings = []
        count = 18
        for i in range(count):
            t = i / (count - 1)
            cx = 1130 - t * 540 + math.sin(t * math.pi) * 70
            cy = -20 + t * 470
            rx = 165 - t * 28
            ry = 72 - t * 12
            rot = -32 + t * 18
            rings.append(
                f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f})">'
                f'<ellipse cx="0" cy="0" rx="{rx:.1f}" ry="{ry:.1f}" fill="url(#ribFill)" stroke="url(#ribEdge)" stroke-width="2.2"/>'
                f'</g>'
            )
        svg = f"""
        <svg class="ob-stage-svg" viewBox="0 0 1280 720" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <linearGradient id="volBeam" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="rgba(255,255,255,0.14)"/>
              <stop offset="50%" stop-color="rgba(255,255,255,0.04)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
            </linearGradient>
            <filter id="beamBlur" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="48"/>
            </filter>
            <linearGradient id="ribFill" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#222327"/>
              <stop offset="45%" stop-color="#0E0F12"/>
              <stop offset="100%" stop-color="#030304"/>
            </linearGradient>
            <linearGradient id="ribEdge" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="rgba(255,255,255,0.72)"/>
              <stop offset="38%" stop-color="rgba(255,255,255,0.16)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0.02)"/>
            </linearGradient>
          </defs>
          <polygon points="340,-60 880,-60 1340,620 720,760" fill="url(#volBeam)" filter="url(#beamBlur)"/>
          {''.join(reversed(rings))}
        </svg>
        """
        return {"layout": "bottom-left", "visual_html": svg}

    if archetype == "chamfered-badge":
        svg = f"""
        <svg class="ob-stage-svg" viewBox="0 0 720 630" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
          <defs>
            <linearGradient id="bezelMatte" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#292A2F"/>
              <stop offset="55%" stop-color="#141518"/>
              <stop offset="100%" stop-color="#070709"/>
            </linearGradient>
            <linearGradient id="pianoFace" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#191A1E"/>
              <stop offset="35%" stop-color="#060608"/>
              <stop offset="100%" stop-color="#020203"/>
            </linearGradient>
            <linearGradient id="chamferGlint" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="rgba(255,255,255,0.34)"/>
              <stop offset="50%" stop-color="rgba(255,255,255,0.06)"/>
              <stop offset="100%" stop-color="rgba(255,255,255,0.22)"/>
            </linearGradient>
          </defs>
          <g transform="translate(390, 315) rotate(22)">
            <rect x="-185" y="-185" width="370" height="370" rx="54" fill="url(#bezelMatte)" stroke="url(#chamferGlint)" stroke-width="2.2"/>
            <rect x="-142" y="-142" width="284" height="284" rx="34" fill="url(#pianoFace)" stroke="rgba(255,255,255,0.16)" stroke-width="1.4"/>
            <text x="0" y="16" text-anchor="middle" fill="#EAEAEF" font-family="ABC Favorit, Inter, sans-serif" font-size="56" font-weight="600" letter-spacing="-1.5">{safe_motif[:10]}</text>
          </g>
        </svg>
        """
        return {"layout": "split-left", "visual_html": svg}

    if archetype == "obsidian-sphere-field":
        spheres = []
        cols, rows = 8, 5
        for r in range(rows):
            for c in range(cols):
                cx = 60 + c * 155 + (r % 2) * 72
                cy = 70 + r * 124
                rad = 94 + ((c * 7 + r * 11) % 3) * 10
                is_hero = (r == 3 and c == 5) or (r == 2 and c == 4)
                grad = "url(#heroSphere)" if is_hero else "url(#darkSphere)"
                op = 0.96 if is_hero else (0.72 + ((c + r) % 3) * 0.12)
                spheres.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{grad}" fill-opacity="{op:.2f}"/>')
        svg = f"""
        <svg class="ob-stage-svg" viewBox="0 0 1200 630" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <defs>
            <radialGradient id="darkSphere" cx="44%" cy="20%" r="72%">
              <stop offset="0%" stop-color="#3B3D46"/>
              <stop offset="36%" stop-color="#17181D"/>
              <stop offset="82%" stop-color="#040406"/>
              <stop offset="100%" stop-color="#000000"/>
            </radialGradient>
            <radialGradient id="heroSphere" cx="45%" cy="18%" r="70%">
              <stop offset="0%" stop-color="#F3F4F6"/>
              <stop offset="22%" stop-color="#6B7280"/>
              <stop offset="56%" stop-color="#18181D"/>
              <stop offset="100%" stop-color="#020203"/>
            </radialGradient>
            <radialGradient id="sphereVignette" cx="50%" cy="48%" r="62%">
              <stop offset="0%" stop-color="#000000" stop-opacity="0.06"/>
              <stop offset="68%" stop-color="#000000" stop-opacity="0.45"/>
              <stop offset="100%" stop-color="#000000" stop-opacity="0.92"/>
            </radialGradient>
          </defs>
          {''.join(spheres)}
          <rect width="1200" height="630" fill="url(#sphereVignette)"/>
        </svg>
        """
        return {"layout": "sphere-center", "visual_html": svg}

    if archetype == "floating-ui-glass":
        card_body = ""
        if code_snippet:
            escaped_lines = [_esc(line) for line in code_snippet.splitlines()[:6]]
            rows_html = []
            for idx, ln in enumerate(escaped_lines, start=1):
                rows_html.append(
                    f'<div style="display:flex;gap:18px;font-family:var(--ob-font-mono);font-size:15px;line-height:1.7;">'
                    f'<span style="color:#4B4B53;user-select:none;">{idx}</span>'
                    f'<span style="color:#D4D4DC;">{ln}</span></div>'
                )
            card_body = "".join(rows_html)
        else:
            desc = _esc(subtitle or "Members without verification get a dashboard reminder and 7 days to enable protection.")
            btn = _esc(cta_text or "Enforce Policy")
            card_body = (
                f'<div style="font-size:20px;font-weight:500;color:#F4F4F5;margin-bottom:12px;">Confirm Security Policy</div>'
                f'<div style="font-size:15px;line-height:1.55;color:#8E8E98;margin-bottom:24px;">{desc}</div>'
                f'<div class="ob-cta-pill">{btn}</div>'
            )
        bokeh = """
        <svg class="ob-stage-svg" viewBox="0 0 1200 630" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
          <g fill="#121316" fill-opacity="0.72" transform="rotate(-32 600 315)">
            <rect x="120" y="60" width="220" height="36" rx="18"/>
            <rect x="460" y="20" width="180" height="30" rx="15"/>
            <rect x="860" y="90" width="240" height="40" rx="20"/>
            <rect x="200" y="340" width="260" height="38" rx="19"/>
            <rect x="780" y="390" width="210" height="34" rx="17"/>
          </g>
        </svg>
        """
        card_html = f'<div class="ob-glass-card ob-floating-modal">{card_body}</div>'
        return {"layout": "floating-center", "visual_html": bokeh + card_html}

    # halftone-telemetry
    dots = []
    # Build dense dotted 3D hemisphere projection in SVG
    cx_g, cy_g, r_g = 600, 520, 265
    for lat in range(-76, 82, 4):
        phi = math.radians(lat)
        for lon in range(-86, 88, 4):
            lam = math.radians(lon)
            x3 = math.cos(phi) * math.sin(lam)
            y3 = math.sin(phi)
            z3 = math.cos(phi) * math.cos(lam)
            if z3 > 0.06:
                land = (
                    math.sin(lon * 0.09 + 0.9) * math.cos(lat * 0.08 - 0.2)
                    + 0.38 * math.cos(lon * 0.16 - 0.4) * math.sin(lat * 0.11 + 0.3)
                )
                px = cx_g + x3 * r_g
                py = cy_g - y3 * r_g
                if land > 0.14:
                    dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="1.55" fill="#E4E4EA" fill-opacity="{0.42 + z3 * 0.55:.2f}"/>')
                else:
                    dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="0.95" fill="#52525B" fill-opacity="0.45"/>')

    telemetry_bar = ""
    if accent != "none":
        telemetry_bar = f"""
        <div class="ob-telemetry-strip" style="position:absolute;left:56px;right:56px;bottom:28px;z-index:4;backdrop-filter:blur(8px);border-radius:8px;">
          <div><div class="ob-mono-label">DELIVERY</div><div style="font-size:26px;font-weight:500;color:#fff;font-variant-numeric:tabular-nums;">99.94<span style="font-size:14px;color:#888;">%</span></div></div>
          <div><div class="ob-mono-label">P50 LATENCY</div><div style="font-size:26px;font-weight:500;color:{acc_hex};font-variant-numeric:tabular-nums;">0.72<span style="font-size:14px;">s</span></div></div>
          <div><div class="ob-mono-label">P99 LATENCY</div><div style="font-size:26px;font-weight:500;color:#fff;font-variant-numeric:tabular-nums;">2.14<span style="font-size:14px;color:#888;">s</span></div></div>
          <div><div class="ob-mono-label">STATUS</div><div style="margin-top:6px;display:inline-flex;align-items:center;gap:8px;padding:4px 10px;border-radius:4px;background:{acc_soft};color:{acc_hex};font-family:var(--ob-font-mono);font-size:12px;">OPERATIONAL</div></div>
        </div>
        """

    svg = f"""
    <svg class="ob-stage-svg" viewBox="0 0 1200 630" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <circle cx="{cx_g}" cy="{cy_g}" r="{r_g}" fill="#020203" stroke="rgba(255,255,255,0.08)" stroke-width="1"/>
      {''.join(dots)}
    </svg>
    {telemetry_bar}
    """
    return {"layout": "halftone-center", "visual_html": svg}


def render_cover_html(
    archetype: str,
    title: str,
    badge: str | None = None,
    subtitle: str | None = None,
    eyebrow: str | None = None,
    motif: str | None = None,
    code_snippet: str | None = None,
    cta_text: str | None = None,
    accent: str = "none",
    image_path: Path | None = None,
    size: str = "1200x630",
) -> str:
    if archetype not in ARCHETYPES:
        raise ValueError(f"Unknown archetype: {archetype}")
    if accent not in ACCENT_PALETTE:
        raise ValueError(f"Unknown accent: {accent}")

    width, height = parse_size(size)
    tokens_css = TOKENS_CSS_PATH.read_text(encoding="utf-8")

    acc_hex = ACCENT_PALETTE[accent]["hex"]
    badge_html = ""
    if badge:
        dot_html = f'<span class="ob-badge-dot" style="background:{acc_hex};box-shadow:0 0 8px {acc_hex};"></span>' if accent != "none" else ""
        badge_html = f'<div class="ob-badge">{dot_html}<span>{_esc(badge)}</span></div>'

    eyebrow_html = f'<p class="ob-eyebrow">{_esc(eyebrow)}</p>' if eyebrow else ""
    subtitle_html = f'<p class="ob-subtitle">{_esc(subtitle)}</p>' if subtitle and archetype != "floating-ui-glass" else ""

    if image_path is not None:
        data_uri = _encode_image_data_uri(image_path)
        if archetype in ("refractive-glass-coin", "chamfered-badge"):
            layout = "split-left"
            visual_html = (
                f'<img class="ob-image-right" src="{data_uri}" alt="3D obsidian render"/>'
                '<div class="ob-vignette-left"></div>'
            )
        elif archetype == "ribbed-conduit":
            layout = "bottom-left"
            visual_html = (
                f'<img class="ob-image-full" src="{data_uri}" alt="3D obsidian render"/>'
                '<div class="ob-vignette-bottom-left"></div>'
            )
        elif archetype == "obsidian-sphere-field":
            layout = "sphere-center"
            visual_html = (
                f'<img class="ob-image-full" src="{data_uri}" alt="3D obsidian render"/>'
                '<div class="ob-vignette-radial"></div>'
            )
        else:
            layout = "monolith-center"
            visual_html = (
                f'<img class="ob-image-center" src="{data_uri}" alt="3D obsidian render"/>'
                '<div class="ob-vignette-radial"></div>'
            )
    else:
        stage = _render_procedural_stage(
            archetype=archetype,
            motif=motif or "",
            accent=accent,
            subtitle=subtitle or "",
            code_snippet=code_snippet or "",
            cta_text=cta_text or "",
            width=width,
            height=height,
        )
        layout = stage["layout"]
        visual_html = stage["visual_html"]

    title_esc = _esc(title)
    is_numeral = archetype == "obsidian-sphere-field"
    title_class = "ob-display-numeral" if is_numeral else "ob-display-title"
    base_scale = min(width / 1200.0, height / 630.0)
    if is_numeral:
        title_px = int(round(132 * base_scale))
    elif layout in ("monolith-center", "floating-center", "halftone-center"):
        title_px = int(round(62 * base_scale))
    else:
        title_px = int(round(66 * base_scale))

    if len(title) > 28 and not is_numeral:
        title_px = max(38, int(title_px * 0.84))

    halftone_bg = '<div class="ob-halftone-grid ob-bg-grid"></div>' if archetype == "halftone-telemetry" else ""

    cover_css = f"""
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: {width}px;
      height: {height}px;
      overflow: hidden;
      background: #000000;
    }}
    .ob-cover-root {{
      width: {width}px;
      height: {height}px;
      position: relative;
      background: #000000;
      overflow: hidden;
    }}
    .ob-bg-grid {{
      position: absolute;
      inset: 0;
      opacity: 0.48;
      mask-image: radial-gradient(circle at 50% 60%, rgba(0,0,0,0.95), rgba(0,0,0,0.15));
      -webkit-mask-image: radial-gradient(circle at 50% 60%, rgba(0,0,0,0.95), rgba(0,0,0,0.15));
      z-index: 1;
    }}
    .ob-stage-svg {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      z-index: 1;
    }}
    .ob-image-full, .ob-image-right, .ob-image-center {{
      position: absolute;
      object-fit: cover;
      z-index: 1;
    }}
    .ob-image-full {{ inset: 0; width: 100%; height: 100%; }}
    .ob-image-right {{ top: 0; right: 0; width: 64%; height: 100%; object-fit: contain; }}
    .ob-image-center {{ left: 50%; bottom: 4%; transform: translateX(-50%); width: 72%; height: 74%; object-fit: contain; }}
    .ob-vignette-left {{
      position: absolute; inset: 0; z-index: 2;
      background: linear-gradient(90deg, #000000 0%, #000000 39%, rgba(0,0,0,0.72) 52%, rgba(0,0,0,0) 70%);
    }}
    .ob-vignette-bottom-left {{
      position: absolute; inset: 0; z-index: 2;
      background: radial-gradient(circle at 18% 85%, #000000 0%, rgba(0,0,0,0.85) 36%, rgba(0,0,0,0) 68%);
    }}
    .ob-vignette-radial {{
      position: absolute; inset: 0; z-index: 2;
      background: radial-gradient(circle at 50% 50%, rgba(0,0,0,0.06) 0%, rgba(0,0,0,0.68) 78%, #000000 100%);
    }}
    .ob-copy-layer {{
      position: relative;
      z-index: 4;
      width: 100%;
      height: 100%;
      display: flex;
      flex-direction: column;
    }}
    .layout-split-left .ob-copy-layer {{
      justify-content: center;
      align-items: flex-start;
      padding: {int(58 * base_scale)}px {int(68 * base_scale)}px;
      max-width: 54%;
      gap: 18px;
    }}
    .layout-split-left .ob-stage-svg {{
      left: 38%;
      width: 62%;
    }}
    .layout-bottom-left .ob-copy-layer {{
      justify-content: flex-end;
      align-items: flex-start;
      padding: {int(56 * base_scale)}px {int(68 * base_scale)}px;
      max-width: 56%;
      gap: 16px;
    }}
    .layout-bottom-left .ob-stage-svg {{
      inset: 0;
      width: 100%;
    }}
    .layout-monolith-center .ob-copy-layer {{
      justify-content: flex-start;
      align-items: center;
      text-align: center;
      padding: {int(42 * base_scale)}px {int(60 * base_scale)}px 0;
      gap: 14px;
    }}
    .layout-monolith-center .ob-stage-svg {{
      top: 26%;
      height: 74%;
    }}
    .layout-sphere-center .ob-copy-layer {{
      justify-content: center;
      align-items: center;
      text-align: center;
      padding: 40px;
      gap: 10px;
    }}
    .layout-floating-center .ob-copy-layer {{
      justify-content: flex-start;
      align-items: center;
      text-align: center;
      padding: {int(50 * base_scale)}px 60px 0;
      gap: 14px;
    }}
    .ob-floating-modal {{
      position: absolute;
      left: 50%;
      bottom: -24px;
      transform: translateX(-50%);
      width: min(640px, 76%);
      padding: 36px 40px 56px;
      z-index: 3;
    }}
    .layout-halftone-center .ob-copy-layer {{
      justify-content: flex-start;
      align-items: center;
      text-align: center;
      padding: {int(46 * base_scale)}px 64px 0;
      gap: 14px;
    }}
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width={width}, initial-scale=1.0" />
  <title>{title_esc}</title>
  <style>
{tokens_css}
{cover_css}
  </style>
</head>
<body>
  <main class="ob-canvas ob-cover-root layout-{layout}">
    {halftone_bg}
    {visual_html}
    <section class="ob-copy-layer">
      {badge_html}
      {eyebrow_html}
      <h1 class="{title_class}" style="font-size:{title_px}px;">{title_esc}</h1>
      {subtitle_html}
    </section>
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
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    for cmd in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def export_png(
    html_path: Path,
    png_path: Path,
    width: int,
    height: int,
    browser_path: str | None = None,
) -> None:
    browser = find_browser(browser_path)
    if not browser:
        raise RuntimeError(
            "Headless Edge/Chrome not found. Open the generated HTML in a browser or pass --browser <path>."
        )
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={width},{height}",
        f"--screenshot={png_path.resolve()}",
        html_path.resolve().as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode != 0 or not png_path.is_file() or png_path.stat().st_size == 0:
        raise RuntimeError(f"PNG export failed (code={proc.returncode}): {proc.stderr.strip()}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Obsidian 3D Editorial — studio prompt compiler & HTML/PNG cover compositor."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prompt = sub.add_parser("prompt", help="Generate studio 3D AI image prompts and Blender/compose commands.")
    p_prompt.add_argument("--archetype", choices=sorted(ARCHETYPES), required=True)
    p_prompt.add_argument("--title", default=None, help="Optional headline context for prompt/compose command.")
    p_prompt.add_argument("--badge", default=None, help="Optional pill badge text (e.g. Engineering, New, Guide).")
    p_prompt.add_argument("--motif", default=None, help="Optional built-in hardware mark (e.g. FORGE, GO).")
    p_prompt.add_argument("--accent", choices=sorted(ACCENT_PALETTE), default="none")
    p_prompt.add_argument("--aspect", default="16:9", help="Target aspect ratio label (e.g. 16:9, 1200x630, 1:1).")
    p_prompt.add_argument(
        "--with-embedded-title",
        action="store_true",
        help="Include headline typography directly inside the AI prompt instead of clean-plate mode.",
    )
    p_prompt.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_prompt.add_argument("--output", "-o", type=Path, help="Optional output file path.")

    p_comp = sub.add_parser("compose", help="Compose standalone HTML cover and optional Retina 2x PNG.")
    p_comp.add_argument("--archetype", choices=sorted(ARCHETYPES), required=True)
    p_comp.add_argument("--title", required=True, help="Display Serif headline or milestone numeral.")
    p_comp.add_argument("--badge", default=None, help="Optional top pill badge (e.g. Engineering, Release).")
    p_comp.add_argument("--subtitle", default=None, help="Optional secondary description.")
    p_comp.add_argument("--eyebrow", default=None, help="Optional muted eyebrow label (ideal for obsidian-sphere-field).")
    p_comp.add_argument("--motif", default=None, help="Short hardware mark or coin symbol (e.g. FORGE, GO).")
    p_comp.add_argument("--code", default=None, help="Optional short code snippet for floating-ui-glass.")
    p_comp.add_argument("--cta", default=None, help="Optional pill button label for floating-ui-glass.")
    p_comp.add_argument("--accent", choices=sorted(ACCENT_PALETTE), default="none")
    p_comp.add_argument("--image", type=Path, default=None, help="Optional local 3D render PNG/JPG/WebP to embed.")
    p_comp.add_argument("--size", default="1200x630", help="Canvas size preset or WxH (default: 1200x630).")
    p_comp.add_argument("--output", "-o", type=Path, required=True, help="Output HTML file path.")
    p_comp.add_argument("--png", type=Path, default=None, help="Optional Retina 2x PNG export path.")
    p_comp.add_argument("--browser", default=None, help="Optional Edge/Chrome executable path for --png.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "prompt":
        bundle = build_prompt_bundle(
            archetype=args.archetype,
            title=args.title,
            badge=args.badge,
            motif=args.motif,
            accent=args.accent,
            aspect=args.aspect,
            clean_plate=not args.with_embedded_title,
        )
        out_text = (
            json.dumps(bundle, indent=2, ensure_ascii=False) + "\n"
            if args.format == "json"
            else format_prompt_markdown(bundle)
        )
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(out_text, encoding="utf-8", newline="\n")
            print(f"Wrote prompt: {args.output}")
        else:
            print(out_text, end="")
        return 0

    if args.command == "compose":
        width, height = parse_size(args.size)
        rendered = render_cover_html(
            archetype=args.archetype,
            title=args.title,
            badge=args.badge,
            subtitle=args.subtitle,
            eyebrow=args.eyebrow,
            motif=args.motif,
            code_snippet=args.code,
            cta_text=args.cta,
            accent=args.accent,
            image_path=args.image,
            size=args.size,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
        print(f"Wrote HTML: {args.output}")

        if args.png:
            export_png(args.output, args.png, width=width, height=height, browser_path=args.browser)
            print(f"Wrote PNG:  {args.png} ({args.png.stat().st_size} bytes)")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
