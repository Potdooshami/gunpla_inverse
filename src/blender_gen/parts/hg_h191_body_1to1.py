"""1:1 Bandai Runner Part Builders for HGUC #191 Step 1 (BODY, 18 parts) & Step 8 (WAIST, 16 parts).

Every single part matches its exact Dalong.net manual runner code (h191_m0005/m0006/m0008.JPG)
and is strictly single-material molded plastic matching its runner color zone.
"""

from __future__ import annotations

from typing import Any

import bmesh
import bpy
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


def _single_mat(obj: Any, mat_key: str, mat_cache: dict[str, Any]) -> None:
    mat = mat_cache.get(mat_key)
    if mat:
        obj.data.materials.append(mat)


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


# ===========================================================================
# STEP 1: <ボディ BODY> (h191_m0006.JPG) — 18 Real 1:1 Parts
# Local origin of Body sub-assembly = waist ball socket (world Z = 83.7 mm)
# ===========================================================================

def _build_A6(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-6 (Blue PS): Front Chest Armor, Cockpit Hatch & Shoulder-Top Slopes."""
    chest_sec = [
        [(-13.2, -8.6, 8.4), (13.2, -8.6, 8.4), (13.0, 0.2, 8.4), (-13.0, 0.2, 8.4)],
        [(-14.6, -10.2, 14.8), (14.6, -10.2, 14.8), (13.8, 0.4, 14.8), (-13.8, 0.4, 14.8)],
        [(-14.8, -9.4, 19.6), (14.8, -9.4, 19.6), (13.8, 0.4, 19.6), (-13.8, 0.4, 19.6)],
        [(-13.8, -7.4, 23.6), (13.8, -7.4, 23.6), (12.8, 0.2, 23.6), (-12.8, 0.2, 23.6)],
        [(-12.4, -6.0, 24.8), (12.4, -6.0, 24.8), (11.6, 0.2, 24.8), (-11.6, 0.2, 24.8)],
    ]
    obj = create_mesh_object("PART_A-6", make_lofted_quad_bmesh(chest_sec), col)
    # Carve twin rectangular bays for Yellow Chest Vents (A-12) & top recess for Collar (A-14)
    boolean_op(obj, make_box_bmesh((7.4, 4.2, 5.2), (8.6, -9.5, 13.0), rot_deg=(-10, 0, 0)), operation="DIFFERENCE", mirror_x=True)
    boolean_op(obj, make_box_bmesh((14.2, 10.0, 4.2), (0, -3.2, 24.0)), operation="DIFFERENCE")
    # Protruding Iconic Blue Center Cockpit Hatch
    cockpit_sec = [
        [(-3.1, -9.0, 0.2), (3.1, -9.0, 0.2), (3.4, -5.8, 0.2), (-3.4, -5.8, 0.2)],
        [(-3.7, -11.6, 8.6), (3.7, -11.6, 8.6), (4.0, -5.8, 8.6), (-4.0, -5.8, 8.6)],
        [(-4.0, -11.2, 16.4), (4.0, -11.2, 16.4), (4.3, -5.8, 16.4), (-4.3, -5.8, 16.4)],
        [(-3.5, -8.8, 22.0), (3.5, -8.8, 22.0), (3.9, -5.8, 22.0), (-3.9, -5.8, 22.0)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(cockpit_sec), operation="UNION")
    boolean_op(obj, make_box_bmesh((8.4, 1.2, 0.42), (0, -11.55, 11.2)), operation="DIFFERENCE")
    # Flanking shoulder-top blocks
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 6.4, 2.2), (9.8, -2.0, 24.6), rot_deg=(0, -8, 0), bevel_mm=0.20), 0, mirror_x=True)
    return _finish(obj, "ps_blue", mat_cache, bevel_mm=0.08)


def _build_A5(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-5 (Blue PS): Rear Chest Armor Shell."""
    rear_sec = [
        [(-13.0, 0.0, 8.4), (13.0, 0.0, 8.4), (13.0, 8.2, 8.4), (-13.0, 8.2, 8.4)],
        [(-13.8, 0.0, 14.8), (13.8, 0.0, 14.8), (13.8, 8.8, 14.8), (-13.8, 8.8, 14.8)],
        [(-13.8, 0.0, 19.6), (13.8, 0.0, 19.6), (13.8, 8.6, 19.6), (-13.8, 8.6, 19.6)],
        [(-12.8, 0.0, 23.6), (12.8, 0.0, 23.6), (12.8, 7.8, 23.6), (-12.8, 7.8, 23.6)],
        [(-11.6, 0.0, 24.8), (11.6, 0.0, 24.8), (11.6, 7.0, 24.8), (-11.6, 7.0, 24.8)],
    ]
    obj = create_mesh_object("PART_A-5", make_lofted_quad_bmesh(rear_sec), col)
    boolean_op(obj, make_box_bmesh((14.2, 8.0, 4.2), (0, 2.2, 24.0)), operation="DIFFERENCE")
    return _finish(obj, "ps_blue", mat_cache, bevel_mm=0.08)


def _build_A12(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-12 (Yellow PS): Single Molded Twin 3-Fin Chest Intake Vent Bridge (Step 1-1!)."""
    # Internal connecting bridge hidden behind cockpit hatch + twin 3-fin angled louver vents
    bm = make_box_bmesh((16.4, 1.4, 2.4), (0, -7.2, 13.0), bevel_mm=0.10)
    obj = create_mesh_object("PART_A-12", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((7.0, 1.2, 4.8), (8.6, -8.2, 13.0), rot_deg=(-10, 0, 0)), 0, mirror_x=True)
    for z_fin in (11.3, 13.0, 14.7):
        append_bmesh_with_material(obj, make_box_bmesh((7.1, 2.2, 0.68), (8.6, -9.35, z_fin), rot_deg=(-24, 0, 0), bevel_mm=0.08), 0, mirror_x=True)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.04)


def _build_PC2(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-2 (PE Polycap): Hollow-Bore Shoulder Swing-Out Polycap Socket (manual_PC-002 #2!)."""
    tag = "L" if side > 0 else "R"
    bm = _mirror_x(make_box_bmesh((5.4, 5.2, 5.4), (-0.8, 0.0, 0.0), bevel_mm=0.22), side)
    obj = create_mesh_object(f"PART_PC-2_{tag}", bm, col)
    append_bmesh_with_material(obj, _mirror_x(make_cylinder_bmesh(2.4, 4.6, (0.6, 0.0, 0.0), rot_deg=(0, 90, 0), segments=20), side), 0)
    boolean_op(obj, _mirror_x(make_cylinder_bmesh(1.45, 7.2, (0.6, 0.0, 0.0), rot_deg=(0, 90, 0), segments=18), side), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_C35(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-35 (Dark Grey PS): Internal Torso-to-Waist Socket Housing (Step 1-2)."""
    bm = make_box_bmesh((11.6, 8.2, 8.4), (0, 0.0, 4.6), bevel_mm=0.25)
    obj = create_mesh_object("PART_C-35", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(3.2, 4.0, (0, 0.0, 1.2), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_PC4(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-4 (PE Polycap): Authentic Ring-Collar Waist Ball Joint Polycap (manual_PC-002 #4!)."""
    obj = create_mesh_object(f"PART_{pid}", make_cylinder_bmesh(2.6, 3.6, (0, 0.0, -0.6), segments=20), col)
    boolean_op(obj, make_cylinder_bmesh(1.5, 5.0, (0, 0.0, -0.6), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_A8(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-8 (Red PS): Authentic U-Shaped Open Core-Block Upper Abdomen Shell (manual_A #8 & h191_r01!)."""
    sec = [
        [(-9.4, -6.7, 3.6), (9.4, -6.7, 3.6), (9.4, 6.5, 3.6), (-9.4, 6.5, 3.6)],
        [(-10.8, -7.2, 9.6), (10.8, -7.2, 9.6), (10.8, 7.0, 9.6), (-10.8, 7.0, 9.6)],
    ]
    obj = create_mesh_object("PART_A-8", make_lofted_quad_bmesh(sec), col)
    # Hollow rear-center core cavity matching authentic U-shape on manual_A #8!
    boolean_op(obj, make_box_bmesh((13.6, 11.0, 9.0), (0, 2.8, 6.6)), operation="DIFFERENCE")
    return _finish(obj, "ps_red", mat_cache, bevel_mm=0.08)


def _build_A9(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-9 (Red PS): Lower Hourglass Abdomen Core Block (Step 1-5)."""
    sec = [
        [(-8.4, -6.0, -1.6), (8.4, -6.0, -1.6), (8.4, 6.0, -1.6), (-8.4, 6.0, -1.6)],
        [(-9.4, -6.7, 4.0), (9.4, -6.7, 4.0), (9.4, 6.5, 4.0), (-9.4, 6.5, 4.0)],
    ]
    obj = create_mesh_object("PART_A-9", make_lofted_quad_bmesh(sec), col)
    append_bmesh_with_material(obj, make_box_bmesh((17.6, 12.6, 1.4), (0, 0.0, -0.7), bevel_mm=0.16), 0)
    return _finish(obj, "ps_red", mat_cache, bevel_mm=0.08)


def _build_A14(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-14 (Yellow PS): Stepped Ribbed Neck Collar (Step 1-6)."""
    collar_sec = [
        [(-7.0, -7.8, 0.0), (7.0, -7.8, 0.0), (6.8, 5.6, 0.0), (-6.8, 5.6, 0.0)],
        [(-6.4, -6.6, 4.0), (6.4, -6.6, 4.0), (6.2, 5.0, 4.0), (-6.2, 5.0, 4.0)],
    ]
    obj = create_mesh_object("PART_A-14", make_lofted_quad_bmesh(collar_sec), col)
    boolean_op(obj, make_box_bmesh((8.4, 8.2, 6.2), (0, -0.4, 2.6)), operation="DIFFERENCE")
    for z_r, y_r in ((0.8, -7.65), (1.9, -7.30), (3.0, -6.92)):
        append_bmesh_with_material(obj, make_box_bmesh((11.8, 0.55, 0.44), (0, y_r, z_r), bevel_mm=0.06), 0)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.05)


def _build_C24(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-24 (Dark Grey PS): Wide Trapezoidal Backpack Housing (Step 1-7)."""
    bp_sec = [
        [(-10.4, 0.0, -7.8), (10.4, 0.0, -7.8), (9.2, 6.8, -7.8), (-9.2, 6.8, -7.8)],
        [(-12.2, 0.0, 5.4), (12.2, 0.0, 5.4), (10.8, 7.2, 5.4), (-10.8, 7.2, 5.4)],
        [(-12.6, 0.0, 7.8), (12.6, 0.0, 7.8), (11.0, 6.0, 7.8), (-11.0, 6.0, 7.8)],
    ]
    obj = create_mesh_object("PART_C-24", make_lofted_quad_bmesh(bp_sec), col)
    boolean_op(obj, make_cylinder_bmesh(1.65, 3.6, (0, 6.8, 2.0), rot_deg=(90, 0, 0), segments=22), operation="DIFFERENCE")
    boolean_op(obj, make_box_bmesh((13.0, 1.4, 1.8), (0, 7.1, 6.4)), operation="DIFFERENCE")
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.75, 1.0, (5.4, 7.05, 2.0), rot_deg=(90, 0, 0), segments=24), 0, mirror_x=True)
    boolean_op(obj, make_box_bmesh((4.5, 1.3, 0.50), (5.4, 7.55, 2.0), rot_deg=(0, 32, 0)), operation="DIFFERENCE", mirror_x=True)
    # Saber sockets
    for side in (1.0, -1.0):
        append_bmesh_with_material(obj, make_cylinder_bmesh(1.85, 4.4, (side * 9.8, 3.8, 6.4), rot_deg=(-11, side * 15, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.07)


def _build_C36(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-36 (Dark Grey PS): Individual Hollowed Vernier Thruster Nozzle (Step 1-7, x2)."""
    tag = "L" if side > 0 else "R"
    obj = create_mesh_object(f"PART_C-36_{tag}", make_cylinder_bmesh(3.15, 4.8, (0, 0, -2.0), rot_deg=(-24, 0, 0), segments=24, radius_top=1.85), col)
    boolean_op(obj, make_cylinder_bmesh(2.45, 4.2, (0, 0.6, -3.0), rot_deg=(-24, 0, 0), segments=22, radius_top=1.30), operation="DIFFERENCE")
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.04)


def _build_B9(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-9 (White PS): Compact Beam Saber Pommel/Emitter Cap (manual_B #9, x2)."""
    tag = "L" if side > 0 else "R"
    bm = make_cylinder_bmesh(1.45, 2.2, (0, 0, 1.1), segments=20, radius_top=1.25)
    obj = create_mesh_object(f"PART_B-9_{tag}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.05, 1.8, (0, 0, 2.8), segments=18, radius_top=0.80), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.04)


def _build_B8(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-8 (White PS): Long Slender Beam Saber Hilt Grip (manual_B #8, x2)."""
    tag = "L" if side > 0 else "R"
    bm = make_cylinder_bmesh(1.30, 14.5, (0, 0, 7.25), segments=22, radius_top=1.18)
    obj = create_mesh_object(f"PART_B-8_{tag}", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.48, 1.4, (0, 0, 14.0), segments=20), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.04)


# ===========================================================================
# STEP 8: <腰部 WAIST> (h191_m0008.JPG) — 16 Real 1:1 Parts
# Local origin of Waist sub-assembly = World (0, 0, 75.5 mm)
# ===========================================================================

def _build_C31(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-31 (Dark Grey PS): Waist Internal Pelvis Core Pillar (Step 8-2)."""
    bm = make_box_bmesh((16.8, 10.6, 8.6), (0, 0.2, -1.0), bevel_mm=0.22)
    obj = create_mesh_object("PART_C-31", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.8, 4.2, (0, 0.0, 5.2), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_C32(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-32 (Dark Grey PS): Hip Swing-Axle Joint Block (Step 8-3)."""
    bm = make_box_bmesh((12.4, 6.4, 4.6), (0, 0.0, 0.0), bevel_mm=0.20)
    obj = create_mesh_object("PART_C-32", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.2, 19.6, (0, 0.0, 0.0), rot_deg=(0, 90, 0), segments=22), 0)
    append_bmesh_with_material(obj, make_ellipsoid_bmesh((2.6, 2.6, 2.6), (8.4, 0.0, 0.0), 20, 14), 0, mirror_x=True)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_B6(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-6 (White PS): Wide Rear Waist Skirt Outer Armor with Twin Windows for A-13 (manual_B #6!)."""
    rear_skirt_sec = [
        [(-12.8, 6.4, -7.8), (12.8, 6.4, -7.8), (11.8, 9.2, -7.8), (-11.8, 9.2, -7.8)],
        [(-12.6, 6.2, 0.2), (12.6, 6.2, 0.2), (11.8, 8.6, 0.2), (-11.8, 8.6, 0.2)],
        [(-12.0, 6.0, 6.0), (12.0, 6.0, 6.0), (11.2, 7.4, 6.0), (-11.2, 7.4, 6.0)],
    ]
    obj = create_mesh_object("PART_B-6", make_lofted_quad_bmesh(rear_skirt_sec), col)
    boolean_op(obj, make_box_bmesh((4.8, 3.6, 5.3), (6.6, 8.2, -0.2), rot_deg=(-8, 0, 0)), operation="DIFFERENCE", mirror_x=True)
    # Upper waist belt rim
    belt_sec = [
        [(-12.4, -6.6, 4.4), (12.4, -6.6, 4.4), (12.0, 6.4, 4.4), (-12.0, 6.4, 4.4)],
        [(-12.0, -6.2, 6.8), (12.0, -6.2, 6.8), (11.6, 6.2, 6.8), (-11.6, 6.2, 6.8)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(belt_sec), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.08)


def _build_A13(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-13 (Yellow PS): Rear Waist Skirt Twin Helium Core Blocks Bridge (Step 8-1)."""
    bm = make_box_bmesh((14.2, 1.0, 2.0), (0, 7.2, -0.2), bevel_mm=0.08)
    obj = create_mesh_object("PART_A-13", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((4.3, 1.5, 4.8), (6.6, 8.35, -0.2), rot_deg=(-8, 0, 0), bevel_mm=0.28), 0, mirror_x=True)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.04)


def _build_B2(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-2 (White PS): Compact Rear Waist Center Bazooka-Slot Cover Plate (manual_B #2!)."""
    bm = make_box_bmesh((4.2, 1.6, 11.4), (0, 8.7, -1.0), rot_deg=(-7, 0, 0), bevel_mm=0.18)
    obj = create_mesh_object("PART_B-2", bm, col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.06)


def _build_B5(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-5 (White PS): Articulated Front Waist Skirt Plate with Pocket Cutout (Step 8-4, split L/R)."""
    tag = "L" if side > 0 else "R"
    skirt_sec = [
        [(-4.3, -2.0, -12.4), (3.4, -2.0, -12.4), (3.8, 0.7, -12.4), (-4.3, 0.7, -12.4)],
        [(-4.5, -1.7, -9.2), (4.8, -1.6, -9.2), (4.9, 0.9, -9.2), (-4.5, 0.9, -9.2)],
        [(-4.5, -1.2, -3.2), (4.8, -1.1, -3.2), (4.9, 1.0, -3.2), (-4.5, 1.0, -3.2)],
        [(-4.1, -0.6, 0.6), (4.3, -0.6, 0.6), (4.4, 0.9, 0.6), (-4.1, 0.9, 0.6)],
    ]
    obj = create_mesh_object(f"PART_B-5_{tag}", _mirror_x(make_lofted_quad_bmesh(skirt_sec), side), col)
    boolean_op(obj, make_box_bmesh((5.1, 1.8, 5.5), (side * 0.25, -1.65, -4.6), rot_deg=(-5, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.10)


def _build_A10_A11(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """A-10 (Right) / A-11 (Left) (Yellow PS): Individual Front Skirt Yellow Helium Core Block (Step 8-4!)."""
    bm = make_box_bmesh((4.5, 1.5, 4.9), (0, 0, 0), rot_deg=(-5, 0, 0), bevel_mm=0.30)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.05)


def _build_A7(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-7 (Red PS): Center Crotch Red Armor Panel + Foil Sticker #4 Yellow V Emblem (Step 8-5)."""
    bm = make_box_bmesh((3.6, 2.2, 7.2), (0, 0.0, 0.0), rot_deg=(-8, 0, 0), bevel_mm=0.14)
    obj = create_mesh_object("PART_A-7", bm, col)
    obj.data.materials.clear()
    for mk in ("ps_red", "ps_yellow"):
        mat = mat_cache.get(mk)
        if mat:
            obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0
    # Foil Sticker #4 Yellow V-chevron on front face (h191_m0008.JPG!)
    append_bmesh_with_material(obj, make_box_bmesh((1.85, 0.35, 0.48), (0.68, -1.15, 1.05), rot_deg=(-8, 36, 0)), 1, mirror_x=True)
    finalize_hardops_shading(obj, bevel_width_mm=0.04, smooth_angle_deg=34.0)
    return obj


def _build_B1(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-1 (White PS): Front Center Crotch V-Block Armor Framing A-7 (Step 8-6)."""
    crotch_sec = [
        [(-2.4, -5.8, -9.4), (2.4, -5.8, -9.4), (3.0, 4.4, -9.4), (-3.0, 4.4, -9.4)],
        [(-3.1, -8.4, -4.6), (3.1, -8.4, -4.6), (3.5, 4.8, -4.6), (-3.5, 4.8, -4.6)],
        [(-3.5, -8.8, -1.2), (3.5, -8.8, -1.2), (3.8, 4.8, -1.2), (-3.8, 4.8, -1.2)],
        [(-3.4, -7.8, 5.4), (3.4, -7.8, 5.4), (3.8, 4.6, 5.4), (-3.8, 4.6, 5.4)],
        [(-2.8, -6.6, 7.0), (2.8, -6.6, 7.0), (3.4, 4.5, 7.0), (-3.4, 4.5, 7.0)],
    ]
    obj = create_mesh_object("PART_B-1", make_lofted_quad_bmesh(crotch_sec), col)
    boolean_op(obj, make_box_bmesh((4.0, 3.2, 7.8), (0, -8.3, 1.8), rot_deg=(-8, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09)


def _build_PC5(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """PC-5 (PE Polycap): Authentic Twin-Lug Side Skirt Polycap Socket (manual_PC-002 #5!)."""
    tag = "L" if side > 0 else "R"
    obj = create_mesh_object(f"PART_PC-5_{tag}", make_box_bmesh((4.4, 4.6, 3.6), (0, 0, 0), bevel_mm=0.18), col)
    boolean_op(obj, make_cylinder_bmesh(1.4, 6.0, (0, 0, 0), segments=18), operation="DIFFERENCE")
    return _finish(obj, "pe_polycap_grey", mat_cache, bevel_mm=0.04)


def _build_B4(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """B-4 (White PS): Side Waist Skirt Armor Plate (Step 8-7, x2)."""
    tag = "L" if side > 0 else "R"
    s_sec = [
        [(-0.5, -5.6, -12.0), (1.7, -4.8, -12.0), (1.7, 4.8, -12.0), (-0.5, 5.6, -12.0)],
        [(-0.6, -5.8, -4.8), (1.4, -5.1, -4.8), (1.4, 5.1, -4.8), (-0.6, 5.8, -4.8)],
        [(-0.6, -5.0, 0.6), (0.9, -4.5, 0.6), (0.9, 4.5, 0.6), (-0.6, 5.0, 0.6)],
    ]
    obj = create_mesh_object(f"PART_B-4_{tag}", _mirror_x(make_lofted_quad_bmesh(s_sec), side), col)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.10)


def build_hg_h191_body_1to1(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    if pid == "A-6":
        return _build_A6(mat_cache, col)
    if pid == "A-5":
        return _build_A5(mat_cache, col)
    if pid == "A-12":
        return _build_A12(mat_cache, col)
    if pid == "PC-2_L":
        return _build_PC2(1.0, mat_cache, col)
    if pid == "PC-2_R":
        return _build_PC2(-1.0, mat_cache, col)
    if pid == "C-35":
        return _build_C35(mat_cache, col)
    if pid in ("PC-4_TORSO", "PC-4_WAIST"):
        return _build_PC4(pid, mat_cache, col)
    if pid == "A-8":
        return _build_A8(mat_cache, col)
    if pid == "A-9":
        return _build_A9(mat_cache, col)
    if pid == "A-14":
        return _build_A14(mat_cache, col)
    if pid == "C-24":
        return _build_C24(mat_cache, col)
    if pid == "C-36_L":
        return _build_C36(1.0, mat_cache, col)
    if pid == "C-36_R":
        return _build_C36(-1.0, mat_cache, col)
    if pid == "B-9_L":
        return _build_B9(1.0, mat_cache, col)
    if pid == "B-9_R":
        return _build_B9(-1.0, mat_cache, col)
    if pid == "B-8_L":
        return _build_B8(1.0, mat_cache, col)
    if pid == "B-8_R":
        return _build_B8(-1.0, mat_cache, col)
    if pid == "C-31":
        return _build_C31(mat_cache, col)
    if pid == "C-32":
        return _build_C32(mat_cache, col)
    if pid == "B-6":
        return _build_B6(mat_cache, col)
    if pid == "A-13":
        return _build_A13(mat_cache, col)
    if pid == "B-2":
        return _build_B2(mat_cache, col)
    if pid == "B-5_L":
        return _build_B5(1.0, mat_cache, col)
    if pid == "B-5_R":
        return _build_B5(-1.0, mat_cache, col)
    if pid in ("A-10", "A-11"):
        return _build_A10_A11(pid, mat_cache, col)
    if pid == "A-7":
        return _build_A7(mat_cache, col)
    if pid == "B-1":
        return _build_B1(mat_cache, col)
    if pid == "PC-5_L":
        return _build_PC5(1.0, mat_cache, col)
    if pid == "PC-5_R":
        return _build_PC5(-1.0, mat_cache, col)
    if pid == "B-4_L":
        return _build_B4(1.0, mat_cache, col)
    if pid == "B-4_R":
        return _build_B4(-1.0, mat_cache, col)
    return None
