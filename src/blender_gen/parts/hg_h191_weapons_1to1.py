"""1:1 Bandai Runner Part Builders for HGUC #191 Step 10 WEAPONS & Optional Armaments:
  - Beam Rifle (6 parts): C-33, C-34, C-37, C-38, C-39, A-17
  - Gundam Shield (5 parts): B-7 (white frame + rear ribs), A-15 (red plate w/ clean tapered star cutout), A-16 (yellow cross), C-20 (compact mount), C-21 (grip)
  - Hyper Bazooka (6 parts + waist latch): C-25, C-26, C-27, C-28, C-29, C-30, B-3
  - Beam Saber Blades (2 parts on Runner SB-13): SB-13_1, SB-13_2
"""

from __future__ import annotations

from typing import Any

import bmesh
from mathutils import Vector

from src.blender_gen.hard_surface import (
    append_bmesh_with_material,
    boolean_op,
    create_mesh_object,
    finalize_hardops_shading,
    make_box_bmesh,
    make_cylinder_bmesh,
    make_lofted_quad_bmesh,
)


def _finish(obj: Any, mat_key: str, mat_cache: dict[str, Any], bevel_mm: float = 0.06, angle: float = 34.0) -> Any:
    obj.data.materials.clear()
    mat = mat_cache.get(mat_key)
    if mat:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0
    finalize_hardops_shading(obj, bevel_width_mm=bevel_mm, smooth_angle_deg=angle)
    return obj


def _make_extruded_yz_polygon(pts_yz: list[tuple[float, float]], x0: float, x1: float) -> bmesh.types.BMesh:
    """Create a clean manifold prism in YZ extruded from x0 to x1 (zero self-intersection for EXACT booleans!)."""
    bm = bmesh.new()
    v_front = [bm.verts.new(Vector((x0, y, z))) for y, z in pts_yz]
    v_back = [bm.verts.new(Vector((x1, y, z))) for y, z in pts_yz]
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_back[i], v_back[j], v_front[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ===========================================================================
# BEAM RIFLE (6 Separate Real Parts: C-33, C-34, C-37, C-38, C-39, A-17)
# ===========================================================================

def _build_C33(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-33 (Dark Grey PS): Beam Rifle Right Receiver Half, Trigger Grip & Barrel Core."""
    bm = make_box_bmesh((2.0, 22.0, 6.2), (-0.95, -7.5, 4.6), bevel_mm=0.22)
    obj = create_mesh_object("PART_C-33", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.0, 5.6, (0, 6.0, 5.0), rot_deg=(90, 0, 0), segments=20, radius_top=1.5), 0)
    append_bmesh_with_material(obj, make_box_bmesh((2.0, 3.0, 7.4), (0, 0.2, -0.4), rot_deg=(-14, 0, 0), bevel_mm=0.14), 0)
    append_bmesh_with_material(obj, make_box_bmesh((2.2, 9.2, 4.8), (-1.05, -22.8, 4.2), bevel_mm=0.20), 0)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.35, 20.5, (0, -36.5, 4.2), rot_deg=(90, 0, 0), segments=22), 0)
    return _finish(obj, "ps_dark_grey", mat_cache)


def _build_C34(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-34 (Dark Grey PS): Beam Rifle Left Receiver & Barrel Half (manual_C #34!)."""
    bm = make_box_bmesh((2.0, 22.0, 6.2), (0.95, -7.5, 4.6), bevel_mm=0.22)
    obj = create_mesh_object("PART_C-34", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((2.2, 9.2, 4.8), (1.05, -22.8, 4.2), bevel_mm=0.20), 0)
    append_bmesh_with_material(obj, make_box_bmesh((3.2, 16.0, 2.0), (0, -8.0, 1.2), bevel_mm=0.16), 0)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.30, 20.0, (0.35, -36.0, 4.2), rot_deg=(90, 0, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache)


def _build_C37(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-37 (Dark Grey PS): Beam Rifle Swivel Forward Foregrip."""
    bm = make_box_bmesh((1.7, 2.1, 8.8), (0, 0, -4.0), rot_deg=(24, 0, 0), bevel_mm=0.14)
    obj = create_mesh_object("PART_C-37", bm, col)
    return _finish(obj, "ps_dark_grey", mat_cache)


def _build_C38(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-38 (Dark Grey PS): Beam Rifle Tapered Barrel Muzzle / Flash Hider."""
    obj = create_mesh_object("PART_C-38", make_cylinder_bmesh(1.85, 7.6, (0, -3.6, 0), rot_deg=(90, 0, 0), segments=22, radius_top=1.25), col)
    boolean_op(obj, make_cylinder_bmesh(0.95, 2.8, (0, -6.9, 0), rot_deg=(90, 0, 0), segments=18), operation="DIFFERENCE")
    return _finish(obj, "ps_dark_grey", mat_cache)


def _build_C39(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-39 (Dark Grey PS): Beam Rifle Targeting Scope Arm & Ring Housing."""
    bm = make_box_bmesh((1.6, 1.6, 3.8), (0.6, 0.0, 1.6), rot_deg=(0, 20, 0))
    obj = create_mesh_object("PART_C-39", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.25, 2.1, (1.3, 0.0, 3.8), rot_deg=(90, 0, 0), segments=24), 0)
    return _finish(obj, "ps_dark_grey", mat_cache)


def _build_A17(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-17 (Yellow PS): Beam Rifle Circular Yellow Targeting Scope Lens (Runner A!)."""
    bm = make_cylinder_bmesh(1.78, 0.9, (0, 0, 0), rot_deg=(90, 0, 0), segments=24)
    obj = create_mesh_object("PART_A-17", bm, col)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.04)


# ===========================================================================
# GUNDAM SHIELD (5 Separate Real Parts: B-7, A-15, A-16, C-20, C-21!)
# ===========================================================================

def _build_B7(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-7 (White PS): Gundam Shield White Hexagonal Outer Frame + Rear Molded Ribs (Runner B!)."""
    white_sec = [
        [(1.8, -8.5, -40.0), (1.8, 8.5, -40.0), (1.8, 12.2, 0.0), (1.8, 8.8, 24.0), (1.8, -8.8, 24.0), (1.8, -12.2, 0.0)],
        [(0.0, -7.8, -39.2), (0.0, 7.8, -39.2), (0.0, 11.4, 0.0), (0.0, 8.0, 23.2), (0.0, -8.0, 23.2), (0.0, -11.4, 0.0)],
    ]
    obj = create_mesh_object("PART_B-7", make_lofted_quad_bmesh(white_sec), col)
    boolean_op(obj, make_box_bmesh((8.0, 8.6, 2.6), (1.0, 0.0, 17.2)), operation="DIFFERENCE")
    # Authentic rear molded structural rib tracks (h191_r02.jpg #7!)
    append_bmesh_with_material(obj, make_box_bmesh((0.8, 5.4, 48.0), (-0.4, 0.0, -9.0), bevel_mm=0.10), 0)
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.09, angle=32.0)


def _build_A15(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-15 (Red PS): Gundam Shield Red Front Plate with Clean Single Tapered 4-Point Star Cutout (Runner A #15!)."""
    red_sec = [
        [(2.2, -6.6, -37.8), (2.7, 0.0, -37.8), (2.2, 6.6, -37.8), (2.2, 9.8, 0.0), (2.2, 6.8, 21.6), (2.7, 0.0, 21.6), (2.2, -6.8, 21.6), (2.2, -9.8, 0.0)],
        [(0.0, -7.4, -38.6), (0.0, 0.0, -38.6), (0.0, 7.4, -38.6), (0.0, 10.6, 0.0), (0.0, 7.6, 22.4), (0.0, 0.0, 22.4), (0.0, -7.6, 22.4), (0.0, -10.6, 0.0)],
    ]
    obj = create_mesh_object("PART_A-15", make_lofted_quad_bmesh(red_sec), col)
    boolean_op(obj, make_box_bmesh((8.0, 8.6, 2.6), (1.2, 0.0, 17.2)), operation="DIFFERENCE")
    # Single clean 10-vertex tapered 4-point star + open bottom slit matching manual_A #15 & h191_r01.jpg!
    star_slit_yz = [
        (0.0, 0.5),         # top point of star
        (1.6, -12.4),       # upper-right inner notch
        (7.8, -14.0),       # right point of star
        (1.6, -15.6),       # lower-right inner notch
        (0.85, -39.5),      # bottom-right open edge
        (-0.85, -39.5),     # bottom-left open edge
        (-1.6, -15.6),      # lower-left inner notch
        (-7.8, -14.0),      # left point of star
        (-1.6, -12.4),      # upper-left inner notch
    ]
    boolean_op(obj, _make_extruded_yz_polygon(star_slit_yz, -1.5, 4.5), operation="DIFFERENCE")
    return _finish(obj, "ps_red", mat_cache, bevel_mm=0.06, angle=32.0)


def _build_A16(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-16 (Yellow PS): Gundam Shield 4-Point Federation Cross Star Emblem (Runner A #16!)."""
    v_cross = [
        [(1.4, 0.0, -15.5), (1.4, 1.5, 0.0), (1.4, 0.0, 15.5), (1.4, -1.5, 0.0)],
        [(0.0, 0.0, -16.2), (0.0, 2.2, 0.0), (0.0, 0.0, 16.2), (0.0, -2.2, 0.0)],
    ]
    h_cross = [
        [(1.4, -8.2, 0.0), (1.4, 0.0, 1.4), (1.4, 8.2, 0.0), (1.4, 0.0, -1.4)],
        [(0.0, -8.8, 0.0), (0.0, 0.0, 2.0), (0.0, 8.8, 0.0), (0.0, 0.0, -2.0)],
    ]
    obj = create_mesh_object("PART_A-16", make_lofted_quad_bmesh(v_cross), col)
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(h_cross), 0)
    return _finish(obj, "ps_yellow", mat_cache, bevel_mm=0.05, angle=30.0)


def _build_C20(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-20 (Dark Grey PS): Authentic Compact Forearm Shield Mount Adapter (7.5 x 22mm matching manual_C #20!)."""
    bm = make_box_bmesh((2.6, 6.2, 20.5), (-1.3, 0.0, 0.0), bevel_mm=0.22)
    obj = create_mesh_object("PART_C-20", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.5, 2.6, (-1.8, 0.0, 6.5), rot_deg=(0, 90, 0), segments=20), 0)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.45, 3.4, (-3.2, 0.0, 0.0), rot_deg=(0, 90, 0), segments=18), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.06)


def _build_C21(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-21 (Dark Grey PS): Gundam Shield Folding Grip Handle (Runner C #21!)."""
    bm = make_box_bmesh((1.8, 9.6, 1.8), (-1.2, 0.0, 0.0), bevel_mm=0.14)
    obj = create_mesh_object("PART_C-21", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((1.5, 1.5, 5.0), (-0.6, 4.0, 2.2), bevel_mm=0.10), 0)
    append_bmesh_with_material(obj, make_box_bmesh((1.5, 1.5, 5.0), (-0.6, -4.0, 2.2), bevel_mm=0.10), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


# ===========================================================================
# HYPER BAZOOKA (6 Parts on Runner C: C-25..C-30) + B-3 Waist Latch + SB-13 Blades
# ===========================================================================

def _build_bazooka_half(pid: str, side_sign: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """C-26 / C-27 (Dark Grey PS): Iconic RX-78-2 Hyper Bazooka Barrel & Ribbed Rear Breech (84mm long!)."""
    # Built horizontally along X (-42..+42), height along Y (-10..+14) so it lies flat on Runner C #26/#27!
    bm = make_cylinder_bmesh(3.4, 54.0, (-12.0, 0.0, 0.0), rot_deg=(0, 90, 0), segments=22, radius_top=3.0)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    # Tapered front barrel ring & upper sight fin
    append_bmesh_with_material(obj, make_box_bmesh((12.0, 5.2, 2.8), (6.0, 4.4, 0.0), rot_deg=(0, 0, -18), bevel_mm=0.18), 0)
    # Iconic large flared trapezoidal rear shoulder breech block (manual_C #26/#27 right end!)
    breech_sec = [
        [(14.0, -4.0, -2.2), (37.0, -4.0, -2.2), (34.5, 11.2, -2.2), (24.0, 11.2, -2.2)],
        [(14.0, -4.0, 2.2), (37.0, -4.0, 2.2), (34.5, 11.2, 2.2), (24.0, 11.2, 2.2)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(breech_sec), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.08)


def _build_C25(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-25 (Dark Grey PS): Hyper Bazooka Folding Grip & Trigger Guard (Runner C #25!)."""
    bm = make_box_bmesh((16.0, 3.6, 2.6), (0.0, 0.0, 0.0), bevel_mm=0.15)
    obj = create_mesh_object("PART_C-25", bm, col)
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 12.5, 2.6), (-6.2, 6.2, 0.0), rot_deg=(0, 0, 24), bevel_mm=0.15), 0)
    append_bmesh_with_material(obj, make_box_bmesh((6.5, 8.0, 2.6), (4.8, 3.6, 0.0), bevel_mm=0.15), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C28(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-28 (Dark Grey PS): Hyper Bazooka Top Clip Latch (Runner C #28!)."""
    bm = make_box_bmesh((7.5, 11.5, 3.2), (0, 0, 0), bevel_mm=0.18)
    obj = create_mesh_object("PART_C-28", bm, col)
    boolean_op(obj, make_box_bmesh((4.0, 4.5, 5.0), (0, -2.2, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C29(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-29 (Dark Grey PS): Hyper Bazooka Rear Thruster Cap (Runner C #29!)."""
    bm = make_box_bmesh((5.4, 15.0, 4.0), (0, 0, 0), bevel_mm=0.20)
    obj = create_mesh_object("PART_C-29", bm, col)
    append_bmesh_with_material(obj, make_cylinder_bmesh(3.6, 5.0, (0, -6.5, 0), segments=20), 0)
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_C30(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-30 (Dark Grey PS): Hyper Bazooka Cylindrical Front Muzzle (Runner C #30!)."""
    obj = create_mesh_object("PART_C-30", make_cylinder_bmesh(4.2, 11.0, (0, 0, 0), segments=22), col)
    boolean_op(obj, make_cylinder_bmesh(3.1, 13.0, (0, 0, 0), segments=20), operation="DIFFERENCE")
    return _finish(obj, "ps_dark_grey", mat_cache, bevel_mm=0.05)


def _build_B3(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-3 (White PS): Rear Waist U-Shaped Bazooka Mount Latch (Runner B #3!)."""
    obj = create_mesh_object("PART_B-3", make_box_bmesh((8.6, 9.2, 3.4), (0, 0, 0), bevel_mm=0.18), col)
    boolean_op(obj, make_box_bmesh((5.0, 6.4, 5.0), (-2.2, 0, 0)), operation="DIFFERENCE")
    return _finish(obj, "ps_white", mat_cache, bevel_mm=0.05)


def _build_SB13(pid: str, mat_cache: dict[str, Any], col: Any) -> Any:
    """SB-13 (Clear Pink SB): Tapered Translucent Beam Saber Energy Blade (88mm long!)."""
    # Built horizontally along X (-44..+44) so it sits cleanly inside horizontal SB-13 runner!
    bm = make_cylinder_bmesh(1.55, 76.0, (4.0, 0.0, 0.0), rot_deg=(0, 90, 0), segments=18, radius_top=0.35)
    obj = create_mesh_object(f"PART_{pid}", bm, col)
    # Mounting tang on left end
    append_bmesh_with_material(obj, make_cylinder_bmesh(0.75, 11.0, (-38.5, 0.0, 0.0), rot_deg=(0, 90, 0), segments=14), 0)
    return _finish(obj, "clear_pink", mat_cache, bevel_mm=0.0, angle=45.0)


def build_hg_h191_weapons_1to1(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    dispatch = {
        "C-33": _build_C33,
        "C-34": _build_C34,
        "C-37": _build_C37,
        "C-38": _build_C38,
        "C-39": _build_C39,
        "A-17": _build_A17,
        "B-7": _build_B7,
        "A-15": _build_A15,
        "A-16": _build_A16,
        "C-20": _build_C20,
        "C-21": _build_C21,
        "C-25": _build_C25,
        "C-28": _build_C28,
        "C-29": _build_C29,
        "C-30": _build_C30,
        "B-3": _build_B3,
    }
    if pid in dispatch:
        return dispatch[pid](mat_cache, col)
    if pid in ("C-26", "C-27"):
        return _build_bazooka_half(pid, 1.0 if pid == "C-26" else -1.0, mat_cache, col)
    if pid.startswith("SB-13"):
        return _build_SB13(pid, mat_cache, col)
    return None
