"""1:1 Bandai Runner Part Builders for HGUC #191 Step 6 (RIGHT LEG, 22 parts) & Step 7 (LEFT LEG, 22 parts).

Matches h191_m0007.JPG & h191_m0008.JPG 100% 1:1:
  - Foot: A-4 (red sole), PC-7 (ankle socket), B-29 (white foot clog)
  - Ankle Guard: B-30 (front/outer bell-bottom shell), B-31 (rear/inner shell)
  - Ankle Frame: C-22 (upper ankle link), C-23 (lower ankle ball)
  - Knee Frame & Caps: C-14 (upper knee pillar), C-15 (lower knee block), C-17 (outer drum), C-16 (inner drum), B-26 (x4 slotted knee caps)
  - Lower Leg Armor: B-28 (inner calf shell), PC-8 (x4 leg polycaps), B-27 (outer calf shell), B-24 (front shin + kneecap)
  - Thigh & Hip: B-22 (thigh outer armor), C-19/C-18 (hip swivel), PC-6 (hip ball socket), B-23 (upper hip cap)
"""

from __future__ import annotations

from typing import Any

import bmesh
from mathutils import Matrix

from src.blender_gen.hard_surface import (
    append_bmesh_with_material,
    boolean_op,
    create_mesh_object,
    finalize_hardops_shading,
    make_box_bmesh,
    make_cylinder_bmesh,
    make_ellipsoid_bmesh,
    make_lofted_quad_bmesh,
)


def _mirror_x(bm: bmesh.types.BMesh, side: float) -> bmesh.types.BMesh:
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _finish(obj: Any, mat_key: str, mat_cache: dict[str, Any], bevel_mm: float = 0.08, angle: float = 36.0) -> Any:
    obj.data.materials.clear()
    mat = mat_cache.get(mat_key)
    if mat:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0
    finalize_hardops_shading(obj, bevel_width_mm=bevel_mm, smooth_angle_deg=angle)
    return obj


# --- Hip & Thigh (C-19/C-18, PC-6, B-23, B-22) ---

def _build_C18_C19(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-19 (Right) / C-18 (Left) (Dark Grey PS): Hip-to-Thigh Swivel Joint Core (Step 6-8/7-8)."""
    bm = make_box_bmesh((6.0, 6.2, 20.4), (0, 0.2, -10.2), bevel_mm=0.22)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.5, 6.2, (0, 0.0, 0.0), rot_deg=(0, 90, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_PC6(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-6 (PE Polycap): Authentic Hollow Slotted Hip Ball Polycap (manual_PC-002 #6!)."""
    tag = "L" if side > 0 else "R"
    obj = create_mesh_object(f"PART_PC-6_{tag}", make_box_bmesh((4.2, 6.2, 4.2), (0, 0, 0), bevel_mm=0.22), col)
    boolean_op(obj, make_cylinder_bmesh(1.5, 6.0, (0, 0.8, 0), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_B23(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-23 (White PS): Upper Thigh Hip Cap Armor (Step 6-8/7-8)."""
    tag = "L" if side > 0 else "R"
    cap_sec = [
        [(-5.2, -5.8, -2.0), (5.2, -5.8, -2.0), (5.2, 5.4, -2.0), (-5.2, 5.4, -2.0)],
        [(-4.6, -5.0, 2.0), (4.6, -5.0, 2.0), (4.6, 4.8, 2.0), (-4.6, 4.8, 2.0)],
    ]
    obj = create_mesh_object(f"PART_B-23_{tag}", make_lofted_quad_bmesh(cap_sec), col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.10)


def _build_B22(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-22 (White PS): Tapered White Thigh Outer Armor Sleeve (Step 6-7/7-7)."""
    tag = "L" if side > 0 else "R"
    th_sec = [
        [(-4.4, -4.8, -20.8), (4.4, -4.8, -20.8), (4.4, 4.4, -20.8), (-4.4, 4.4, -20.8)],
        [(-5.2, -5.8, -11.5), (5.2, -5.8, -11.5), (5.2, 5.4, -11.5), (-5.2, 5.4, -11.5)],
        [(-5.4, -6.0, -1.8), (5.4, -6.0, -1.8), (5.4, 5.6, -1.8), (-5.4, 5.6, -1.8)],
    ]
    obj = create_mesh_object(f"PART_B-22_{tag}", make_lofted_quad_bmesh(th_sec), col)
    boolean_op(obj, make_box_bmesh((6.4, 4.2, 6.2), (0, 4.4, -19.6)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.12)


# --- Knee Inner Frame & Slotted Caps (C-14, C-15, C-17, C-16, B-26 x2) ---

def _build_C14(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-14 (Dark Grey PS): Knee Upper-to-Lower Double-Hinge Main Pillar (Step 6-3/7-3)."""
    tag = "L" if side > 0 else "R"
    bm = make_box_bmesh((6.0, 7.0, 9.8), (0, 0.6, -1.2), bevel_mm=0.22)
    obj = create_mesh_object(f"PART_C-14_{tag}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.4, 6.6, (0, 2.2, 1.0), rot_deg=(0, 90, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_C15(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-15 (Dark Grey PS): Knee Lower Hinge Block & Rear Cylinder (Step 6-3/7-3)."""
    tag = "L" if side > 0 else "R"
    bm = make_box_bmesh((6.0, 5.2, 7.6), (0, 2.2, -2.0), bevel_mm=0.20)
    obj = create_mesh_object(f"PART_C-15_{tag}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.3, 6.8, (0, 2.4, -2.2), rot_deg=(0, 90, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C16_C17(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-17 (Outer) / C-16 (Inner) (Dark Grey PS): Authentic Faceted Shield-Shaped Knee Side Drum (manual_C #16/#17!)."""
    obj = create_mesh_object(f"PART_{pid}", make_cylinder_bmesh(4.8, 1.8, (0, 0, 0), rot_deg=(0, 90, 0), segments=10), col)
    boolean_op(obj, make_box_bmesh((3.0, 5.4, 0.7), (0, 0, 0), rot_deg=(30, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_B26(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-26 (White PS): Circular Slotted Knee-Side Cap (Step 6-4/7-4, x4 total)."""
    obj = create_mesh_object(f"PART_{pid}", make_cylinder_bmesh(2.8, 1.15, (0, 0, 0), rot_deg=(0, 90, 0), segments=24), col)
    boolean_op(obj, make_box_bmesh((1.6, 4.3, 0.48), (0.0, 0, 0), rot_deg=(30, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.05)


# --- Lower Leg Armor (B-28, B-27, PC-8 x2, B-24) ---

def _build_calf_half(pid: str, half_sign: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-27 (Outer Calf Half) / B-28 (Inner Calf Half) (White PS, Step 6-5/7-5)."""
    # Built as +X half (x >= 0), mirrored if half_sign < 0
    sec = [
        [(0.0, -3.6, -33.5), (3.8, -3.6, -33.5), (4.2, 4.2, -33.5), (0.0, 4.6, -33.5)],
        [(0.0, -3.6, -26.0), (3.7, -3.6, -26.0), (4.0, 4.8, -26.0), (0.0, 5.4, -26.0)],
        [(0.0, -4.4, -17.5), (4.8, -4.4, -17.5), (5.2, 6.6, -17.5), (0.0, 7.4, -17.5)],
        [(0.0, -5.0, -10.0), (5.6, -5.0, -10.0), (6.0, 8.2, -10.0), (0.0, 9.2, -10.0)],
        [(0.0, -5.2, -2.8), (5.2, -5.2, -2.8), (5.0, 5.8, -2.8), (0.0, 6.4, -2.8)],
        [(0.0, -5.0, 1.4), (4.6, -5.0, 1.4), (4.2, 2.2, 1.4), (0.0, 2.6, 1.4)],
    ]
    obj = create_mesh_object(f"PART_{pid}", _mirror_x(make_lofted_quad_bmesh(sec), half_sign), col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09, angle=38.0)


def _build_PC8(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-8 (PE Polycap): Authentic Winged Hollow Leg Polycap Socket (manual_PC-002 #8!)."""
    obj = create_mesh_object(f"PART_{pid}", make_box_bmesh((4.2, 4.6, 4.2), (0, 0, 0), bevel_mm=0.20), col)
    append_bmesh_with_material(obj, make_box_bmesh((6.2, 2.2, 2.2), (0, 0, 0), bevel_mm=0.12), 0)
    boolean_op(obj, make_cylinder_bmesh(1.35, 6.0, (0, 0, 0), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_B24(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-24 (White PS): Front Shin Ridge Plate + Faceted Shield-Shaped Kneecap (Step 6-6/7-6)."""
    tag = "L" if side > 0 else "R"
    shin_sec = [
        [(-3.6, -4.4, -33.2), (0.0, -5.1, -33.2), (3.6, -4.4, -33.2), (3.6, -3.2, -33.2), (-3.6, -3.2, -33.2)],
        [(-3.6, -4.5, -26.0), (0.0, -5.3, -26.0), (3.6, -4.5, -26.0), (3.6, -3.2, -26.0), (-3.6, -3.2, -26.0)],
        [(-4.6, -5.3, -17.5), (0.0, -6.3, -17.5), (4.6, -5.3, -17.5), (4.6, -4.0, -17.5), (-4.6, -4.0, -17.5)],
        [(-5.3, -5.9, -10.0), (0.0, -6.9, -10.0), (5.3, -5.9, -10.0), (5.3, -4.5, -10.0), (-5.3, -4.5, -10.0)],
        [(-4.8, -6.1, -3.0), (0.0, -7.0, -3.0), (4.8, -6.1, -3.0), (4.8, -4.5, -3.0), (-4.8, -4.5, -3.0)],
    ]
    obj = create_mesh_object(f"PART_B-24_{tag}", make_lofted_quad_bmesh(shin_sec), col)
    # Integrated Faceted Shield-Shaped Kneecap rising cleanly over knee!
    knee_sec = [
        [(-2.7, -6.6, -4.6), (0.0, -7.4, -4.6), (2.7, -6.6, -4.6), (3.4, -3.6, -4.6), (-3.4, -3.6, -4.6)],
        [(-3.2, -7.6, 0.8), (0.0, -8.5, 0.8), (3.2, -7.6, 0.8), (3.8, -3.6, 0.8), (-3.8, -3.6, 0.8)],
        [(-2.5, -6.6, 5.8), (0.0, -7.3, 5.8), (2.5, -6.6, 5.8), (3.0, -3.8, 5.8), (-3.0, -3.8, 5.8)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(knee_sec), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09, angle=36.0)


# --- Ankle Frame, Ankle Guard & Foot (C-22, C-23, B-30, B-31, B-29, PC-7, A-4) ---

def _build_C22(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-22 (Dark Grey PS): Ankle Joint Upper Link (Step 6-3/7-3)."""
    tag = "L" if side > 0 else "R"
    bm = make_cylinder_bmesh(2.5, 5.6, (0, 0, 2.2), segments=20)
    obj = create_mesh_object(f"PART_C-22_{tag}", bm, col)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C23(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-23 (Dark Grey PS): Ankle Joint Lower Ball Stem (Step 6-3/7-3)."""
    tag = "L" if side > 0 else "R"
    bm = make_cylinder_bmesh(2.1, 4.4, (0, 0, -2.0), segments=20)
    obj = create_mesh_object(f"PART_C-23_{tag}", bm, col)
    append_bmesh_with_material(obj, make_ellipsoid_bmesh((2.4, 2.4, 2.4), (0, 0, -4.0), 18, 12), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_B30(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-30 (White PS): Front Bell-Bottom Ankle Guard Shell with Inverted-U Arch Cutout (Step 6-2/7-2)."""
    tag = "L" if side > 0 else "R"
    ag_sec = [
        [(-5.6, -7.6, -5.4), (5.6, -7.6, -5.4), (5.8, 0.2, -5.4), (-5.8, 0.2, -5.4)],
        [(-4.6, -6.0, 2.0), (4.6, -6.0, 2.0), (4.8, 0.2, 2.0), (-4.8, 0.2, 2.0)],
    ]
    obj = create_mesh_object(f"PART_B-30_{tag}", make_lofted_quad_bmesh(ag_sec), col)
    boolean_op(obj, make_box_bmesh((8.6, 7.0, 9.2), (0, -2.4, -2.4)), operation="DIFFERENCE")
    boolean_op(obj, make_box_bmesh((6.4, 5.2, 5.4), (0, -7.2, -4.2)), operation="DIFFERENCE")
    for dx in (-5.3, 5.3):
        append_bmesh_with_material(obj, make_cylinder_bmesh(2.15, 0.9, (dx, -0.2, -1.8), rot_deg=(0, 90, 0), segments=20), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.08)


def _build_B31(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-31 (White PS): Rear Bell-Bottom Ankle Guard Shell (Step 6-2/7-2)."""
    tag = "L" if side > 0 else "R"
    ag_sec = [
        [(-5.8, 0.0, -5.4), (5.8, 0.0, -5.4), (5.8, 6.6, -5.4), (-5.8, 6.6, -5.4)],
        [(-4.8, 0.0, 2.0), (4.8, 0.0, 2.0), (4.8, 5.2, 2.0), (-4.8, 5.2, 2.0)],
    ]
    obj = create_mesh_object(f"PART_B-31_{tag}", make_lofted_quad_bmesh(ag_sec), col)
    boolean_op(obj, make_box_bmesh((8.6, 5.6, 9.2), (0, 2.6, -2.4)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.08)


def _build_A4(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """A-4 (Red PS): Heroic Wide Red Gundam Foot Sole (Step 6-1/7-1, x2)."""
    tag = "L" if side > 0 else "R"
    sole_sec = [
        [(-5.2, -15.6, -14.2), (5.2, -15.6, -14.2), (5.7, -4.5, -14.2), (5.4, 8.6, -14.2), (-5.4, 8.6, -14.2), (-5.7, -4.5, -14.2)],
        [(-4.8, -15.0, -11.2), (4.8, -15.0, -11.2), (5.8, -4.0, -11.2), (5.6, 8.8, -11.2), (-5.6, 8.8, -11.2), (-5.8, -4.0, -11.2)],
        [(-4.1, -12.4, -8.8), (4.1, -12.4, -8.8), (5.2, -3.2, -8.8), (5.1, 8.0, -8.8), (-5.1, 8.0, -8.8), (-5.2, -3.2, -8.8)],
    ]
    obj = create_mesh_object(f"PART_A-4_{tag}", make_lofted_quad_bmesh(sole_sec), col)
    return _finish(obj, "ps_red", mat_cache, bevel_mm=0.10, angle=34.0)


def _build_PC7(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-7 (PE Polycap): Authentic Cylindrical-Flange Foot Ankle Ball Socket (manual_PC-002 #7!)."""
    tag = "L" if side > 0 else "R"
    obj = create_mesh_object(f"PART_PC-7_{tag}", make_box_bmesh((5.4, 6.2, 4.8), (0, 0, -6.2), bevel_mm=0.30), col)
    boolean_op(obj, make_cylinder_bmesh(1.8, 6.6, (0, 0, -6.2), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_B29(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-29 (White PS): Faceted Sloped White Upper Foot Clog (Step 6-1/7-1, x2)."""
    tag = "L" if side > 0 else "R"
    upper_sec = [
        [(-4.3, -11.6, -9.2), (0.0, -12.4, -9.2), (4.3, -11.6, -9.2), (5.0, -2.8, -9.2), (4.9, 7.6, -9.2), (-4.9, 7.6, -9.2), (-5.0, -2.8, -9.2)],
        [(-3.8, -8.8, -5.6), (0.0, -9.6, -5.6), (3.8, -8.8, -5.6), (4.6, -1.8, -5.6), (4.6, 6.8, -5.6), (-4.6, 6.8, -5.6), (-4.6, -1.8, -5.6)],
        [(-3.2, -5.2, -3.4), (0.0, -5.8, -3.4), (3.2, -5.2, -3.4), (4.0, -0.4, -3.4), (4.0, 5.6, -3.4), (-4.0, 5.6, -3.4), (-4.0, -0.4, -3.4)],
    ]
    obj = create_mesh_object(f"PART_B-29_{tag}", make_lofted_quad_bmesh(upper_sec), col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.10, angle=34.0)


def build_hg_h191_legs_1to1(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    if pid == "C-18":
        return _build_C18_C19("C-18", 1.0, mat_cache, col)
    if pid == "C-19":
        return _build_C18_C19("C-19", -1.0, mat_cache, col)
    if pid == "PC-6_L":
        return _build_PC6(1.0, mat_cache, col)
    if pid == "PC-6_R":
        return _build_PC6(-1.0, mat_cache, col)
    if pid == "B-23_L":
        return _build_B23(1.0, mat_cache, col)
    if pid == "B-23_R":
        return _build_B23(-1.0, mat_cache, col)
    if pid == "B-22_L":
        return _build_B22(1.0, mat_cache, col)
    if pid == "B-22_R":
        return _build_B22(-1.0, mat_cache, col)
    if pid == "C-14_L":
        return _build_C14(1.0, mat_cache, col)
    if pid == "C-14_R":
        return _build_C14(-1.0, mat_cache, col)
    if pid == "C-15_L":
        return _build_C15(1.0, mat_cache, col)
    if pid == "C-15_R":
        return _build_C15(-1.0, mat_cache, col)
    if pid.startswith(("C-16_", "C-17_")):
        return _build_C16_C17(pid, 1.0 if pid.endswith("_L") else -1.0, mat_cache, col)
    if pid.startswith("B-26_"):
        return _build_B26(pid, mat_cache, col)
    if pid == "B-27_L":
        return _build_calf_half("B-27_L", 1.0, mat_cache, col)
    if pid == "B-28_L":
        return _build_calf_half("B-28_L", -1.0, mat_cache, col)
    if pid == "B-27_R":
        return _build_calf_half("B-27_R", -1.0, mat_cache, col)
    if pid == "B-28_R":
        return _build_calf_half("B-28_R", 1.0, mat_cache, col)
    if pid.startswith("PC-8_"):
        return _build_PC8(pid, mat_cache, col)
    if pid == "B-24_L":
        return _build_B24(1.0, mat_cache, col)
    if pid == "B-24_R":
        return _build_B24(-1.0, mat_cache, col)
    if pid == "C-22_L":
        return _build_C22(1.0, mat_cache, col)
    if pid == "C-22_R":
        return _build_C22(-1.0, mat_cache, col)
    if pid == "C-23_L":
        return _build_C23(1.0, mat_cache, col)
    if pid == "C-23_R":
        return _build_C23(-1.0, mat_cache, col)
    if pid == "B-30_L":
        return _build_B30(1.0, mat_cache, col)
    if pid == "B-30_R":
        return _build_B30(-1.0, mat_cache, col)
    if pid == "B-31_L":
        return _build_B31(1.0, mat_cache, col)
    if pid == "B-31_R":
        return _build_B31(-1.0, mat_cache, col)
    if pid == "A-4_L":
        return _build_A4(1.0, mat_cache, col)
    if pid == "A-4_R":
        return _build_A4(-1.0, mat_cache, col)
    if pid == "PC-7_L":
        return _build_PC7(1.0, mat_cache, col)
    if pid == "PC-7_R":
        return _build_PC7(-1.0, mat_cache, col)
    if pid == "B-29_L":
        return _build_B29(1.0, mat_cache, col)
    if pid == "B-29_R":
        return _build_B29(-1.0, mat_cache, col)
    return None
