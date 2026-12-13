#!/usr/bin/env python3
"""Unit tests for Obsidian 3D Editorial prompt compiler, cover compositor, and Blender scene presets."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import blender_obsidian_scene as bos
import compose_cover as cc


class TestComposeCover(unittest.TestCase):
    def test_prompt_all_archetypes_clean_plate_default(self) -> None:
        for arch in cc.ARCHETYPES:
            bundle = cc.build_prompt_bundle(
                archetype=arch,
                title="Obsidian Launch",
                badge="Release",
                motif="FORGE",
                accent="emerald",
                aspect="16:9",
            )
            self.assertEqual(bundle["archetype"], arch)
            self.assertTrue(bundle["clean_plate"])
            self.assertIn("#000000", bundle["positive_prompt"])
            self.assertIn("Blender Cycles", bundle["positive_prompt"])
            self.assertIn("Clean plate render ONLY", bundle["positive_prompt"])
            self.assertIn("no purple or cyan neon glow", bundle["negative_prompt"])
            self.assertIn("no headline text", bundle["negative_prompt"])
            md = cc.format_prompt_markdown(bundle)
            self.assertIn("## Positive Prompt", md)
            self.assertIn("## Negative Constraints", md)

    def test_prompt_with_embedded_title_mode(self) -> None:
        bundle = cc.build_prompt_bundle(
            archetype="refractive-glass-coin",
            title="Migrating to Go",
            badge="Engineering",
            clean_plate=False,
        )
        self.assertFalse(bundle["clean_plate"])
        self.assertIn('reading "Migrating to Go"', bundle["positive_prompt"])
        self.assertNotIn("Clean plate render ONLY", bundle["positive_prompt"])

    def test_compose_html_all_archetypes_and_xss_escape(self) -> None:
        for arch in cc.ARCHETYPES:
            out_html = cc.render_cover_html(
                archetype=arch,
                title='<script>alert("xss")</script> & Rust',
                badge="<b>New</b>",
                subtitle="Sub & <tag>",
                eyebrow="Users",
                motif="GO",
                code_snippet="const x = 1 < 2;",
                cta_text="Activate",
                accent="emerald",
                size="1280x720",
            )
            self.assertIn("<!DOCTYPE html>", out_html)
            self.assertIn("--ob-void: #000000;", out_html)
            self.assertIn("width: 1280px;", out_html)
            self.assertIn("height: 720px;", out_html)
            self.assertNotIn('<script>alert("xss")</script>', out_html)
            self.assertIn("&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;", out_html)

    def test_compose_embeds_local_image_data_uri(self) -> None:
        # 1x1 valid PNG bytes
        tiny_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02"
            b"\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "sample.png"
            img_path.write_bytes(tiny_png)
            out_html = cc.render_cover_html(
                archetype="chamfered-badge",
                title="Security Update",
                badge="New",
                image_path=img_path,
                size="1200x630",
            )
            self.assertIn("data:image/png;base64,", out_html)
            self.assertIn("ob-vignette-left", out_html)

    def test_invalid_size_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cc.parse_size("tiny")
        with self.assertRaises(ValueError):
            cc.parse_size("100x100")

    def test_cli_prompt_json_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "prompt.json"
            rc = cc.main([
                "prompt",
                "--archetype", "ribbed-conduit",
                "--title", "How to Activate Forge",
                "--format", "json",
                "--output", str(out_json),
            ])
            self.assertEqual(rc, 0)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["archetype"], "ribbed-conduit")
            self.assertTrue(payload["blender_command"])


class TestBlenderScenePresets(unittest.TestCase):
    def test_blender_presets_and_shaders_complete(self) -> None:
        self.assertEqual(len(bos.ARCHETYPE_SPECS), 5)
        self.assertEqual(len(bos.SHADER_PRESETS), 6)
        for key, spec in bos.ARCHETYPE_SPECS.items():
            self.assertGreaterEqual(spec["camera_lens_mm"], 85.0, key)
            self.assertIn("safe_zone", spec)

    def test_blender_cli_inspection_without_bpy(self) -> None:
        self.assertEqual(bos.main(["--list-archetypes"]), 0)
        self.assertEqual(bos.main(["--describe", "hardware-monolith"]), 0)


if __name__ == "__main__":
    unittest.main()
