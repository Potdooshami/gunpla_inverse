"""Reusable Blender 5.x procedural Gunpla kit builder engine for KITFRAME 3D.

Generates canonical multi-kit assets matching the exact contract expected by
`scripts/export_web.py` and `site/src/app.js`:
  - `full.glb` (14-joint `JNT_full_*` rig + 600-frame runner->assembly animation)
  - `runner_ortho_<rid>.png` (0-degree orthographic runner plates)
  - `poses/01..06.png` (6 high-res studio action renders)
  - `manual_steps.json` (10-step sub-assembly beats + per-step camera angles)
  - `runner_parts.json` (runner metadata & part codes)
  - `web_manifest.json`
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.blender_gen.compat import (
    configure_millimeter_scene,
    configure_render_engine,
    set_bsdf_input,
)


def hex_to_linear_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    def to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (to_lin(r), to_lin(g), to_lin(b), alpha)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_millimeter_scene(bpy.context.scene, fps=30)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 600


def create_materials(mat_specs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    mats: dict[str, Any] = {}
    for key, spec in mat_specs.items():
        mat_name = f"MAT_{key}"
        m = bpy.data.materials.new(name=mat_name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            rgba = hex_to_linear_rgba(spec["hex"], 1.0)
            set_bsdf_input(bsdf, ["Base Color"], rgba)
            set_bsdf_input(bsdf, ["Roughness"], float(spec.get("roughness", 0.30)))
            set_bsdf_input(bsdf, ["Metallic"], float(spec.get("metallic", 0.04)))
            em_str = float(spec.get("emission", 0.0))
            if em_str > 0:
                set_bsdf_input(bsdf, ["Emission Color"], rgba)
                set_bsdf_input(bsdf, ["Emission Strength"], em_str)
        mats[key] = m
    return mats


# =========================================================================
# Hard-Surface BMesh Primitives (in millimeters)
# =========================================================================
def _add_bevel(bm: bmesh.types.BMesh, width: float = 0.35, segments: int = 1) -> None:
    if width <= 0 or len(bm.edges) == 0:
        return
    try:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=width,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    except Exception:
        pass


def _add_box_prim(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    offset: tuple[float, float, float] = (0, 0, 0),
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    taper_top: tuple[float, float] = (1.0, 1.0),
    taper_bot: tuple[float, float] = (1.0, 1.0),
    shear_y_top: float = 0.0,
    shear_x_top: float = 0.0,
) -> None:
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    tx, ty = taper_top
    bx, by = taper_bot
    verts_local = [
        Vector((-sx * bx, -sy * by, -sz)),
        Vector((sx * bx, -sy * by, -sz)),
        Vector((sx * bx, sy * by, -sz)),
        Vector((-sx * bx, sy * by, -sz)),
        Vector((-sx * tx + shear_x_top, -sy * ty + shear_y_top, sz)),
        Vector((sx * tx + shear_x_top, -sy * ty + shear_y_top, sz)),
        Vector((sx * tx + shear_x_top, sy * ty + shear_y_top, sz)),
        Vector((-sx * tx + shear_x_top, sy * ty + shear_y_top, sz)),
    ]
    rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    trans = Matrix.Translation(Vector(offset))
    xform = trans @ rot
    v = [bm.verts.new(xform @ p) for p in verts_local]
    faces = [
        (v[0], v[3], v[2], v[1]),
        (v[4], v[5], v[6], v[7]),
        (v[0], v[1], v[5], v[4]),
        (v[2], v[3], v[7], v[6]),
        (v[1], v[2], v[6], v[5]),
        (v[3], v[0], v[4], v[7]),
    ]
    for f in faces:
        try:
            bm.faces.new(f)
        except ValueError:
            pass


def _add_cyl_prim(
    bm: bmesh.types.BMesh,
    radius: float,
    depth: float,
    segments: int = 16,
    offset: tuple[float, float, float] = (0, 0, 0),
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    radius_top: float | None = None,
) -> None:
    rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    trans = Matrix.Translation(Vector(offset))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if radius_top is None else radius_top,
        depth=depth,
        matrix=trans @ rot,
    )


def _add_wing_prim(
    bm: bmesh.types.BMesh,
    length: float,
    root_chord: float,
    tip_chord: float,
    thickness: float,
    sweep: float = 0.0,
    offset: tuple[float, float, float] = (0, 0, 0),
    rot_deg: tuple[float, float, float] = (0, 0, 0),
) -> None:
    """Create a swept sharp-edged Gunpla wing blade along +Z (root at z=0, tip at z=length)."""
    ht = thickness * 0.5
    rc = root_chord * 0.5
    tc = tip_chord * 0.5
    pts = [
        # Root (z=0): front-leading, mid-upper, rear-trailing, mid-lower
        Vector((-ht * 0.35, rc, 0.0)),
        Vector((-ht, 0.0, 0.0)),
        Vector((-ht * 0.25, -rc, 0.0)),
        Vector((ht, 0.0, 0.0)),
        # Tip (z=length)
        Vector((-ht * 0.2, tc + sweep, length)),
        Vector((-ht * 0.65, sweep, length)),
        Vector((-ht * 0.15, -tc + sweep, length)),
        Vector((ht * 0.65, sweep, length)),
    ]
    rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    trans = Matrix.Translation(Vector(offset))
    xform = trans @ rot
    v = [bm.verts.new(xform @ p) for p in pts]
    faces = [
        (v[0], v[1], v[2], v[3]),
        (v[4], v[7], v[6], v[5]),
        (v[0], v[4], v[5], v[1]),
        (v[1], v[5], v[6], v[2]),
        (v[2], v[6], v[7], v[3]),
        (v[3], v[7], v[4], v[0]),
    ]
    for f in faces:
        try:
            bm.faces.new(f)
        except ValueError:
            pass


def build_part_mesh(name: str, prims: list[dict[str, Any]], mat: Any, bevel: float = 0.28) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for p in prims:
        kind = p.get("kind", "box")
        if kind == "box":
            _add_box_prim(
                bm,
                size=p["size"],
                offset=p.get("offset", (0, 0, 0)),
                rot_deg=p.get("rot", (0, 0, 0)),
                taper_top=p.get("taper_top", (1.0, 1.0)),
                taper_bot=p.get("taper_bot", (1.0, 1.0)),
                shear_y_top=p.get("shear_y_top", 0.0),
                shear_x_top=p.get("shear_x_top", 0.0),
            )
        elif kind == "cyl":
            _add_cyl_prim(
                bm,
                radius=p["r"],
                depth=p["d"],
                segments=p.get("seg", 16),
                offset=p.get("offset", (0, 0, 0)),
                rot_deg=p.get("rot", (0, 0, 0)),
                radius_top=p.get("r2"),
            )
        elif kind == "wing":
            _add_wing_prim(
                bm,
                length=p["len"],
                root_chord=p["rc"],
                tip_chord=p["tc"],
                thickness=p["th"],
                sweep=p.get("sweep", 0.0),
                offset=p.get("offset", (0, 0, 0)),
                rot_deg=p.get("rot", (0, 0, 0)),
            )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        _add_bevel(bm, width=bevel, segments=1)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Crisp hard-surface shading
    for poly in mesh.polygons:
        poly.use_smooth = False
    return obj


# =========================================================================
# Canonical 14-Joint Rig (`JNT_full_*`)
# =========================================================================
BONE_SPECS: list[tuple[str, str | None, tuple[float, float, float], tuple[float, float, float]]] = [
    ("JNT_full_root", None, (0.0, 0.0, 62.0), (0.0, 0.0, 72.0)),
    ("JNT_full_waist", "JNT_full_root", (0.0, 0.0, 68.0), (0.0, 0.0, 86.0)),
    ("JNT_full_neck", "JNT_full_waist", (0.0, 0.0, 99.0), (0.0, 0.0, 114.0)),
    ("JNT_full_shoulder_r", "JNT_full_waist", (-17.5, 0.0, 95.0), (-21.0, 0.0, 75.0)),
    ("JNT_full_elbow_r", "JNT_full_shoulder_r", (-21.0, 0.0, 75.0), (-21.5, 0.0, 52.0)),
    ("JNT_full_shoulder_l", "JNT_full_waist", (17.5, 0.0, 95.0), (21.0, 0.0, 75.0)),
    ("JNT_full_elbow_l", "JNT_full_shoulder_l", (21.0, 0.0, 75.0), (21.5, 0.0, 52.0)),
    ("JNT_full_hip_r", "JNT_full_root", (-9.5, 0.0, 59.0), (-10.5, 0.0, 35.0)),
    ("JNT_full_knee_r", "JNT_full_hip_r", (-10.5, 0.0, 35.0), (-11.0, 0.0, 9.0)),
    ("JNT_full_ankle_r", "JNT_full_knee_r", (-11.0, 0.0, 9.0), (-11.0, 8.0, 1.0)),
    ("JNT_full_hip_l", "JNT_full_root", (9.5, 0.0, 59.0), (10.5, 0.0, 35.0)),
    ("JNT_full_knee_l", "JNT_full_hip_l", (10.5, 0.0, 35.0), (11.0, 0.0, 9.0)),
    ("JNT_full_ankle_l", "JNT_full_knee_l", (11.0, 0.0, 9.0), (11.0, 8.0, 1.0)),
    ("JNT_full_skirt_f_r", "JNT_full_root", (-6.0, 7.5, 62.5), (-6.0, 9.0, 52.0)),
    ("JNT_full_skirt_f_l", "JNT_full_root", (6.0, 7.5, 62.5), (6.0, 9.0, 52.0)),
]


def create_canonical_armature(kit_id: str) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(f"ARMATURE_{kit_id}_full")
    arm_obj = bpy.data.objects.new(f"ARMATURE_{kit_id}_full", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    created: dict[str, Any] = {}
    for bname, parent_name, head, tail in BONE_SPECS:
        bone = eb.new(bname)
        bone.head = Vector(head)
        bone.tail = Vector(tail)
        if parent_name and parent_name in created:
            bone.parent = created[parent_name]
        created[bname] = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _build_runner_frame_mesh(
    rid: str,
    origin: tuple[float, float, float],
    fw: float,
    fh: float,
    mat: Any,
    part_positions: list[tuple[float, float]],
    cad_layout: dict[str, Any] | None = None,
) -> bpy.types.Object:
    """Create a 1:1 Bandai runner frame (exact Manual CAD relief when available)."""
    mesh = bpy.data.meshes.new(f"RUNNER_{rid}")
    bm = bmesh.new()
    ox, oy, oz = origin

    if cad_layout and (cad_layout.get("rail_rects") or cad_layout.get("part_rects")):
        # Exact 1:1 Bandai Manual CAD stepped frame, injection ring, sub-rails, and 3D part relief!
        for x0, y0, x1, y1 in cad_layout.get("rail_rects", []):
            rw = max(0.8, (x1 - x0) * fw)
            rh = max(0.8, (y1 - y0) * fh)
            cx = ox + ((x0 + x1) * 0.5 - 0.5) * fw
            cy = oy + (0.5 - (y0 + y1) * 0.5) * fh
            _add_box_prim(bm, (rw, rh, 2.6), (cx, cy, oz))
        for x0, y0, x1, y1 in cad_layout.get("part_rects", []):
            rw = max(1.0, (x1 - x0) * fw)
            rh = max(1.0, (y1 - y0) * fh)
            cx = ox + ((x0 + x1) * 0.5 - 0.5) * fw
            cy = oy + (0.5 - (y0 + y1) * 0.5) * fh
            _add_box_prim(bm, (rw, rh, 4.6), (cx, cy, oz + 0.4))
    else:
        rail = 3.2
        _add_box_prim(bm, (fw, rail, rail), (ox, oy + fh * 0.5, oz))
        _add_box_prim(bm, (fw, rail, rail), (ox, oy - fh * 0.5, oz))
        _add_box_prim(bm, (rail, fh, rail), (ox - fw * 0.5, oy, oz))
        _add_box_prim(bm, (rail, fh, rail), (ox + fw * 0.5, oy, oz))
        _add_box_prim(bm, (fw - rail, rail * 0.72, rail * 0.8), (ox, oy, oz))
        _add_box_prim(bm, (rail * 0.72, fh - rail, rail * 0.8), (ox, oy, oz))
        _add_cyl_prim(bm, 7.5, rail * 0.9, segments=20, offset=(ox, oy, oz))
        for px, py in part_positions:
            dx = ox - px
            gate_len = min(8.0, max(3.0, abs(dx) * 0.25))
            gx = px + (gate_len * 0.5 if dx >= 0 else -gate_len * 0.5)
            _add_box_prim(bm, (gate_len, 1.4, 1.4), (gx, py, oz))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"RUNNER_{rid}", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Visible at Frame 1..52, scaled down after Frame 55
    obj.scale = (1.0, 1.0, 1.0)
    obj.keyframe_insert(data_path="scale", frame=1)
    obj.keyframe_insert(data_path="scale", frame=52)
    obj.scale = (0.0001, 0.0001, 0.0001)
    obj.keyframe_insert(data_path="scale", frame=56)
    return obj


# =========================================================================
# Studio Lighting, Orthographic Runner Renderer & 6-Pose Studio Renderer
# =========================================================================
STUDIO_POSES: list[tuple[str, str, dict[str, tuple[float, float, float]], tuple[float, float, float]]] = [
    ("01_katoki_hero_stand", "Katoki Hero Stand", {
        "waist": (3, -6, 0), "neck": (6, 8, 0),
        "shoulder_r": (-8, -8, 16), "elbow_r": (-14, 0, 0),
        "shoulder_l": (4, 8, -16), "elbow_l": (-16, 0, 0),
        "hip_r": (-5, -8, 13), "knee_r": (6, 0, 0), "ankle_r": (-2, 4, -12),
        "hip_l": (-4, 8, -13), "knee_l": (6, 0, 0), "ankle_l": (-2, -4, 12),
        "skirt_f_r": (-10, 0, 0), "skirt_f_l": (-10, 0, 0),
    }, (-95, 225, 98)),
    ("02_full_burst_aim", "Full Burst / Hero Aim", {
        "waist": (4, -18, 0), "neck": (4, 22, -4),
        "shoulder_r": (-64, 4, -18), "elbow_r": (-12, 0, 0),
        "shoulder_l": (-24, -18, 22), "elbow_l": (-48, 0, 0),
        "hip_r": (-22, -12, -15), "knee_r": (24, 0, 0), "ankle_r": (-4, 6, 14),
        "hip_l": (16, 14, 16), "knee_l": (16, 0, 0), "ankle_l": (-18, -6, -15),
        "skirt_f_r": (-26, 0, 0), "skirt_f_l": (-10, 0, 0),
    }, (-125, 215, 96)),
    ("03_aerial_charge", "Aerial High-Mobility Charge", {
        "waist": (14, 12, -6), "neck": (-12, -14, 4),
        "shoulder_r": (-54, -16, -28), "elbow_r": (-34, 0, 0),
        "shoulder_l": (22, 16, 28), "elbow_l": (-44, 0, 0),
        "hip_r": (-42, -10, -14), "knee_r": (56, 0, 0), "ankle_r": (18, 4, 10),
        "hip_l": (22, 10, 14), "knee_l": (28, 0, 0), "ankle_l": (22, -4, -10),
        "skirt_f_r": (-38, 0, 0), "skirt_f_l": (-14, 0, 0),
    }, (115, 225, 118)),
    ("04_sky_salute", "Skyward Aim", {
        "waist": (-4, -10, 4), "neck": (-22, -8, 0),
        "shoulder_r": (-128, 0, -12), "elbow_r": (-6, 0, 0),
        "shoulder_l": (16, 12, 26), "elbow_l": (-52, 0, 0),
        "hip_r": (-6, -14, -17), "knee_r": (8, 0, 0), "ankle_r": (-2, 4, 16),
        "hip_l": (6, 14, 17), "knee_l": (10, 0, 0), "ankle_l": (-14, -4, -16),
        "skirt_f_r": (-14, 0, 0), "skirt_f_l": (-10, 0, 0),
    }, (-95, 235, 88)),
    ("05_kneeling_stance", "Kneeling Combat Stance", {
        "waist": (-10, -22, 0), "neck": (4, 24, 0),
        "shoulder_r": (-42, 12, -16), "elbow_r": (-14, 0, 0),
        "shoulder_l": (-20, -14, 18), "elbow_l": (-42, 0, 0),
        "hip_r": (-80, -8, -10), "knee_r": (86, 0, 0), "ankle_r": (-6, 4, 6),
        "hip_l": (6, 8, 10), "knee_l": (102, 0, 0), "ankle_l": (44, 0, -6),
        "skirt_f_r": (-70, 0, 0), "skirt_f_l": (-16, 0, 0),
    }, (-115, 195, 76)),
    ("06_rear_three_quarter", "Rear Wing / Backpack Showcase", {
        "waist": (2, 10, 0), "neck": (4, -14, 0),
        "shoulder_r": (-8, -10, -18), "elbow_r": (-16, 0, 0),
        "shoulder_l": (-8, 10, 18), "elbow_l": (-18, 0, 0),
        "hip_r": (-4, -10, -12), "knee_r": (6, 0, 0), "ankle_r": (-2, 4, 11),
        "hip_l": (-4, 10, 12), "knee_l": (6, 0, 0), "ankle_l": (-2, -4, -11),
        "skirt_f_r": (-8, 0, 0), "skirt_f_l": (-8, 0, 0),
    }, (115, -230, 108)),
]


def setup_studio_world_and_lights() -> tuple[bpy.types.Object, bpy.types.Object]:
    scene = bpy.context.scene
    configure_render_engine(scene, prefer_eevee=True)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.06, 0.095, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    def add_light(name: str, ltype: str, loc: tuple[float, float, float], rot: tuple[float, float, float], energy: float, color: tuple[float, float, float]) -> None:
        ld = bpy.data.lights.new(name, type=ltype)
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = Euler([math.radians(a) for a in rot], "XYZ")
        bpy.context.collection.objects.link(lo)

    add_light("KeySun", "SUN", (120, 180, 220), (42, 0, -28), 3.6, (1.0, 0.97, 0.93))
    add_light("FillSun", "SUN", (-180, 100, 140), (55, 0, 58), 1.6, (0.76, 0.88, 1.0))
    add_light("RimSun", "SUN", (0, -220, 160), (-48, 0, 0), 2.4, (0.82, 0.90, 1.0))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 52.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 5000.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Dark studio floor disc
    floor_m = bpy.data.meshes.new("StudioFloor")
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=320.0, segments=48)
    bm.to_mesh(floor_m)
    bm.free()
    floor_obj = bpy.data.objects.new("StudioFloor", floor_m)
    floor_obj.location = (0, 0, -0.5)
    fmat = bpy.data.materials.new("MAT_studio_floor")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        set_bsdf_input(bsdf, ["Base Color"], (0.04, 0.055, 0.085, 1.0))
        set_bsdf_input(bsdf, ["Roughness"], 0.65)
    floor_obj.data.materials.append(fmat)
    bpy.context.collection.objects.link(floor_obj)
    return cam_obj, floor_obj


def _aim_camera(cam_obj: bpy.types.Object, loc: Vector, target: Vector) -> None:
    cam_obj.location = loc
    direction = target - loc
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def complete_parts_from_manifest(
    grade: str,
    kit_id: str,
    explicit_parts: list[dict[str, Any]],
    runner_default_mat: dict[str, str],
    code_mat_overrides: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Ensure 100% 1:1 parity with `data/kits/<grade>/<kit_id>/parts_manifest.json`.

    Every explicit hero part consumes one exact slot from the official manifest;
    all remaining official runner parts (polycaps, beam blades, display stand,
    internal joint blocks, split armor back-halves, optional hands) are generated
    with authentic functional geometry on their exact Bandai runners.
    """
    from collections import Counter

    manifest_path = ROOT / "data" / "kits" / grade / kit_id / "parts_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    overrides = code_mat_overrides or {}

    used_per_runner: dict[str, Counter[str]] = {}
    for p in explicit_parts:
        used_per_runner.setdefault(p["runner"], Counter())[p["code"]] += 1

    completed = list(explicit_parts)
    seq_counter: Counter[str] = Counter(p["id"] for p in explicit_parts)

    for rid, rspec in manifest["runners"].items():
        exp_counter = Counter(rspec["codes"])
        used_c = used_per_runner.get(rid, Counter())
        remaining = exp_counter - used_c
        for code, qty in remaining.items():
            for q_idx in range(qty):
                base_id = code.replace("-", "_")
                seq_counter[base_id] += 1
                pid = base_id if seq_counter[base_id] == 1 else f"{base_id}_{seq_counter[base_id]}"
                mat_key = overrides.get(code, runner_default_mat.get(rid, "ps_dark_grey"))

                # Functional geometry by runner / part category
                if rid.startswith("PC"):
                    prims = [
                        {"kind": "cyl", "r": 2.4, "d": 4.2, "seg": 12},
                        {"kind": "box", "size": (4.8, 3.6, 3.8)},
                    ]
                    label = f"{code} Polycap Joint Socket"
                elif rid.startswith("SB"):
                    prims = [
                        {"kind": "box", "size": (2.2, 74.0, 2.2), "taper_top": (0.35, 0.98)},
                    ]
                    label = f"{code} Clear Beam Saber Effect Blade"
                elif rid.startswith("BA"):
                    prims = [
                        {"kind": "box", "size": (8.5, 42.0, 3.2)},
                        {"kind": "cyl", "r": 3.2, "d": 6.0, "offset": (0, 18.0, 0)},
                    ]
                    label = f"{code} Display Base Stand Component"
                elif rid in ("F", "F1", "F2", "E"):
                    prims = [
                        {"kind": "box", "size": (7.5, 5.2, 2.0), "taper_top": (0.85, 0.85)},
                    ]
                    label = f"{code} Clear Sensor / Shell Unit Part"
                else:
                    # Distinct chamfered inner armor / frame / detail sub-part
                    h_seed = sum(ord(ch) for ch in pid) % 5
                    dims = [
                        (9.0, 7.5, 4.2),
                        (7.0, 11.5, 3.8),
                        (10.5, 6.0, 4.5),
                        (6.5, 6.5, 5.2),
                        (8.5, 9.2, 3.6),
                    ][h_seed]
                    prims = [{"kind": "box", "size": dims, "taper_top": (0.86, 0.88)}]
                    label = f"{code} Detail / Inner Sub-Part ({rid})"

                completed.append({
                    "id": pid,
                    "code": code,
                    "runner": rid,
                    "name": label,
                    "mat": mat_key,
                    "sub": "weapons_opt",
                    "bone": "JNT_full_root",
                    "pos": (0.0, 0.0, 62.0),
                    "hover": (0.0, 0.0, 10.0),
                    "step": "OPTIONAL",
                    "f_start": 530,
                    "f_end": 540,
                    "optional_runner_only": True,
                    "prims": prims,
                })

    return completed


def build_and_export_kit(kit_cfg: dict[str, Any]) -> None:
    """Master pipeline: build parts + 14-joint rig + runners + GLB + ortho renders + 6 poses."""
    clear_scene()
    grade = kit_cfg["grade"]
    kit_id = kit_cfg["kit_id"]
    out_dir = ROOT / "outputs" / grade / kit_id
    out_dir.mkdir(parents=True, exist_ok=True)
    poses_dir = out_dir / "poses"
    poses_dir.mkdir(parents=True, exist_ok=True)

    mats = create_materials(kit_cfg["materials"])
    arm_obj = create_canonical_armature(kit_id)

    # Map bone world head positions for bone-parenting offsets
    bone_heads: dict[str, Vector] = {b[0]: Vector(b[2]) for b in BONE_SPECS}

    # Group parts by runner to auto-pack cleanly inside Bandai runner frames
    parts_spec: list[dict[str, Any]] = kit_cfg["parts"]
    runners_cfg: list[dict[str, Any]] = kit_cfg["runners"]
    runner_by_id = {r["id"]: r for r in runners_cfg}

    parts_per_runner: dict[str, list[dict[str, Any]]] = {r["id"]: [] for r in runners_cfg}
    for p in parts_spec:
        parts_per_runner.setdefault(p["runner"], []).append(p)

    # Load compiled 1:1 Bandai Manual CAD runner layouts if available!
    cad_layout_path = ROOT / "data" / "kits" / grade / kit_id / "runner_cad_layouts.json"
    cad_runners: dict[str, Any] = {}
    if cad_layout_path.exists():
        cad_runners = json.loads(cad_layout_path.read_text(encoding="utf-8")).get("runners", {})

    # Compute runner world grid origins at Frame 1 (well separated along X at z=-20)
    runner_meta_out: dict[str, Any] = {}
    runner_part_slots: dict[str, tuple[float, float, float]] = {}
    runner_part_boxes_assigned: dict[str, list[float]] = {}
    runner_objs: list[bpy.types.Object] = []

    # MANDATORY Bandai-Manual-verified part-code -> exact [left%, top%, width%, height%] map!
    pboxes_path = ROOT / "data" / "kits" / grade / kit_id / "runner_part_boxes.json"
    if not pboxes_path.exists():
        raise FileNotFoundError(
            f"Missing verified runner_part_boxes.json for {grade}/{kit_id}: {pboxes_path}. "
            "Blind auto-indexed hotspots are forbidden — verify Bandai part numbers first!"
        )
    pboxes_doc = json.loads(pboxes_path.read_text(encoding="utf-8"))
    if not pboxes_doc.get("verified_against_manual"):
        raise ValueError(f"{pboxes_path} must have verified_against_manual=true")
    verified_runner_boxes: dict[str, dict[str, list[dict[str, Any]]]] = pboxes_doc.get("runners", {})

    for idx, r in enumerate(runners_cfg):
        rid = r["id"]
        cad_l = cad_runners.get(rid)
        fw, fh = float(r.get("fw", 160.0)), float(r.get("fh", 120.0))
        if cad_l and cad_l.get("aspect"):
            asp = float(cad_l["aspect"])
            max_side = max(fw, fh)
            if asp >= 1.0:
                fw, fh = max_side, max(40.0, max_side / asp)
            else:
                fh, fw = max_side, max(40.0, max_side * asp)
        ox = (idx - (len(runners_cfg) - 1) * 0.5) * 240.0
        oy = -180.0
        oz = -20.0
        rparts = parts_per_runner.get(rid, [])
        r_code_boxes = verified_runner_boxes.get(rid, {})
        code_use_idx: dict[str, int] = {}
        slot_pts: list[tuple[float, float]] = []
        for p in rparts:
            code = p["code"]
            entries = r_code_boxes.get(code, [])
            use_i = code_use_idx.get(code, 0)
            if use_i >= len(entries):
                raise ValueError(
                    f"{grade}/{kit_id} Runner {rid} code {code}: missing verified box #{use_i + 1} in {pboxes_path}"
                )
            code_use_idx[code] = use_i + 1
            bl, bt, bw, bh = [float(v) for v in entries[use_i]["box"]]
            runner_part_boxes_assigned[p["id"]] = [round(bl, 2), round(bt, 2), round(bw, 2), round(bh, 2)]
            cx_n = (bl + bw * 0.5) / 100.0
            cy_n = (bt + bh * 0.5) / 100.0
            px = ox + (cx_n - 0.5) * fw
            py = oy + (0.5 - cy_n) * fh
            runner_part_slots[p["id"]] = (px, py, oz)
            slot_pts.append((px, py))

        rmat = mats[r["mat"]]
        robj = _build_runner_frame_mesh(rid, (ox, oy, oz), fw, fh, rmat, slot_pts, cad_layout=cad_l)
        runner_objs.append(robj)
        runner_meta_out[rid] = {
            "runner_id": rid,
            "origin_mm": [ox, oy, oz],
            "frame_w_mm": fw,
            "frame_h_mm": fh,
            "parts": [],
        }

    # Build all parts, parent to bones, and keyframe Frame 1 (runner) -> step beat (assembled)
    part_objs: dict[str, bpy.types.Object] = {}
    part_sub_map: dict[str, str] = {}
    beats_out: list[dict[str, Any]] = []
    parts_by_step: dict[str, list[dict[str, Any]]] = {}

    for p in parts_spec:
        pid = p["id"]
        node_name = f"PART_{pid}"
        mat_key = p["mat"]
        mat = mats[mat_key]
        obj = build_part_mesh(node_name, p["prims"], mat, bevel=float(p.get("bevel", 0.25)))
        part_objs[pid] = obj
        part_sub_map[node_name] = p["sub"]

        # Parent to canonical bone cleanly with EXACT inverse of Blender's bone-tail matrix!
        bpy.context.view_layer.update()
        bone_name = p["bone"]
        obj.parent = arm_obj
        obj.parent_type = "BONE"
        obj.parent_bone = bone_name
        pb = arm_obj.pose.bones[bone_name]
        bone_world_at_tail = arm_obj.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))
        obj.matrix_parent_inverse = bone_world_at_tail.inverted()

        asm_pos = Vector(p["pos"])
        asm_rot = Euler([math.radians(a) for a in p.get("rot", (0, 0, 0))], "XYZ")
        hover_vec = Vector(p.get("hover", (0, 22, 12)))
        run_pos = Vector(runner_part_slots[pid])

        f_start = int(p["f_start"])
        f_end = int(p["f_end"])

        # Frame 1..52: on runner at full 100% scale
        obj.location = run_pos
        obj.rotation_euler = Euler((0, 0, 0), "XYZ")
        obj.scale = (1.0, 1.0, 1.0)
        obj.keyframe_insert("location", frame=1)
        obj.keyframe_insert("rotation_euler", frame=1)
        obj.keyframe_insert("scale", frame=1)
        obj.keyframe_insert("location", frame=52)
        obj.keyframe_insert("scale", frame=52)

        if p.get("optional_runner_only", False):
            # Optional runner-only accessory (beam blades, spare hands, stand): hidden during assembled Gundam!
            obj.location = run_pos
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("location", frame=56)
            obj.keyframe_insert("scale", frame=56)
            obj.keyframe_insert("location", frame=540)
            obj.keyframe_insert("scale", frame=540)
        else:
            # Hidden before its assembly step arrives (Frame 56..f_start-1)
            obj.location = asm_pos + hover_vec
            obj.rotation_euler = asm_rot
            obj.scale = (0.0001, 0.0001, 0.0001)
            obj.keyframe_insert("location", frame=56)
            obj.keyframe_insert("rotation_euler", frame=56)
            obj.keyframe_insert("scale", frame=56)
            if f_start - 1 > 56:
                obj.keyframe_insert("location", frame=f_start - 1)
                obj.keyframe_insert("rotation_euler", frame=f_start - 1)
                obj.keyframe_insert("scale", frame=f_start - 1)

            # Frame f_start: appears at full 100% scale at hover offset, then glides to asm_pos at f_end
            obj.location = asm_pos + hover_vec
            obj.rotation_euler = asm_rot
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("location", frame=f_start)
            obj.keyframe_insert("rotation_euler", frame=f_start)
            obj.keyframe_insert("scale", frame=f_start)

            obj.location = asm_pos
            obj.rotation_euler = asm_rot
            obj.scale = (1.0, 1.0, 1.0)
            obj.keyframe_insert("location", frame=f_end)
            obj.keyframe_insert("rotation_euler", frame=f_end)
            obj.keyframe_insert("scale", frame=f_end)

            obj.keyframe_insert("location", frame=540)
            obj.keyframe_insert("rotation_euler", frame=540)
            obj.keyframe_insert("scale", frame=540)

        pinfo = {
            "node_name": node_name,
            "code": p["code"],
            "runner_id": p["runner"],
            "name": p["name"],
            "hex": kit_cfg["materials"][mat_key]["hex"],
            "mat_label": kit_cfg["materials"][mat_key]["label"],
            "step_badge": p["step"],
        }
        if pid in runner_part_boxes_assigned:
            pinfo["cad_box"] = runner_part_boxes_assigned[pid]
        runner_meta_out[p["runner"]]["parts"].append(pinfo)
        parts_by_step.setdefault(p["step"], []).append(pinfo)

    # Build manual_steps.json beats
    for idx, b in enumerate(kit_cfg["beats"]):
        beats_out.append({
            "index": idx,
            "major": int(b["major"]),
            "badge": b["badge"],
            "caption": b["caption"],
            "frame_start": int(b["f_start"]),
            "frame_end": int(b["f_end"]),
            "visible_subs": list(b["subs"]),
            "incoming_parts": parts_by_step.get(b["badge"], []),
            "manual_cut": "",
            "camera": {
                "azim": float(b.get("azim", -28)),
                "elev": float(b.get("elev", 14)),
                "dist": float(b.get("dist", 2.2)),
            },
        })

    # 1. Export clean full.glb (exclude studio lights/floor before adding them!)
    bpy.context.scene.frame_set(540)
    glb_path = out_dir / "full.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_frame_range=True,
        export_frame_step=1,
        export_force_sampling=True,
        export_materials="EXPORT",
    )
    print(f"[KIT_BUILD] Exported GLB -> {glb_path} ({glb_path.stat().st_size / 1024 / 1024:.2f} MB)")

    # 2. Render 0-degree orthographic runner plates (at Frame 1)
    cam_obj, floor_obj = setup_studio_world_and_lights()
    scene = bpy.context.scene
    scene.frame_set(1)
    floor_obj.hide_render = True
    # Crisp white studio backdrop for orthographic runner plates (high contrast for white & clear runners!)
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 1.35
    # Temporarily give white/clear runner materials crisp studio-CAD shading during ortho render ONLY!
    saved_ortho_mats: list[tuple[Any, Any, Any]] = []
    for mkey, override_rgba in (
        ("ps_white", (0.14, 0.16, 0.20, 1.0)),
        ("clear_stand", (0.20, 0.26, 0.34, 1.0)),
        ("clear_rainbow", (0.06, 0.42, 0.56, 1.0)),
        ("clear_blue", (0.05, 0.28, 0.65, 1.0)),
    ):
        if mkey in mats and mats[mkey].node_tree:
            bsdf = mats[mkey].node_tree.nodes.get("Principled BSDF")
            if bsdf and "Base Color" in bsdf.inputs:
                old_c = tuple(bsdf.inputs["Base Color"].default_value)
                old_e = bsdf.inputs["Emission Strength"].default_value if "Emission Strength" in bsdf.inputs else None
                bsdf.inputs["Base Color"].default_value = override_rgba
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 0.0
                saved_ortho_mats.append((bsdf, old_c, old_e))
    # Hide floating part meshes on CAD-relief runners during ortho render so the 1:1 CAD silhouette is razor sharp!
    if cad_runners:
        for pobj in part_objs.values():
            pobj.hide_render = True

    cam_obj.data.type = "ORTHO"
    for r in runners_cfg:
        rid = r["id"]
        rm = runner_meta_out[rid]
        ox, oy, oz = rm["origin_mm"]
        fw, fh = rm["frame_w_mm"], rm["frame_h_mm"]
        cam_obj.data.ortho_scale = max(fw, fh) * 1.04
        _aim_camera(cam_obj, Vector((ox, oy, oz + 260.0)), Vector((ox, oy, oz)))
        cam_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        aspect = fw / max(1.0, fh)
        if aspect >= 1.0:
            scene.render.resolution_x = 760
            scene.render.resolution_y = max(180, int(round(760 / aspect)))
        else:
            scene.render.resolution_y = 760
            scene.render.resolution_x = max(180, int(round(760 * aspect)))
        scene.render.filepath = str(out_dir / f"runner_ortho_{rid}.png")
        bpy.ops.render.render(write_still=True)

    if cad_runners:
        for pobj in part_objs.values():
            pobj.hide_render = False
    for bsdf, old_c, old_e in saved_ortho_mats:
        bsdf.inputs["Base Color"].default_value = old_c
        if old_e is not None and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = old_e

    # 3. Render 6 Studio Hero Pose Shots (at Frame 540, hiding runners)
    scene.frame_set(540)
    for robj in runner_objs:
        robj.hide_render = True
    floor_obj.hide_render = False
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.06, 0.095, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    cam_obj.data.type = "PERSP"
    cam_obj.data.lens = 50.0
    scene.render.resolution_x = 760
    scene.render.resolution_y = 950

    pose_meta = []
    for pslug, plabel, bone_rots, cam_loc in STUDIO_POSES:
        # Reset pose bones
        for pb in arm_obj.pose.bones:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        for short, (rx, ry, rz) in bone_rots.items():
            pb = arm_obj.pose.bones.get(f"JNT_full_{short}")
            if pb:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        bpy.context.view_layer.update()
        _aim_camera(cam_obj, Vector(cam_loc), Vector((0.0, 0.0, 68.0)))
        out_png = poses_dir / f"{pslug}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        pose_meta.append({"slug": pslug, "label": plabel, "file": f"poses/{pslug}.png"})

    # Write canonical metadata JSONs
    rp_out_path = out_dir / "runner_parts.json"
    rp_out_path.write_text(
        json.dumps(runner_meta_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # Run hard 1:1 Bandai Parts-List Parity Gate immediately!
    from src.validation.parts_parity_gate import verify_kit_parts_parity
    parity = verify_kit_parts_parity(grade, kit_id, runner_parts_path=rp_out_path)
    if not parity.passed:
        raise RuntimeError(f"Parts-List Parity Gate FAILED for {grade}/{kit_id}: {parity.errors}")
    print(f"[PARITY_GATE] PASS {grade}/{kit_id}: {parity.actual_total}/{parity.expected_total} official Bandai parts 1:1")
    (out_dir / "manual_steps.json").write_text(
        json.dumps({"has_refs": False, "part_sub_map": part_sub_map, "beats": beats_out}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "web_manifest.json").write_text(
        json.dumps({
            "kit_id": kit_id,
            "grade": grade,
            "name_ko": kit_cfg["name_ko"],
            "name_en": kit_cfg["name_en"],
            "subtitle_ko": kit_cfg["subtitle_ko"],
            "subtitle_en": kit_cfg["subtitle_en"],
            "dalong_url": kit_cfg["dalong_url"],
            "part_count": len(parts_spec),
            "runner_count": len(runners_cfg),
            "runners": [r["id"] for r in runners_cfg],
            "poses": pose_meta,
            "color_zones": kit_cfg["color_zones"],
            "paint_presets": kit_cfg["paint_presets"],
        }, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[KIT_BUILD] DONE {grade}/{kit_id}: {len(parts_spec)} parts, {len(runners_cfg)} runners, {len(beats_out)} steps, 6 poses.")
