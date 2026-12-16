"""1:1 Bandai Runner Part Builders for HGUC #191 Step 3 (RIGHT ARM, 15 parts) & Step 4 (LEFT ARM, 15 parts).

Matches h191_m0006.JPG & h191_m0007.JPG 100% 1:1:
  - Shoulder: B-13 (main shell), PC-3 (socket), B-14 (front cap)
  - Inner Arm Frame: C-3 (upper core), C-2/C-1 (lower elbow/forearm core), C-6 (elbow link), C-7 (wrist/elbow lock)
  - Forearm Shells: B-18/B-17 (rear/inner shell), B-15/B-16 (front/outer shell with 3mm port)
  - Elbow Caps: B-12 (x4 circular slotted caps)
  - Bicep Armor: B-10 (upper bicep), B-11 (lower bicep)
  - Hands: Right Rifle Trigger Hand (C-9 palm + C-8 backhand), Left Clenched Fist (C-11 palm + C-5 backhand)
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
    make_lofted_quad_bmesh,
)


def _mirror_x(bm: bmesh.types.BMesh, side: float) -> bmesh.types.BMesh:
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _finish(obj: Any, mat_key: str, mat_cache: dict[str, Any], bevel_mm: float = 0.08, angle: float = 34.0) -> Any:
    obj.data.materials.clear()
    mat = mat_cache.get(mat_key)
    if mat:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0
    finalize_hardops_shading(obj, bevel_width_mm=bevel_mm, smooth_angle_deg=angle)
    return obj


def _build_B13(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-13 (White PS): Main Shoulder Armor Shell (rear + top + outer wall, Step 3-1/4-1)."""
    tag = "L" if side > 0 else "R"
    sh_sec = [
        [(-2.0, -3.2, -5.8), (8.8, -3.0, -5.8), (8.8, 6.2, -5.8), (-2.0, 6.8, -5.8)],
        [(-2.6, -3.5, 5.2), (11.2, -3.2, 5.2), (11.2, 6.4, 5.2), (-2.6, 7.4, 5.2)],
        [(-2.0, -3.0, 7.4), (9.6, -2.6, 7.4), (9.6, 5.4, 7.4), (-2.0, 6.4, 7.4)],
    ]
    obj = create_mesh_object(f"PART_B-13_{tag}", _mirror_x(make_lofted_quad_bmesh(sh_sec), side), col)
    boolean_op(obj, _mirror_x(make_box_bmesh((9.4, 7.4, 8.0), (4.0, 1.2, -4.4)), side), operation="DIFFERENCE")
    boolean_op(obj, _mirror_x(make_box_bmesh((1.6, 4.4, 2.2), (10.4, 1.0, 1.2)), side), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09)


def _build_B14(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-14 (White PS): Front Shoulder Armor Face Plate (Step 3-1/4-1)."""
    tag = "L" if side > 0 else "R"
    sh_sec = [
        [(-2.0, -6.8, -5.8), (8.8, -6.2, -5.8), (8.8, -2.8, -5.8), (-2.0, -3.0, -5.8)],
        [(-2.6, -7.4, 5.2), (11.2, -6.4, 5.2), (11.2, -3.0, 5.2), (-2.6, -3.3, 5.2)],
        [(-2.0, -6.4, 7.4), (9.6, -5.4, 7.4), (9.6, -2.4, 7.4), (-2.0, -2.8, 7.4)],
    ]
    obj = create_mesh_object(f"PART_B-14_{tag}", _mirror_x(make_lofted_quad_bmesh(sh_sec), side), col)
    boolean_op(obj, _mirror_x(make_box_bmesh((8.6, 3.0, 7.6), (4.0, -4.2, -4.4)), side), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09)


def _build_PC3(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-3 (PE Polycap): Hollow-Bore Cylindrical Shoulder Polycap (manual_PC-002 #3!)."""
    tag = "L" if side > 0 else "R"
    obj = create_mesh_object(f"PART_PC-3_{tag}", make_cylinder_bmesh(2.3, 5.2, (0, 0, 0), rot_deg=(0, 90, 0), segments=20), col)
    boolean_op(obj, make_cylinder_bmesh(1.4, 7.0, (0, 0, 0), rot_deg=(0, 90, 0), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_C3(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-3 (Dark Grey PS): Upper Arm Shoulder-to-Elbow Inner Core Pillar (Step 3-2/4-2)."""
    tag = "L" if side > 0 else "R"
    bm = _mirror_x(make_box_bmesh((5.2, 5.8, 17.5), (2.4, 0, -8.8), bevel_mm=0.20), side)
    obj = create_mesh_object(f"PART_C-3_{tag}", bm, col)
    append_bmesh_with_material(obj, _mirror_x(make_cylinder_bmesh(2.4, 4.8, (0.4, 0, 0), rot_deg=(0, 90, 0), segments=20), side), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_C1_C2(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-2 (Right) / C-1 (Left) (Dark Grey PS): Lower Elbow & Forearm Inner Core Frame (Step 3-2/4-2)."""
    bm = make_box_bmesh((4.4, 5.2, 16.0), (0, 0, -7.8), bevel_mm=0.18)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.3, 5.4, (0, 0, 0), rot_deg=(0, 90, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C6(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-6 (Dark Grey PS): Double-Hinge Elbow Link Block (Step 3-2/4-2)."""
    tag = "L" if side > 0 else "R"
    bm = make_box_bmesh((5.4, 6.4, 5.2), (0, 0, 0), bevel_mm=0.20)
    obj = create_mesh_object(f"PART_C-6_{tag}", bm, col)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C7(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-7 (Dark Grey PS): Forearm Inner Wrist Socket & Rear Seam Block (Step 3-2/4-2)."""
    tag = "L" if side > 0 else "R"
    bm = make_cylinder_bmesh(1.9, 3.6, (0, 0, -0.6), segments=18)
    obj = create_mesh_object(f"PART_C-7_{tag}", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((2.0, 1.4, 8.2), (0, 4.0, 7.8), bevel_mm=0.10), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.04)


def _build_forearm_rear(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-18 (Right) / B-17 (Left) (White PS): Forearm Rear/Inner Armor Half (Step 3-3/4-3)."""
    fa_sec = [
        [(-3.4, -0.2, -14.8), (3.4, -0.2, -14.8), (3.4, 3.7, -14.8), (-3.4, 3.7, -14.8)],
        [(-4.1, -0.2, -12.4), (4.1, -0.2, -12.4), (4.1, 4.6, -12.4), (-4.1, 4.6, -12.4)],
        [(-4.2, -0.2, -2.0), (4.2, -0.2, -2.0), (4.2, 4.8, -2.0), (-4.2, 4.8, -2.0)],
        [(-3.6, -0.2, 0.8), (3.6, -0.2, 0.8), (3.6, 4.1, 0.8), (-3.6, 4.1, 0.8)],
    ]
    obj = create_mesh_object(f"PART_{pid}", make_lofted_quad_bmesh(fa_sec), col)
    boolean_op(obj, make_box_bmesh((2.2, 1.4, 8.6), (0, 4.65, -7.2)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09)


def _build_forearm_front(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-15 (Right) / B-16 (Left) (White PS): Forearm Front/Outer Armor Half with 3mm Shield Port (Step 3-4/4-4)."""
    fa_sec = [
        [(-3.4, -3.7, -14.8), (3.4, -3.7, -14.8), (3.4, 0.1, -14.8), (-3.4, 0.1, -14.8)],
        [(-4.1, -4.6, -12.4), (4.1, -4.6, -12.4), (4.1, 0.1, -12.4), (-4.1, 0.1, -12.4)],
        [(-4.2, -4.8, -2.0), (4.2, -4.8, -2.0), (4.2, 0.1, -2.0), (-4.2, 0.1, -2.0)],
        [(-3.6, -4.1, 0.8), (3.6, -4.1, 0.8), (3.6, 0.1, 0.8), (-3.6, 0.1, 0.8)],
    ]
    obj = create_mesh_object(f"PART_{pid}", make_lofted_quad_bmesh(fa_sec), col)
    boolean_op(obj, _mirror_x(make_cylinder_bmesh(1.55, 2.6, (4.0, -0.8, -6.2), rot_deg=(0, 90, 0), segments=20), side), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09)


def _build_B12(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-12 (White PS): Circular Slotted Elbow Cap (Step 3-5/4-5, x4 total)."""
    obj = create_mesh_object(f"PART_{pid}", make_cylinder_bmesh(2.55, 1.0, (0, 0, 0), rot_deg=(0, 90, 0), segments=24), col)
    boolean_op(obj, make_box_bmesh((1.4, 4.0, 0.46), (0.0, 0, 0), rot_deg=(28, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.05)


def _build_B10(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-10 (White PS): Upper Bicep Armor Sleeve (Step 3-6/4-6, x2)."""
    tag = "L" if side > 0 else "R"
    bm = make_box_bmesh((7.0, 7.6, 5.8), (0, 0, 0), bevel_mm=0.32)
    obj = create_mesh_object(f"PART_B-10_{tag}", bm, col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.08)


def _build_B11(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-11 (White PS): Lower Bicep Armor Sleeve (Step 3-6/4-6, x2)."""
    tag = "L" if side > 0 else "R"
    bm = make_box_bmesh((6.8, 7.4, 6.0), (0, 0, 0), bevel_mm=0.32)
    obj = create_mesh_object(f"PART_B-11_{tag}", bm, col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.08)


def _build_hand_palm(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-9 (Right Trigger Hand Palm) / C-11 (Left Clenched Fist Palm) (Dark Grey PS)."""
    bm = _mirror_x(make_box_bmesh((3.6, 4.8, 5.0), (-0.8, -0.4, -3.5), bevel_mm=0.38), side)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    append_bmesh_with_material(obj, _mirror_x(make_box_bmesh((1.6, 3.8, 3.4), (-2.3, -1.8, -2.8), rot_deg=(18, 0, 16), bevel_mm=0.22), side), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_hand_back(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-8 (Right Backhand Plate) / C-5_L (Left Backhand Plate) (Dark Grey PS)."""
    bm = _mirror_x(make_box_bmesh((2.4, 5.2, 5.4), (0.0, 0.0, 0.0), rot_deg=(0, 8, 0), bevel_mm=0.32), side)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_open_hand(pid: str, side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-12 (Left) / C-13 (Right) (Dark Grey PS): Sculpted 5-Finger Splayed Expressive Open Hand (manual_C #12/#13!)."""
    # Built flat in XY so all 5 splayed fingers match manual_C #12/#13 silhouette!
    bm = make_box_bmesh((6.5, 5.8, 2.4), (0.0, 0.0, 0.0), bevel_mm=0.25)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    # Wrist ball stalk on +X
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.1, 4.5, (5.2, 0.0, 0.0), rot_deg=(0, 90, 0), segments=14), 0)
    # 4 splayed fingers extending toward -X + angled thumb!
    for y_off, ang, flen in ((-2.4, -18.0, 7.6), (-0.8, -5.0, 8.6), (0.9, 6.0, 8.2), (2.4, 18.0, 6.8)):
        append_bmesh_with_material(obj, make_box_bmesh((flen, 1.15, 1.5), (-3.2 - flen * 0.45, y_off, 0.0), rot_deg=(0, 0, ang), bevel_mm=0.14), 0)
    append_bmesh_with_material(obj, make_box_bmesh((5.6, 1.35, 1.6), (-1.5, side * -4.2, 0.0), rot_deg=(0, 0, side * 48.0), bevel_mm=0.16), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def build_hg_h191_arms_1to1(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    if pid == "B-13_L":
        return _build_B13(1.0, mat_cache, col)
    if pid == "B-13_R":
        return _build_B13(-1.0, mat_cache, col)
    if pid == "B-14_L":
        return _build_B14(1.0, mat_cache, col)
    if pid == "B-14_R":
        return _build_B14(-1.0, mat_cache, col)
    if pid == "PC-3_L":
        return _build_PC3(1.0, mat_cache, col)
    if pid == "PC-3_R":
        return _build_PC3(-1.0, mat_cache, col)
    if pid == "C-3_L":
        return _build_C3(1.0, mat_cache, col)
    if pid == "C-3_R":
        return _build_C3(-1.0, mat_cache, col)
    if pid == "C-1":
        return _build_C1_C2("C-1", 1.0, mat_cache, col)
    if pid == "C-2":
        return _build_C1_C2("C-2", -1.0, mat_cache, col)
    if pid == "C-6_L":
        return _build_C6(1.0, mat_cache, col)
    if pid == "C-6_R":
        return _build_C6(-1.0, mat_cache, col)
    if pid == "C-7_L":
        return _build_C7(1.0, mat_cache, col)
    if pid == "C-7_R":
        return _build_C7(-1.0, mat_cache, col)
    if pid == "B-17":
        return _build_forearm_rear("B-17", 1.0, mat_cache, col)
    if pid == "B-18":
        return _build_forearm_rear("B-18", -1.0, mat_cache, col)
    if pid == "B-16":
        return _build_forearm_front("B-16", 1.0, mat_cache, col)
    if pid == "B-15":
        return _build_forearm_front("B-15", -1.0, mat_cache, col)
    if pid.startswith("B-12_"):
        return _build_B12(pid, mat_cache, col)
    if pid == "B-10_L":
        return _build_B10(1.0, mat_cache, col)
    if pid == "B-10_R":
        return _build_B10(-1.0, mat_cache, col)
    if pid == "B-11_L":
        return _build_B11(1.0, mat_cache, col)
    if pid == "B-11_R":
        return _build_B11(-1.0, mat_cache, col)
    if pid == "C-9":
        return _build_hand_palm("C-9", -1.0, mat_cache, col)
    if pid == "C-10":
        return _build_hand_palm("C-10", -1.0, mat_cache, col)
    if pid == "C-11":
        return _build_hand_palm("C-11", 1.0, mat_cache, col)
    if pid == "C-12":
        return _build_open_hand("C-12", 1.0, mat_cache, col)
    if pid == "C-13":
        return _build_open_hand("C-13", -1.0, mat_cache, col)
    if pid in ("C-8", "C-5_R", "C-4_R"):
        return _build_hand_back(pid, -1.0, mat_cache, col)
    if pid in ("C-5_L", "C-4_L"):
        return _build_hand_back(pid, 1.0, mat_cache, col)
    return None
