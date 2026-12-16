"""Pure Blender Native Hard-Surface Builder for HGUC #191 RX-78-2 Revive Arms, Legs & Weapons.

Iteration 2 — Refined directly against 2D X-Ray projection overlays (h191_02.jpg, h191_03.jpg, h191_08.jpg):
  - Wider heroic flared Shoulder Armor with top chamfer, dark inner frame & recessed side accent
  - Sculpted 3-part Manipulator Hands with angled backhand plates & thumb
  - Exposed dark-grey double-joint mechanical knee backs (visible in h191_03.jpg!)
  - True bell-bottom Ankle Guard with front inverted-U arch cutout + wider heroic Gundam Boots
  - Correctly proportioned 56mm Beam Rifle with slender yellow scope & Shield with dark inner backing frame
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
    make_lofted_quad_bmesh,
)


def _assign_materials(obj: Any, mat_keys: list[str], mat_cache: dict[str, Any]) -> dict[str, int]:
    idx_map: dict[str, int] = {}
    for mk in mat_keys:
        if mk not in idx_map:
            idx_map[mk] = len(idx_map)
            mat = mat_cache.get(mk)
            if mat:
                obj.data.materials.append(mat)
    return idx_map


def _maybe_mirror_x(bm: bmesh.types.BMesh, side: float) -> bmesh.types.BMesh:
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# ARMS: Wide Flared Shoulder Armor + Upper Arm, Elbow + Forearm, Manipulator Hand
# ---------------------------------------------------------------------------

def _build_upper_arm(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Heroic Flared Shoulder Armor (B-13/14) + Upper Arm Sleeve (B-10/11) + Double-Hinge Elbow."""
    tag = "L" if side > 0 else "R"
    # Wider, taller sloped RX-78-2 Revive Shoulder Armor (built for +X left side)
    sh_sec = [
        [(-2.0, -6.8, -5.8), (8.8, -6.2, -5.8), (8.8, 6.2, -5.8), (-2.0, 6.8, -5.8)],
        [(-2.6, -7.4, 5.2), (11.2, -6.4, 5.2), (11.2, 6.4, 5.2), (-2.6, 7.4, 5.2)],
        [(-2.0, -6.4, 7.4), (9.6, -5.4, 7.4), (9.6, 5.4, 7.4), (-2.0, 6.4, 7.4)],
    ]
    sh_bm = _maybe_mirror_x(make_lofted_quad_bmesh(sh_sec), side)
    obj = create_mesh_object(f"PART_ARM_UPPER_{tag}", sh_bm, col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey", "ps_sensor_black"], mat_cache)

    # Hollow underside of shoulder armor + subtle front/rear chamfer recess
    sh_cut = _maybe_mirror_x(make_box_bmesh((9.6, 10.6, 8.2), (4.0, 0, -4.4)), side)
    boolean_op(obj, sh_cut, operation="DIFFERENCE")
    # Recessed dark outer-side shoulder detail vent slot (authentic Revive shoulder notch!)
    vent_cut = _maybe_mirror_x(make_box_bmesh((1.6, 4.6, 2.2), (10.4, 0, 1.2)), side)
    boolean_op(obj, vent_cut, operation="DIFFERENCE")
    append_bmesh_with_material(obj, _maybe_mirror_x(make_box_bmesh((0.8, 4.2, 1.8), (9.6, 0, 1.2)), side), m["ps_dark_grey"])

    # Dark-grey inner shoulder frame drum visible at armpit
    append_bmesh_with_material(obj, _maybe_mirror_x(make_box_bmesh((6.0, 6.8, 6.2), (2.4, 0, -1.2), bevel_mm=0.22), side), m["ps_dark_grey"])

    # White chamfered Upper Arm Bicep (B-10/11) with stepped lower cuff
    bicep = _maybe_mirror_x(make_box_bmesh((7.0, 7.6, 11.4), (2.4, 0, -9.2), bevel_mm=0.38), side)
    append_bmesh_with_material(obj, bicep, m["ps_white"])

    # Dark-grey Double-Hinge Elbow Frame + Larger Sharper White Circular Slotted Elbow Caps (B-12!)
    elbow_frame = _maybe_mirror_x(make_box_bmesh((5.4, 6.4, 7.6), (2.4, 0, -17.2), bevel_mm=0.22), side)
    append_bmesh_with_material(obj, elbow_frame, m["ps_dark_grey"])
    for dx in (-3.0, 3.0):
        cap = _maybe_mirror_x(make_cylinder_bmesh(2.55, 1.0, (2.4 + dx, 0, -17.5), rot_deg=(0, 90, 0), segments=24), side)
        append_bmesh_with_material(obj, cap, m["ps_white"])
        slot = _maybe_mirror_x(make_box_bmesh((0.9, 4.0, 0.46), (2.4 + dx * 1.12, 0, -17.5), rot_deg=(28, 0, 0)), side)
        boolean_op(obj, slot, operation="DIFFERENCE")

    finalize_hardops_shading(obj, bevel_width_mm=0.10, smooth_angle_deg=34.0)
    return obj


def _build_forearm(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Sculpted Forearm Armor (B-15/18) + Wrist Cuff + Multi-Faceted Manipulator Fist!"""
    tag = "L" if side > 0 else "R"
    fa_sec = [
        [(-3.4, -3.7, -14.8), (3.4, -3.7, -14.8), (3.4, 3.7, -14.8), (-3.4, 3.7, -14.8)],
        [(-4.1, -4.6, -12.4), (4.1, -4.6, -12.4), (4.1, 4.6, -12.4), (-4.1, 4.6, -12.4)],
        [(-4.2, -4.8, -2.0), (4.2, -4.8, -2.0), (4.2, 4.8, -2.0), (-4.2, 4.8, -2.0)],
        [(-3.6, -4.1, 0.8), (3.6, -4.1, 0.8), (3.6, 4.1, 0.8), (-3.6, 4.1, 0.8)],
    ]
    obj = create_mesh_object(f"PART_FOREARM_{tag}", make_lofted_quad_bmesh(fa_sec), col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey"], mat_cache)

    # Outer 3mm shield mount port on forearm (authentic h191_j_arm.jpg!)
    mount_hole = _maybe_mirror_x(make_cylinder_bmesh(1.55, 2.4, (4.0, 0.0, -6.2), rot_deg=(0, 90, 0), segments=20), side)
    boolean_op(obj, mount_hole, operation="DIFFERENCE")
    # Recessed forearm rear armor seam notch
    boolean_op(obj, make_box_bmesh((2.2, 1.2, 8.6), (0, 4.65, -7.2)), operation="DIFFERENCE")
    append_bmesh_with_material(obj, make_box_bmesh((1.8, 0.6, 8.2), (0, 4.25, -7.2)), m["ps_dark_grey"])

    # Dark-grey wrist joint + sculpted 3-part Gundam manipulator hand (backhand + curled fingers + thumb!)
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.9, 2.8, (0, 0, -15.6), segments=18), m["ps_dark_grey"])
    # Backhand armor plate (slightly angled outward!)
    append_bmesh_with_material(obj, _maybe_mirror_x(make_box_bmesh((2.4, 5.2, 5.4), (1.4, -0.1, -19.0), rot_deg=(0, 8, 0), bevel_mm=0.35), side), m["ps_dark_grey"])
    # Curled finger block
    append_bmesh_with_material(obj, _maybe_mirror_x(make_box_bmesh((3.6, 4.8, 5.0), (-0.8, -0.4, -19.5), bevel_mm=0.40), side), m["ps_dark_grey"])
    # Sculpted angled thumb
    append_bmesh_with_material(obj, _maybe_mirror_x(make_box_bmesh((1.6, 3.8, 3.4), (-2.3, -1.8, -18.8), rot_deg=(18, 0, 16), bevel_mm=0.25), side), m["ps_dark_grey"])

    finalize_hardops_shading(obj, bevel_width_mm=0.10, smooth_angle_deg=34.0)
    return obj


# ---------------------------------------------------------------------------
# LEGS: Thigh, Exposed-Frame Knee + Sculpted Calf/Shin + Flared Ankle Guard, Heroic Boots
# ---------------------------------------------------------------------------

def _build_thigh(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Sculpted Organic Tapered White Thigh Armor (B-27/28) + Exposed Dark Rear Knee Linkage!"""
    tag = "L" if side > 0 else "R"
    th_sec = [
        [(-4.4, -4.8, -20.8), (4.4, -4.8, -20.8), (4.4, 4.4, -20.8), (-4.4, 4.4, -20.8)],
        [(-5.2, -5.8, -11.5), (5.2, -5.8, -11.5), (5.2, 5.4, -11.5), (-5.2, 5.4, -11.5)],
        [(-5.4, -6.0, -1.5), (5.4, -6.0, -1.5), (5.4, 5.6, -1.5), (-5.4, 5.6, -1.5)],
        [(-4.6, -5.0, 1.8), (4.6, -5.0, 1.8), (4.6, 4.8, 1.8), (-4.6, 4.8, 1.8)],
    ]
    obj = create_mesh_object(f"PART_THIGH_{tag}", make_lofted_quad_bmesh(th_sec), col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey"], mat_cache)

    # Carve rear knee-bend relief notch so dark mechanical knee frame peeks out behind (h191_03.jpg!)
    boolean_op(obj, make_box_bmesh((6.4, 4.2, 6.2), (0, 4.4, -19.6)), operation="DIFFERENCE")

    # Prominent Dark-Grey Double-Hinge Knee Mechanism Frame & Rear Cylinders
    append_bmesh_with_material(obj, make_box_bmesh((6.2, 7.6, 7.2), (0, 0.8, -21.2), bevel_mm=0.25), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.4, 6.4, (0, 2.2, -20.0), rot_deg=(0, 90, 0), segments=20), m["ps_dark_grey"])
    finalize_hardops_shading(obj, bevel_width_mm=0.14, smooth_angle_deg=36.0)
    return obj


def _build_lower_leg(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Sculpted RX-78-2 Revive Lower Leg: Faceted Kneecap + Organic Calf + Front Shin Ridge +
    Bell-Bottom Ankle Guard with Front Inverted-U Arch Cutout!
    """
    tag = "L" if side > 0 else "R"
    # 6-point hexagonal cross-section loft giving a crisp Bandai front shin ridge & bulbous rear calf!
    leg_sec = [
        # Bottom ankle taper (Z = -33.5)
        [(-3.8, -4.4, -33.5), (0.0, -5.0, -33.5), (3.8, -4.4, -33.5), (4.2, 4.2, -33.5), (0.0, 4.6, -33.5), (-4.2, 4.2, -33.5)],
        # Slender lower shin (Z = -26.0)
        [(-3.7, -4.4, -26.0), (0.0, -5.2, -26.0), (3.7, -4.4, -26.0), (4.0, 4.8, -26.0), (0.0, 5.4, -26.0), (-4.0, 4.8, -26.0)],
        # Lower calf swell (Z = -17.5)
        [(-4.8, -5.2, -17.5), (0.0, -6.2, -17.5), (4.8, -5.2, -17.5), (5.2, 6.6, -17.5), (0.0, 7.4, -17.5), (-5.2, 6.6, -17.5)],
        # Iconic bulbous mid-calf curve (Z = -10.0)
        [(-5.6, -5.8, -10.0), (0.0, -6.8, -10.0), (5.6, -5.8, -10.0), (6.0, 8.2, -10.0), (0.0, 9.2, -10.0), (-6.0, 8.2, -10.0)],
        # Upper shin & knee base (Z = -2.8)
        [(-5.2, -6.0, -2.8), (0.0, -6.8, -2.8), (5.2, -6.0, -2.8), (5.0, 5.8, -2.8), (0.0, 6.4, -2.8), (-5.0, 5.8, -2.8)],
        # Knee rear mechanical clearance cutout (Z = +1.4)
        [(-4.6, -5.8, 1.4), (0.0, -6.4, 1.4), (4.6, -5.8, 1.4), (4.2, 2.2, 1.4), (0.0, 2.6, 1.4), (-4.2, 2.2, 1.4)],
    ]
    obj = create_mesh_object(f"PART_LOWER_LEG_{tag}", make_lofted_quad_bmesh(leg_sec), col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey", "ps_sensor_black"], mat_cache)

    # Dark mechanical rear knee recess backing (h191_03.jpg: iconic dark grey behind the knee!)
    append_bmesh_with_material(obj, make_box_bmesh((6.4, 4.4, 7.6), (0, 2.4, -0.8), bevel_mm=0.22), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.3, 6.8, (0, 2.4, -1.8), rot_deg=(0, 90, 0), segments=20), m["ps_dark_grey"])
    # Subtle rear calf dark panel groove (h191_03.jpg!)
    append_bmesh_with_material(obj, make_box_bmesh((2.0, 0.8, 6.2), (0, 8.6, -11.2), rot_deg=(12, 0, 0)), m["ps_dark_grey"])

    # Taller Faceted Shield-Shaped RX-78-2 Knee Armor Cap!
    knee_sec = [
        [(-2.7, -6.6, -4.6), (0.0, -7.4, -4.6), (2.7, -6.6, -4.6), (3.4, -3.6, -4.6), (-3.4, -3.6, -4.6)],
        [(-3.2, -7.6, 0.8), (0.0, -8.5, 0.8), (3.2, -7.6, 0.8), (3.8, -3.6, 0.8), (-3.8, -3.6, 0.8)],
        [(-2.5, -6.6, 5.8), (0.0, -7.3, 5.8), (2.5, -6.6, 5.8), (3.0, -3.8, 5.8), (-3.0, -3.8, 5.8)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(knee_sec), m["ps_white"])

    # Iconic White Circular Slotted Knee-Side Caps (B-12, both sides!)
    for dx in (-5.2, 5.2):
        cap = make_cylinder_bmesh(2.8, 1.15, (dx, -0.2, 0.2), rot_deg=(0, 90, 0), segments=24)
        append_bmesh_with_material(obj, cap, m["ps_white"])
        slot = make_box_bmesh((0.95, 4.3, 0.48), (dx * 1.10, -0.2, 0.2), rot_deg=(30, 0, 0))
        boolean_op(obj, slot, operation="DIFFERENCE")

    # Dark-grey inner ankle piston + True Flared Bell-Bottom Ankle Guard with Front Inverted-U Arch Cutout!
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.6, 6.2, (0, 0.0, -35.8), segments=20), m["ps_dark_grey"])
    ag_sec = [
        [(-5.6, -7.6, -41.4), (5.6, -7.6, -41.4), (5.8, 6.6, -41.4), (-5.8, 6.6, -41.4)],
        [(-4.6, -6.0, -34.0), (4.6, -6.0, -34.0), (4.8, 5.2, -34.0), (-4.8, 5.2, -34.0)],
    ]
    ag_obj = create_mesh_object("_tmp_ag", make_lofted_quad_bmesh(ag_sec), col)
    # Hollow interior + FRONT INVERTED-U ARCH CUTOUT exposing white instep armor!
    boolean_op(ag_obj, make_box_bmesh((8.6, 10.6, 9.2), (0, 0.2, -38.4)), operation="DIFFERENCE")
    boolean_op(ag_obj, make_box_bmesh((6.4, 5.2, 5.4), (0, -7.2, -40.2)), operation="DIFFERENCE")
    ag_bm = bmesh.new()
    ag_bm.from_mesh(ag_obj.data)
    bpy.data.objects.remove(ag_obj, do_unlink=True)
    append_bmesh_with_material(obj, ag_bm, m["ps_white"])
    # Ankle circular side caps
    for dx in (-5.3, 5.3):
        append_bmesh_with_material(obj, make_cylinder_bmesh(2.15, 0.9, (dx, 0.4, -37.8), rot_deg=(0, 90, 0), segments=22), m["ps_white"])

    finalize_hardops_shading(obj, bevel_width_mm=0.10, smooth_angle_deg=38.0)
    return obj


def _build_foot(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Heroic Sturdy RX-78-2 Revive Boots: Wide Red Sole + Angled Red Toe + Faceted White Upper Clog!

    Origin at Ankle Joint (world Z = 14.2 mm); bottom of red sole rests cleanly at local Z = -14.2 (= World Z = 0.0 mm!).
    """
    tag = "L" if side > 0 else "R"
    # Wide sturdy Red Gundam Sole (width 11.4mm, length 24.4mm — matches h191_02.jpg heroic stance!)
    sole_sec = [
        [(-5.2, -15.6, -14.2), (5.2, -15.6, -14.2), (5.7, -4.5, -14.2), (5.4, 8.6, -14.2), (-5.4, 8.6, -14.2), (-5.7, -4.5, -14.2)],
        [(-4.8, -15.0, -11.2), (4.8, -15.0, -11.2), (5.8, -4.0, -11.2), (5.6, 8.8, -11.2), (-5.6, 8.8, -11.2), (-5.8, -4.0, -11.2)],
        [(-4.1, -12.4, -8.8), (4.1, -12.4, -8.8), (5.2, -3.2, -8.8), (5.1, 8.0, -8.8), (-5.1, 8.0, -8.8), (-5.2, -3.2, -8.8)],
    ]
    obj = create_mesh_object(f"PART_FOOT_{tag}", make_lofted_quad_bmesh(sole_sec), col)
    m = _assign_materials(obj, ["ps_red", "ps_white", "ps_dark_grey"], mat_cache)

    # White Sculpted Upper Foot Clog sloping smoothly up to ankle with crisp center crease!
    upper_sec = [
        [(-4.3, -11.6, -9.2), (0.0, -12.4, -9.2), (4.3, -11.6, -9.2), (5.0, -2.8, -9.2), (4.9, 7.6, -9.2), (-4.9, 7.6, -9.2), (-5.0, -2.8, -9.2)],
        [(-3.8, -8.8, -5.6), (0.0, -9.6, -5.6), (3.8, -8.8, -5.6), (4.6, -1.8, -5.6), (4.6, 6.8, -5.6), (-4.6, 6.8, -5.6), (-4.6, -1.8, -5.6)],
        [(-3.2, -5.2, -3.4), (0.0, -5.8, -3.4), (3.2, -5.2, -3.4), (4.0, -0.4, -3.4), (4.0, 5.6, -3.4), (-4.0, 5.6, -3.4), (-4.0, -0.4, -3.4)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(upper_sec), m["ps_white"])
    # Dark-grey rear heel damper & ankle socket collar
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.4, 4.4, (0, 0.0, -2.0), segments=20), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 2.2, 3.6), (0, 7.6, -7.2), bevel_mm=0.2), m["ps_dark_grey"])

    finalize_hardops_shading(obj, bevel_width_mm=0.12, smooth_angle_deg=34.0)
    return obj


# ---------------------------------------------------------------------------
# WEAPONS: Sleek 56mm RX-78-2 Beam Rifle & Detailed Gundam Shield (Inner Backing!)
# ---------------------------------------------------------------------------

def _build_beam_rifle(mat_cache: dict[str, Any], col: Any) -> Any:
    """Iconic 56mm RX-78-2 Beam Rifle (C-33..39 + Sleek A-17 Yellow Scope) held in Right Hand!"""
    # Main chamfered dark-grey receiver body
    bm = make_box_bmesh((3.8, 22.0, 6.2), (0, -7.5, 4.6), bevel_mm=0.32)
    obj = create_mesh_object("PART_BEAM_RIFLE", bm, col)
    m = _assign_materials(obj, ["ps_dark_grey", "ps_yellow", "ps_sensor_black"], mat_cache)

    # Rear stock cap, energy condenser drum & lower receiver rail
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.0, 5.6, (0, 6.0, 5.0), rot_deg=(90, 0, 0), segments=20, radius_top=1.5), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_box_bmesh((3.2, 16.0, 2.0), (0, -8.0, 1.2), bevel_mm=0.18), m["ps_dark_grey"])
    # Trigger grip (at origin) + sleek angled forward foregrip
    append_bmesh_with_material(obj, make_box_bmesh((2.0, 3.0, 7.4), (0, 0.2, -0.4), rot_deg=(-14, 0, 0), bevel_mm=0.16), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_box_bmesh((1.6, 2.0, 8.6), (0, -21.0, -1.2), rot_deg=(24, 0, 0), bevel_mm=0.14), m["ps_dark_grey"])

    # Front stepped barrel shroud + long slender rifle barrel + hollowed tapered flash hider (total length ~57 mm!)
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 9.2, 4.8), (0, -22.8, 4.2), bevel_mm=0.26), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.35, 20.5, (0, -36.5, 4.2), rot_deg=(90, 0, 0), segments=22), m["ps_dark_grey"])
    # Hollow flash hider on isolated temp object so EXACT boolean never drops un-unioned sibling parts!
    fh_obj = create_mesh_object("_tmp_fh", make_cylinder_bmesh(1.85, 7.6, (0, -49.2, 4.2), rot_deg=(90, 0, 0), segments=22, radius_top=1.25), col)
    boolean_op(fh_obj, make_cylinder_bmesh(0.95, 2.8, (0, -52.5, 4.2), rot_deg=(90, 0, 0), segments=18), operation="DIFFERENCE")
    fh_bm = bmesh.new()
    fh_bm.from_mesh(fh_obj.data)
    bpy.data.objects.remove(fh_obj, do_unlink=True)
    append_bmesh_with_material(obj, fh_bm, m["ps_dark_grey"])
    # Dark inner muzzle bore core
    append_bmesh_with_material(obj, make_cylinder_bmesh(0.92, 0.8, (0, -51.4, 4.2), rot_deg=(90, 0, 0), segments=18), m["ps_sensor_black"])

    # Correctly Proportioned Sleek Circular Yellow Targeting Scope (A-17, r=2.15mm on canted arm!)
    append_bmesh_with_material(obj, make_box_bmesh((1.6, 1.6, 3.8), (1.3, -17.5, 7.4), rot_deg=(0, 20, 0)), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.25, 2.1, (2.0, -17.5, 9.6), rot_deg=(90, 0, 0), segments=24), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.75, 0.7, (2.0, -18.5, 9.6), rot_deg=(90, 0, 0), segments=24), m["ps_yellow"])

    finalize_hardops_shading(obj, bevel_width_mm=0.06, smooth_angle_deg=34.0)
    return obj


def _build_shield(mat_cache: dict[str, Any], col: Any) -> Any:
    """Iconic RX-78-2 Gundam Shield with Faceted Red Ridge, Yellow Cross, Viewport Slit & Dark Inner Backing!

    Local origin at forearm mount socket (`z=0` aligns with shield upper-mid so top of shield sits cleanly at shoulder!).
    """
    # White outer tapered hexagonal shield frame (height 64mm: Z = -40..+24 so it rides lower cleanly!)
    white_sec = [
        [(1.8, -8.5, -40.0), (1.8, 8.5, -40.0), (1.8, 12.2, 0.0), (1.8, 8.8, 24.0), (1.8, -8.8, 24.0), (1.8, -12.2, 0.0)],
        [(0.0, -7.8, -39.2), (0.0, 7.8, -39.2), (0.0, 11.4, 0.0), (0.0, 8.0, 23.2), (0.0, -8.0, 23.2), (0.0, -11.4, 0.0)],
    ]
    obj = create_mesh_object("PART_SHIELD", make_lofted_quad_bmesh(white_sec), col)
    m = _assign_materials(obj, ["ps_white", "ps_red", "ps_yellow", "ps_dark_grey"], mat_cache)

    # Carve iconic rectangular top viewing slit through shield!
    boolean_op(obj, make_box_bmesh((8.0, 8.6, 2.6), (2.0, 0.0, 17.2)), operation="DIFFERENCE")

    # Raised Faceted Red Front Armor Plate with subtle center vertical spine ridge!
    red_sec = [
        [(3.8, -6.6, -37.8), (4.3, 0.0, -37.8), (3.8, 6.6, -37.8), (3.8, 9.8, 0.0), (3.8, 6.8, 21.6), (4.3, 0.0, 21.6), (3.8, -6.8, 21.6), (3.8, -9.8, 0.0)],
        [(1.6, -7.4, -38.6), (1.6, 0.0, -38.6), (1.6, 7.4, -38.6), (1.6, 10.6, 0.0), (1.6, 7.6, 22.4), (1.6, 0.0, 22.4), (1.6, -7.6, 22.4), (1.6, -10.6, 0.0)],
    ]
    red_obj = create_mesh_object("_tmp_red_sh", make_lofted_quad_bmesh(red_sec), col)
    boolean_op(red_obj, make_box_bmesh((8.0, 8.6, 2.6), (2.5, 0.0, 17.2)), operation="DIFFERENCE")
    rbm = bmesh.new()
    rbm.from_mesh(red_obj.data)
    bpy.data.objects.remove(red_obj, do_unlink=True)
    append_bmesh_with_material(obj, rbm, m["ps_red"])

    # Iconic 4-Point Beveled Yellow Cross Star Emblem (A-16, centered at Z = -14.0!)
    v_cross = [
        [(5.1, 0.0, -29.5), (5.1, 1.5, -14.0), (5.1, 0.0, 1.5), (5.1, -1.5, -14.0)],
        [(3.7, 0.0, -30.2), (3.7, 2.2, -14.0), (3.7, 0.0, 2.2), (3.7, -2.2, -14.0)],
    ]
    h_cross = [
        [(5.1, -8.2, -14.0), (5.1, 0.0, -12.6), (5.1, 8.2, -14.0), (5.1, 0.0, -15.4)],
        [(3.7, -8.8, -14.0), (3.7, 0.0, -12.0), (3.7, 8.8, -14.0), (3.7, 0.0, -16.0)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(v_cross), m["ps_yellow"])
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(h_cross), m["ps_yellow"])

    # Authentic Dark-Grey Inner Shield Backing Frame + Grip Handle + Forearm Mount Peg (visible in h191_03.jpg!)
    inner_sec = [
        [(-0.2, -6.4, -36.5), (-0.2, 6.4, -36.5), (-0.2, 9.6, 0.0), (-0.2, 6.6, 14.5), (-0.2, -6.6, 14.5), (-0.2, -9.6, 0.0)],
        [(-1.0, -5.8, -35.8), (-1.0, 5.8, -35.8), (-1.0, 8.8, 0.0), (-1.0, 6.0, 13.8), (-1.0, -6.0, 13.8), (-1.0, -8.8, 0.0)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(inner_sec), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_box_bmesh((2.4, 4.4, 13.0), (-1.4, 0.0, 0.0), bevel_mm=0.22), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.45, 3.4, (-3.2, 0.0, 0.0), rot_deg=(0, 90, 0), segments=18), m["ps_dark_grey"])

    finalize_hardops_shading(obj, bevel_width_mm=0.10, smooth_angle_deg=32.0)
    return obj


def build_hg_h191_limb_weapon_part_hs(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    if pid == "ARM_UPPER_L":
        return _build_upper_arm(1.0, mat_cache, col)
    if pid == "ARM_UPPER_R":
        return _build_upper_arm(-1.0, mat_cache, col)
    if pid == "FOREARM_L":
        return _build_forearm(1.0, mat_cache, col)
    if pid == "FOREARM_R":
        return _build_forearm(-1.0, mat_cache, col)
    if pid == "THIGH_L":
        return _build_thigh(1.0, mat_cache, col)
    if pid == "THIGH_R":
        return _build_thigh(-1.0, mat_cache, col)
    if pid == "LOWER_LEG_L":
        return _build_lower_leg(1.0, mat_cache, col)
    if pid == "LOWER_LEG_R":
        return _build_lower_leg(-1.0, mat_cache, col)
    if pid == "FOOT_L":
        return _build_foot(1.0, mat_cache, col)
    if pid == "FOOT_R":
        return _build_foot(-1.0, mat_cache, col)
    if pid == "BEAM_RIFLE":
        return _build_beam_rifle(mat_cache, col)
    if pid == "SHIELD":
        return _build_shield(mat_cache, col)
    return None
