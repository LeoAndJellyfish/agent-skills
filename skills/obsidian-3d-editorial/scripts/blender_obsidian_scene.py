#!/usr/bin/env python3
"""Procedural Blender Cycles studio scene builder for Obsidian 3D Editorial archetypes.

Runs both in standard Python (for --list-archetypes / --describe inspection without bpy)
and inside Blender (--background --python blender_obsidian_scene.py -- ...).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

ARCHETYPE_SPECS: dict[str, dict[str, Any]] = {
    "hardware-monolith": {
        "title": "CNC Obsidian Hardware Monolith",
        "camera_lens_mm": 100.0,
        "fstop": 4.5,
        "safe_zone": "centered-subject / lateral-void",
        "key_light_energy": 320.0,
        "rim_light_energy": 220.0,
        "description": (
            "Rounded-square CNC anodized charcoal enclosure with stacked top cooling fins, "
            "recessed hexagonal chamber with silver chamfer sweep, corner hex screws, "
            "and glowing white dot-matrix emblem."
        ),
    },
    "refractive-glass-coin": {
        "title": "Refractive Crystal Coin & Matte Discs",
        "camera_lens_mm": 105.0,
        "fstop": 4.0,
        "safe_zone": "left-45%-pitch-black",
        "key_light_energy": 360.0,
        "rim_light_energy": 280.0,
        "description": (
            "Overlapping bead-blasted matte charcoal discs receding into #000000 void, "
            "contrasted with a thick beveled optical glass coin (IOR 1.52) enclosing a "
            "softly illuminated white emblem on the right."
        ),
    },
    "ribbed-conduit": {
        "title": "Ribbed Industrial Conduit & Volumetric Shaft",
        "camera_lens_mm": 95.0,
        "fstop": 4.5,
        "safe_zone": "bottom-left-45%-pitch-black",
        "key_light_energy": 380.0,
        "rim_light_energy": 190.0,
        "description": (
            "Sweeping S-curved industrial bellows conduit emerging from top-right with "
            "precision satin rings catching crescent silver specular highlights under a "
            "narrow top-left volumetric light beam."
        ),
    },
    "chamfered-badge": {
        "title": "Tilted 24-Deg Chamfered Obsidian Tile",
        "camera_lens_mm": 110.0,
        "fstop": 5.0,
        "safe_zone": "left-45%-pitch-black",
        "key_light_energy": 290.0,
        "rim_light_energy": 240.0,
        "description": (
            "Heavy tilted rounded-square hardware tile with wide bead-blasted chamfered "
            "bezel and recessed piano-black glossy resin faceplate catching crisp corner "
            "specular glints."
        ),
    },
    "obsidian-sphere-field": {
        "title": "Sculpted Satin Obsidian Sphere Field",
        "camera_lens_mm": 115.0,
        "fstop": 2.8,
        "safe_zone": "center-foreground-typography-layer",
        "key_light_energy": 420.0,
        "rim_light_energy": 140.0,
        "description": (
            "Dense multi-depth cluster of satin-matte obsidian spheres carved by overhead "
            "studio key lighting, leaving one focal sphere catching a silver specular arc "
            "behind monumental foreground serif numerals."
        ),
    },
}

SHADER_PRESETS: dict[str, dict[str, Any]] = {
    "bead_blasted_obsidian": {
        "base_color": (0.015, 0.015, 0.017, 1.0),
        "metallic": 0.12,
        "roughness": 0.58,
        "specular": 0.45,
        "coat_weight": 0.0,
        "transmission": 0.0,
        "ior": 1.48,
        "bump_scale": 180.0,
        "bump_distance": 0.002,
    },
    "brushed_anodized_charcoal": {
        "base_color": (0.045, 0.047, 0.052, 1.0),
        "metallic": 0.85,
        "roughness": 0.30,
        "specular": 0.55,
        "coat_weight": 0.0,
        "transmission": 0.0,
        "ior": 1.5,
        "bump_scale": 90.0,
        "bump_distance": 0.001,
    },
    "piano_black_specular": {
        "base_color": (0.004, 0.004, 0.005, 1.0),
        "metallic": 0.0,
        "roughness": 0.04,
        "specular": 0.65,
        "coat_weight": 1.0,
        "transmission": 0.0,
        "ior": 1.54,
        "bump_scale": 0.0,
        "bump_distance": 0.0,
    },
    "optical_refractive_glass": {
        "base_color": (0.96, 0.97, 0.99, 1.0),
        "metallic": 0.0,
        "roughness": 0.035,
        "specular": 0.5,
        "coat_weight": 0.15,
        "transmission": 0.96,
        "ior": 1.52,
        "bump_scale": 0.0,
        "bump_distance": 0.0,
    },
    "satin_obsidian_sphere": {
        "base_color": (0.012, 0.012, 0.014, 1.0),
        "metallic": 0.16,
        "roughness": 0.34,
        "specular": 0.65,
        "coat_weight": 0.0,
        "transmission": 0.0,
        "ior": 1.5,
        "bump_scale": 0.0,
        "bump_distance": 0.0,
    },
    "diffused_white_led": {
        "base_color": (0.95, 0.97, 1.0, 1.0),
        "emission_color": (0.95, 0.97, 1.0, 1.0),
        "emission_strength": 14.0,
        "roughness": 0.25,
    },
}

ACCENT_COLORS: dict[str, tuple[float, float, float, float] | None] = {
    "none": None,
    "emerald": (0.133, 0.773, 0.369, 1.0),
    "amber": (0.961, 0.620, 0.043, 1.0),
    "crimson": (0.937, 0.267, 0.267, 1.0),
}


def _set_input(node: Any, candidate_names: list[str], value: Any) -> bool:
    """Safely assign a shader node input across Blender 3.6 and 4.x socket renames."""
    for name in candidate_names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return True
    return False


def _clear_scene(bpy: Any) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _configure_cycles_and_color(bpy: Any, samples: int, width: int, height: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    view = scene.view_settings
    for transform in ("AgX", "Filmic"):
        try:
            view.view_transform = transform
            break
        except Exception:
            continue
    for look in ("AgX - High Contrast", "AgX - Medium High Contrast", "High Contrast"):
        try:
            view.look = look
            break
        except Exception:
            continue
    view.exposure = 0.0

    world = bpy.data.worlds.new("ObsidianVoid")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        bg.inputs["Strength"].default_value = 0.0


def _create_material(bpy: Any, name: str, preset_key: str, accent_rgb: tuple[float, float, float, float] | None = None) -> Any:
    preset = SHADER_PRESETS[preset_key]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    _set_input(bsdf, ["Base Color"], preset["base_color"])
    _set_input(bsdf, ["Metallic"], preset.get("metallic", 0.0))
    _set_input(bsdf, ["Roughness"], preset.get("roughness", 0.5))
    _set_input(bsdf, ["Specular IOR Level", "Specular"], preset.get("specular", 0.5))
    _set_input(bsdf, ["Coat Weight", "Clearcoat"], preset.get("coat_weight", 0.0))
    _set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.02)
    _set_input(bsdf, ["Transmission Weight", "Transmission"], preset.get("transmission", 0.0))
    _set_input(bsdf, ["IOR"], preset.get("ior", 1.5))

    if "emission_color" in preset:
        em_color = accent_rgb if accent_rgb is not None else preset["emission_color"]
        _set_input(bsdf, ["Emission Color", "Emission"], em_color)
        _set_input(bsdf, ["Emission Strength"], preset.get("emission_strength", 10.0))

    bump_scale = preset.get("bump_scale", 0.0)
    if bump_scale > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = preset.get("bump_distance", 0.002)
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def _add_bevel_and_smooth(bpy: Any, obj: Any, width: float = 0.025, segments: int = 4) -> None:
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()


def _setup_studio_lighting(bpy: Any, spec: dict[str, Any], target_loc: tuple[float, float, float]) -> None:
    bpy.ops.object.empty_add(location=target_loc)
    target = bpy.context.active_object
    target.name = "LightTarget"

    def _add_area(name: str, loc: tuple[float, float, float], energy: float, size: float, spread_deg: float, size_y: float | None = None) -> None:
        bpy.ops.object.light_add(type="AREA", location=loc)
        light_obj = bpy.context.active_object
        light_obj.name = name
        light = light_obj.data
        light.energy = energy
        light.color = (0.98, 0.99, 1.0)
        light.spread = math.radians(spread_deg)
        if size_y is not None:
            light.shape = "RECTANGLE"
            light.size = size
            light.size_y = size_y
        else:
            light.shape = "SQUARE"
            light.size = size
        track = light_obj.constraints.new(type="TRACK_TO")
        track.target = target
        track.track_axis = "TRACK_NEGATIVE_Z"
        track.up_axis = "UP_Y"

    _add_area("KeySoftbox", (-2.4, -3.2, 4.6), spec["key_light_energy"], 2.4, 50.0)
    _add_area("RimStrip", (3.6, 2.5, 2.8), spec["rim_light_energy"], 0.35, 28.0, size_y=4.8)


def _setup_camera(bpy: Any, spec: dict[str, Any], focus_loc: tuple[float, float, float]) -> None:
    bpy.ops.object.empty_add(location=focus_loc)
    focus_empty = bpy.context.active_object
    focus_empty.name = "CameraFocus"

    bpy.ops.object.camera_add(location=(0.0, -7.8, 0.6))
    cam_obj = bpy.context.active_object
    cam_obj.name = "ObsidianCamera"
    cam = cam_obj.data
    cam.lens = spec["camera_lens_mm"]
    cam.dof.use_dof = True
    cam.dof.focus_object = focus_empty
    cam.dof.aperture_fstop = spec["fstop"]

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = focus_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    bpy.context.scene.camera = cam_obj


def _setup_compositor_glare(bpy: Any) -> None:
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.8
    glare.size = 7
    glare.mix = -0.65

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def _build_hardware_monolith(bpy: Any, mats: dict[str, Any]) -> tuple[float, float, float]:
    # Outer CNC chassis
    bpy.ops.mesh.primitive_cube_add(size=2.6, location=(0.0, 0.0, 0.0))
    body = bpy.context.active_object
    body.scale = (1.0, 0.28, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    _add_bevel_and_smooth(bpy, body, width=0.09, segments=5)
    body.data.materials.append(mats["obsidian"])

    # Stacked top cooling fins
    for idx in range(4):
        z = 1.18 - idx * 0.11
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.02, z))
        fin = bpy.context.active_object
        fin.scale = (2.42, 0.64, 0.065)
        bpy.ops.object.transform_apply(scale=True)
        _add_bevel_and_smooth(bpy, fin, width=0.015, segments=3)
        fin.data.materials.append(mats["brushed"])

    # Recessed hexagonal core ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.68, depth=0.14, location=(0.08, -0.34, -0.14), rotation=(math.radians(90), 0.0, math.radians(30)))
    hex_core = bpy.context.active_object
    _add_bevel_and_smooth(bpy, hex_core, width=0.02, segments=4)
    hex_core.data.materials.append(mats["piano"])

    # Brushed left nameplate + luminous micro-bar
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.56, -0.39, 0.28))
    plate = bpy.context.active_object
    plate.scale = (0.98, 0.06, 0.62)
    bpy.ops.object.transform_apply(scale=True)
    _add_bevel_and_smooth(bpy, plate, width=0.015, segments=3)
    plate.data.materials.append(mats["brushed"])

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.62, -0.43, 0.34))
    led_bar = bpy.context.active_object
    led_bar.scale = (0.58, 0.02, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    led_bar.data.materials.append(mats["led"])

    return (0.0, 0.0, 0.0)


def _build_refractive_glass_coin(bpy: Any, mats: dict[str, Any]) -> tuple[float, float, float]:
    disc_specs = [
        ((-0.2, 1.4, 0.65), 1.05, 0.12),
        ((1.8, 1.8, 0.25), 0.92, 0.10),
        ((0.45, 0.95, -0.85), 0.98, 0.12),
        ((2.2, 1.55, -0.70), 0.88, 0.10),
    ]
    for loc, rad, depth in disc_specs:
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=rad, depth=depth, location=loc, rotation=(math.radians(82), math.radians(-12), math.radians(18)))
        disc = bpy.context.active_object
        _add_bevel_and_smooth(bpy, disc, width=0.025, segments=4)
        disc.data.materials.append(mats["obsidian"])

    # Hero refractive optical crystal coin on the right
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.08, depth=0.34, location=(1.15, -0.35, 0.02), rotation=(math.radians(84), math.radians(-10), math.radians(14)))
    coin = bpy.context.active_object
    _add_bevel_and_smooth(bpy, coin, width=0.08, segments=6)
    coin.data.materials.append(mats["glass"])

    # Luminous inner emblem inside glass coin
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.065, location=(1.15, -0.35, 0.02), rotation=(math.radians(84), math.radians(-10), math.radians(14)))
    emblem = bpy.context.active_object
    emblem.data.materials.append(mats["led"])

    return (1.05, -0.25, 0.0)


def _build_ribbed_conduit(bpy: Any, mats: dict[str, Any]) -> tuple[float, float, float]:
    # Sweeping arc of beveled industrial bellows rings from top-right to lower-center
    ring_count = 16
    for i in range(ring_count):
        t = i / (ring_count - 1)
        x = 2.6 - t * 3.1 + math.sin(t * math.pi) * 0.35
        z = 1.65 - t * 2.15
        y = -0.3 + t * 1.4
        rot_x = math.radians(65 - t * 18)
        rot_y = math.radians(32 - t * 10)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.68 - t * 0.06,
            minor_radius=0.14,
            major_segments=64,
            minor_segments=24,
            location=(x, y, z),
            rotation=(rot_x, rot_y, 0.0),
        )
        ring = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        ring.data.materials.append(mats["brushed"] if i % 2 == 0 else mats["obsidian"])

    return (0.9, 0.2, 0.2)


def _build_chamfered_badge(bpy: Any, mats: dict[str, Any]) -> tuple[float, float, float]:
    rot = (math.radians(85), math.radians(24), math.radians(-14))
    bpy.ops.mesh.primitive_cube_add(size=2.3, location=(1.15, 0.0, 0.0), rotation=rot)
    outer = bpy.context.active_object
    outer.scale = (1.0, 0.22, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    _add_bevel_and_smooth(bpy, outer, width=0.14, segments=6)
    outer.data.materials.append(mats["obsidian"])

    bpy.ops.mesh.primitive_cube_add(size=1.72, location=(1.13, -0.18, 0.0), rotation=rot)
    inner = bpy.context.active_object
    inner.scale = (1.0, 0.08, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    _add_bevel_and_smooth(bpy, inner, width=0.06, segments=4)
    inner.data.materials.append(mats["piano"])

    return (1.15, -0.1, 0.0)


def _build_obsidian_sphere_field(bpy: Any, mats: dict[str, Any]) -> tuple[float, float, float]:
    cols, rows = 7, 5
    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            x = (c - (cols - 1) / 2.0) * 0.96 + ((r % 2) * 0.42 - 0.21)
            z = (r - (rows - 1) / 2.0) * 0.88
            y = ((idx * 37) % 11) * 0.14 - 0.35
            radius = 0.50 + ((idx * 13) % 5) * 0.025
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=radius, location=(x, y, z))
            sph = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            sph.data.materials.append(mats["sphere"])

    return (0.3, -0.2, -0.2)


def build_and_render(args: argparse.Namespace) -> None:
    import bpy  # Imported lazily so CLI inspection works without Blender

    _clear_scene(bpy)
    _configure_cycles_and_color(bpy, samples=args.samples, width=args.width, height=args.height)

    accent_rgb = ACCENT_COLORS[args.accent]
    mats = {
        "obsidian": _create_material(bpy, "BeadBlastedObsidian", "bead_blasted_obsidian"),
        "brushed": _create_material(bpy, "BrushedAnodizedCharcoal", "brushed_anodized_charcoal"),
        "piano": _create_material(bpy, "PianoBlackSpecular", "piano_black_specular"),
        "glass": _create_material(bpy, "OpticalRefractiveGlass", "optical_refractive_glass"),
        "sphere": _create_material(bpy, "SatinObsidianSphere", "satin_obsidian_sphere"),
        "led": _create_material(bpy, "DiffusedWhiteLED", "diffused_white_led", accent_rgb=accent_rgb),
    }

    builders = {
        "hardware-monolith": _build_hardware_monolith,
        "refractive-glass-coin": _build_refractive_glass_coin,
        "ribbed-conduit": _build_ribbed_conduit,
        "chamfered-badge": _build_chamfered_badge,
        "obsidian-sphere-field": _build_obsidian_sphere_field,
    }
    focus_loc = builders[args.archetype](bpy, mats)

    spec = ARCHETYPE_SPECS[args.archetype]
    _setup_studio_lighting(bpy, spec, target_loc=focus_loc)
    _setup_camera(bpy, spec, focus_loc=focus_loc)
    _setup_compositor_glare(bpy)

    if args.blend:
        blend_path = Path(args.blend).resolve()
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"Saved blend: {blend_path}")

    if args.output:
        out_path = Path(args.output).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered image: {out_path}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    raw = sys.argv[1:] if argv is None else list(argv)
    if "--" in raw:
        raw = raw[raw.index("--") + 1 :]

    parser = argparse.ArgumentParser(
        description="Obsidian 3D Editorial — Blender Cycles procedural scene generator."
    )
    parser.add_argument(
        "--list-archetypes",
        action="store_true",
        help="List all supported 3D Blender archetypes and exit (works without Blender).",
    )
    parser.add_argument(
        "--describe",
        choices=sorted(ARCHETYPE_SPECS),
        help="Print JSON geometry, optics, and PBR shader spec for an archetype (works without Blender).",
    )
    parser.add_argument(
        "--archetype",
        choices=sorted(ARCHETYPE_SPECS),
        default="hardware-monolith",
        help="3D archetype to construct and render inside Blender.",
    )
    parser.add_argument("--output", "-o", type=Path, help="Output PNG render path.")
    parser.add_argument("--blend", type=Path, help="Optional .blend project save path.")
    parser.add_argument("--samples", type=int, default=128, help="Cycles sample count.")
    parser.add_argument("--width", type=int, default=1920, help="Render width in pixels.")
    parser.add_argument("--height", type=int, default=1080, help="Render height in pixels.")
    parser.add_argument(
        "--accent",
        choices=sorted(ACCENT_COLORS),
        default="none",
        help="Optional restrained accent tint for LED emitter.",
    )
    return parser.parse_args(raw)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.list_archetypes:
        for key, spec in ARCHETYPE_SPECS.items():
            print(f"{key:24s} {spec['title']} ({spec['safe_zone']})")
        return 0

    if args.describe:
        payload = {
            "archetype": args.describe,
            "spec": ARCHETYPE_SPECS[args.describe],
            "shaders": SHADER_PRESETS,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    try:
        build_and_render(args)
    except ImportError as exc:
        print(
            "ERROR: 'bpy' module is only available inside Blender.\n"
            f"Run with: blender --background --python {Path(__file__).name} -- --archetype {args.archetype} --output render.png\n"
            "Or inspect presets outside Blender via --list-archetypes / --describe <archetype>.",
            file=sys.stderr,
        )
        return 2 if exc else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
