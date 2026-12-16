"""Pure Blender Native Hard-Surface Builder for HGUC #191 RX-78-2 Revive Head (Iteration 2).

Refined directly against the 50% X-Ray 2D Projection Overlay (`projection_overlay.png`):
  - Fixed B-25 faceplate boolean overlap; crisp chevron (^) carved mouth slits
  - Extended lower cheek guards, faceplate & proud red chin by 1.3mm to match X-Ray jawline
  - Tuned V-fin sweep angle (~31 deg) & root elevation to lock onto h191_08/02 V-fin lines
  - Tucked 2-tier side-skirt cheek ducts cleanly inside the flared outer skirt wall
  - Moved 60mm Vulcan ports outward/lower below the V-fin with subtle beveled collars
  - Refined 2-tier samurai helmet step ledge & beveled mohawk crest to match h191_09
"""

from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from src.blender_gen.hard_surface import (
    append_bmesh_with_material,
    bake_modifiers,
    boolean_op,
    create_mesh_object,
    finalize_hardops_shading,
    make_box_bmesh,
    make_cylinder_bmesh,
    make_ellipsoid_bmesh,
    make_lofted_quad_bmesh,
)
from src.blender_gen.joinery import add_connector_to_bmesh


def _assign_materials(obj: Any, mat_keys: list[str], mat_cache: dict[str, Any]) -> dict[str, int]:
    idx_map: dict[str, int] = {}
    for mk in mat_keys:
        if mk not in idx_map:
            idx_map[mk] = len(idx_map)
            mat = mat_cache.get(mk)
            if mat:
                obj.data.materials.append(mat)
    return idx_map


def _make_two_tier_helmet_master(center: tuple[float, float, float]) -> bmesh.types.BMesh:
    """Two-tier RX-78-2 Revive Samurai Helmet master surface calibrated to X-Ray overlays."""
    cx, cy, cz = center
    # (z_offset, rx, ry_front, ry_back, squareness)
    ring_specs = [
        (-8.45, 5.25, 4.70, 5.40, 2.30),  # Tapered lower jaw/nape rim (extended -1.2mm to match X-Ray!)
        (-6.50, 5.88, 5.25, 6.20, 2.38),  # Lower wide samurai skirt
        (-2.50, 6.08, 5.45, 6.45, 2.36),  # Mid samurai skirt
        (-0.55, 6.00, 5.40, 6.38, 2.30),  # Top edge of outer skirt
        (-0.05, 5.42, 5.22, 5.85, 2.15),  # Sleek 45-deg stepped ledge into upper cranium!
        (1.25, 5.18, 5.10, 5.72, 2.06),   # Upper cranium flank
        (2.85, 4.52, 4.45, 5.02, 2.02),   # Upper dome curve
        (4.10, 3.15, 3.15, 3.60, 2.00),   # Upper dome shoulder
        (4.82, 1.55, 1.65, 1.90, 2.00),   # Crown top
    ]

    n = 44
    sections: list[list[tuple[float, float, float]]] = []
    for z_off, rx, ry_f, ry_b, sq in ring_specs:
        ring: list[tuple[float, float, float]] = []
        for i in range(n):
            ang = 2.0 * math.pi * i / n
            ca, sa = math.cos(ang), math.sin(ang)
            ry = ry_b if sa >= 0 else ry_f
            ledge_tilt = 0.52 * sa if -0.75 <= z_off <= 0.25 else 0.0
            x = cx + math.copysign(abs(ca) ** (2.0 / sq), ca) * rx
            y = cy + math.copysign(abs(sa) ** (2.0 / sq), sa) * ry
            z = cz + z_off + ledge_tilt
            ring.append((x, y, z))
        sections.append(ring)

    return make_lofted_quad_bmesh(sections, closed_ring=True, cap_start=True, cap_end=True)


def _build_pc1(mat_cache: dict[str, Any], col: Any) -> Any:
    bm = make_cylinder_bmesh(2.05, 3.2, (0, 0, 0), segments=28)
    obj = create_mesh_object("PART_PC-1", bm, col)
    m = _assign_materials(obj, ["pe_polycap_grey"], mat_cache)
    append_bmesh_with_material(obj, make_box_bmesh((3.0, 3.4, 2.0), (0, 0, -2.0), bevel_mm=0.22), m["pe_polycap_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.28, 2.6, (0, 0, 2.2), segments=24), m["pe_polycap_grey"])
    append_bmesh_with_material(obj, make_ellipsoid_bmesh((2.0, 2.0, 2.0), (0, 0, 4.0), 28, 18), m["pe_polycap_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.45, 2.2, (0, 0, -3.6), segments=24), m["pe_polycap_grey"])
    finalize_hardops_shading(obj, smooth_angle_deg=42.0)
    return obj


def _build_a3(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any:
    """A-3: Red Internal Head Core + Sleek Tall Red Chin + Continuous M-Shaped Red Under-Eye Shield."""
    bm = make_box_bmesh((4.0, 4.2, 6.4), (0, 0.05, 4.1), bevel_mm=0.20)
    obj = create_mesh_object("PART_A-3", bm, col)
    m = _assign_materials(obj, ["ps_red"], mat_cache)
    idx = m["ps_red"]

    # Sleek, narrow, tall vertical Red Gundam Chin aligned to X-Ray jawline (z = -2.45..+0.65)
    chin_sections = [
        [(-0.48, -5.55, -2.42), (0.48, -5.55, -2.42), (0.72, -3.2, -2.28), (-0.72, -3.2, -2.28)],
        [(-0.80, -6.12, -1.25), (0.80, -6.12, -1.25), (0.96, -3.0, -1.25), (-0.96, -3.0, -1.25)],
        [(-0.88, -6.15, -0.05), (0.88, -6.15, -0.05), (1.04, -2.9, -0.05), (-1.04, -2.9, -0.05)],
        [(-0.74, -5.75, 0.72), (0.74, -5.75, 0.72), (0.96, -2.8, 0.72), (-0.96, -2.8, 0.72)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(chin_sections), idx)

    # Continuous M-shaped / Winged Red Under-Eye & Nose-Bridge Shield
    u_eye_sections = [
        [
            (-2.65, -4.92, 3.65), (-1.35, -5.32, 3.25), (0.0, -5.68, 3.62),
            (1.35, -5.32, 3.25), (2.65, -4.92, 3.65),
            (2.58, -4.96, 4.02), (1.30, -5.36, 3.66), (0.0, -5.72, 4.14),
            (-1.30, -5.36, 3.66), (-2.58, -4.96, 4.02),
        ],
        [
            (-2.85, -3.20, 3.55), (-1.35, -3.20, 3.18), (0.0, -3.20, 3.50),
            (1.35, -3.20, 3.18), (2.85, -3.20, 3.55),
            (2.80, -3.20, 4.05), (1.30, -3.20, 3.70), (0.0, -3.20, 4.18),
            (-1.30, -3.20, 3.70), (-2.80, -3.20, 4.05),
        ],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(u_eye_sections), idx)

    peg_bm = bmesh.new()
    cut_bms = []
    for conn in part_spec.get("connectors", []):
        sub = add_connector_to_bmesh(peg_bm, conn)
        if sub is not None:
            cut_bms.append(sub)
    append_bmesh_with_material(obj, peg_bm, idx)
    for cb in cut_bms:
        boolean_op(obj, cb, operation="DIFFERENCE")

    finalize_hardops_shading(obj, bevel_width_mm=0.05, smooth_angle_deg=34.0)
    return obj


def _build_a1(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-1: Deep Matte-Black Eye Socket + Compact Expressive Clear-Yellow Gundam Eyes."""
    mask_sec = [
        [(-3.15, -2.55, -0.62), (0.0, -2.75, -0.82), (3.15, -2.55, -0.62), (3.10, -2.55, 0.92), (0.0, -2.75, 0.85), (-3.10, -2.55, 0.92)],
        [(-3.45, -0.15, -0.70), (0.0, -0.15, -0.88), (3.45, -0.15, -0.70), (3.40, -0.15, 1.05), (0.0, -0.15, 0.96), (-3.40, -0.15, 1.05)],
    ]
    obj = create_mesh_object("PART_A-1", make_lofted_quad_bmesh(mask_sec), col)
    m = _assign_materials(obj, ["ps_sensor_black", "clear_yellow"], mat_cache)

    eye_r_sec = [
        [(0.48, -3.14, -0.12), (1.35, -3.02, -0.22), (2.42, -2.78, 0.08), (2.28, -2.78, 0.62), (0.55, -3.12, 0.42)],
        [(0.38, -2.35, -0.18), (1.35, -2.35, -0.28), (2.60, -2.25, 0.04), (2.48, -2.25, 0.68), (0.45, -2.35, 0.50)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(eye_r_sec), m["clear_yellow"], mirror_x=True)
    finalize_hardops_shading(obj, smooth_angle_deg=32.0)
    return obj


def _make_chevron_slit_cutter(z_center: float, half_w: float, thickness: float = 0.19) -> bmesh.types.BMesh:
    """Create a single clean watertight V-chevron (^) cutter mesh without self-overlap at x=0."""
    drop = half_w * 0.24
    # Front (y=-4.3) and rear (y=-2.85) 6-point inverted-V chevron profile
    pts_front = [
        (-half_w, -4.30, z_center - drop - thickness * 0.5),
        (0.0, -4.30, z_center - thickness * 0.5),
        (half_w, -4.30, z_center - drop - thickness * 0.5),
        (half_w, -4.30, z_center - drop + thickness * 0.5),
        (0.0, -4.30, z_center + thickness * 0.5),
        (-half_w, -4.30, z_center - drop + thickness * 0.5),
    ]
    pts_rear = [(x, -2.90, z) for (x, _, z) in pts_front]
    return make_lofted_quad_bmesh([pts_front, pts_rear])


def _build_b25(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-25: Tall, Sleek, Sharp-Ridged Gundam Faceplate with Clean Carved Chevron (^) Mouth Slits!"""
    # Positioned at A-3.face_peg (0, -2.5, 1.85).
    # Extends cleanly from z = +1.75 (under nose bridge) down to z = -2.45 (hugging red chin sides)!
    face_sections = [
        # Sharp front nose-bridge ridge (y = -3.68)
        [
            (0.0, -3.68, -2.28), (0.92, -3.48, -2.02), (1.35, -3.28, 0.85),
            (0.0, -3.68, 1.62), (-1.35, -3.28, 0.85), (-0.92, -3.48, -2.02),
        ],
        # Mid angled cheek facets (y = -2.65)
        [
            (0.0, -2.65, -2.48), (1.58, -2.65, -2.18), (2.22, -2.50, 1.15),
            (0.0, -2.65, 1.88), (-2.22, -2.50, 1.15), (-1.58, -2.65, -2.18),
        ],
        # Rear seated cleanly inside cheek guards (y = -0.15)
        [
            (0.0, -0.15, -2.35), (1.85, -0.15, -2.05), (2.45, -0.15, 1.08),
            (0.0, -0.15, 1.75), (-2.45, -0.15, 1.08), (-1.85, -0.15, -2.05),
        ],
    ]
    obj = create_mesh_object("PART_B-25", make_lofted_quad_bmesh(face_sections), col)
    m = _assign_materials(obj, ["ps_white", "ps_sensor_black"], mat_cache)

    # Carve clean notch at lower center front so the proud narrow Red Chin (A-3) seats snugly between white cheeks!
    chin_notch = make_box_bmesh((1.82, 2.2, 2.15), loc=(0.0, -3.45, -2.05))
    boolean_op(obj, chin_notch, operation="DIFFERENCE")

    # Carve TWO CLEAN CHEVRON (^) MOUTH VENT SLITS (zero self-overlap!)
    boolean_op(obj, _make_chevron_slit_cutter(0.55, 0.78, 0.19), operation="DIFFERENCE")
    boolean_op(obj, _make_chevron_slit_cutter(-0.08, 0.68, 0.19), operation="DIFFERENCE")

    # Thin recessed dark shadow backing behind the carved chevron slits
    backing = make_box_bmesh((1.55, 0.25, 1.15), loc=(0.0, -2.98, 0.18))
    append_bmesh_with_material(obj, backing, m["ps_sensor_black"])

    finalize_hardops_shading(obj, bevel_width_mm=0.05, smooth_angle_deg=30.0)
    return obj


def _build_b19(mat_cache: dict[str, Any], col: Any) -> Any:
    """B-19: Two-Tier Samurai Front Helmet aligned to X-Ray 2D Projection Overlays."""
    master_bm = _make_two_tier_helmet_master((0.0, 2.1, -0.3))
    obj = create_mesh_object("PART_B-19", master_bm, col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey", "ps_sensor_black", "foil_metallic_red"], mat_cache)

    # 1. Slice cleanly at B-19/B-20 parting plane (y <= +2.70)
    boolean_op(obj, make_box_bmesh((18.0, 16.0, 20.0), (0, -5.30, -1.0)), operation="INTERSECT")

    # 2. Hollow interior & carve front face bay down to z = -9.5
    face_cut_sec = [
        [(-2.50, -7.0, -9.5), (2.50, -7.0, -9.5), (2.78, 2.8, -9.5), (-2.78, 2.8, -9.5)],
        [(-2.68, -7.0, -4.5), (2.68, -7.0, -4.5), (2.98, 2.8, -4.5), (-2.98, 2.8, -4.5)],
        [(-3.18, -7.0, -1.05), (3.18, -7.0, -1.05), (3.35, 2.8, -1.05), (-3.35, 2.8, -1.05)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(face_cut_sec), operation="DIFFERENCE")
    boolean_op(obj, make_ellipsoid_bmesh((3.95, 4.55, 3.65), (0, 1.9, 0.4), 28, 16), operation="DIFFERENCE")

    # 3. Thin Crisp Gundam Visor Brow Rim
    brow_sec = [
        [(-3.55, -3.55, -1.52), (0.0, -4.02, -1.72), (3.55, -3.55, -1.52), (3.55, -3.55, -0.78), (0.0, -4.02, -0.92), (-3.55, -3.55, -0.78)],
        [(-3.75, -1.80, -1.42), (0.0, -2.20, -1.60), (3.75, -1.80, -1.42), (3.75, -1.80, -0.68), (0.0, -2.20, -0.80), (-3.75, -1.80, -0.68)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(brow_sec), operation="UNION")

    # 4. Tall Sleek Forward Cheek Armor Guards extending all the way down to z = -8.65 (matching X-Ray!)
    cheek_r_sec = [
        [(2.50, -2.45, -8.65), (4.35, -2.05, -8.65), (4.65, 0.8, -8.65), (2.75, 0.8, -8.65)],
        [(2.68, -2.68, -4.50), (4.72, -2.05, -4.50), (4.92, 0.8, -4.50), (2.92, 0.8, -4.50)],
        [(3.02, -2.52, -1.05), (4.90, -1.62, -1.05), (5.00, 0.8, -1.05), (3.22, 0.8, -1.05)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(cheek_r_sec), operation="UNION", mirror_x=True)

    # 5. INTEGRATED 2-TIER SIDE-SKIRT CHEEK DUCTS (Upper 3 slots + Divider + Lower 2 slots)
    #    Framed cleanly inside the outer samurai skirt edge (matching h191_08.jpg bezel!)
    dark_backings: list[bmesh.types.BMesh] = []
    # Upper 3 slots (z = -1.75, -2.65, -3.55)
    for z_slot in (-1.75, -2.65, -3.55):
        cut = make_box_bmesh((1.05, 1.35, 0.42), loc=(4.98, -1.72, z_slot), rot_deg=(0, 0, -20.0))
        boolean_op(obj, cut, operation="DIFFERENCE", mirror_x=True)
        dark_backings.append(make_box_bmesh((0.88, 0.24, 0.36), loc=(4.80, -1.16, z_slot), rot_deg=(0, 0, -20.0)))
    # Lower 2 taller slots (z = -5.25, -6.75) below horizontal divider bar!
    for z_slot in (-5.25, -6.75):
        cut = make_box_bmesh((1.10, 1.40, 0.84), loc=(4.90, -1.75, z_slot), rot_deg=(0, 0, -20.0))
        boolean_op(obj, cut, operation="DIFFERENCE", mirror_x=True)
        dark_backings.append(make_box_bmesh((0.92, 0.24, 0.76), loc=(4.72, -1.18, z_slot), rot_deg=(0, 0, -20.0)))

    # 6. Sleek Beveled Mohawk Forehead Camera Housing (tuned -0.35mm height to lock onto X-Ray!)
    mohawk_sec = [
        [(-1.78, -2.56, 2.00), (1.78, -2.56, 2.00), (1.78, 2.70, 2.00), (-1.78, 2.70, 2.00)],
        [(-1.52, -2.05, 4.55), (1.52, -2.05, 4.55), (1.52, 2.70, 4.55), (-1.52, 2.70, 4.55)],
        [(-1.28, -1.68, 5.42), (1.28, -1.68, 5.42), (1.28, 2.70, 5.42), (-1.28, 2.70, 5.42)],
        [(-0.92, -1.48, 5.74), (0.92, -1.48, 5.74), (0.92, 2.70, 5.74), (-0.92, 2.70, 5.74)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(mohawk_sec), operation="UNION")

    cam_cut = make_box_bmesh((1.42, 1.15, 1.48), loc=(0.0, -2.18, 4.02), rot_deg=(-14.0, 0.0, 0.0))
    boolean_op(obj, cam_cut, operation="DIFFERENCE")
    cam_bezel = make_box_bmesh((1.36, 0.24, 1.40), loc=(0.0, -1.78, 4.04), rot_deg=(-14.0, 0.0, 0.0))
    cam_lens = make_box_bmesh((1.10, 0.24, 1.14), loc=(0.0, -1.88, 4.04), rot_deg=(-14.0, 0.0, 0.0))

    # 7. White-Rimmed 60mm Vulcan Ports shifted outward/lower so 100% CLEAR below V-fin blade!
    v_collar = make_cylinder_bmesh(0.68, 0.70, loc=(2.82, -2.52, 0.72), rot_deg=(78.0, 0.0, -28.0), segments=24)
    boolean_op(obj, v_collar, operation="UNION", mirror_x=True)
    v_cut = make_cylinder_bmesh(0.50, 1.50, loc=(2.82, -2.65, 0.72), rot_deg=(78.0, 0.0, -28.0), segments=24)
    boolean_op(obj, v_cut, operation="DIFFERENCE", mirror_x=True)
    v_ring = make_cylinder_bmesh(0.35, 0.80, loc=(2.82, -2.48, 0.72), rot_deg=(78.0, 0.0, -28.0), segments=20)
    v_bore = make_cylinder_bmesh(0.18, 0.55, loc=(2.82, -2.68, 0.72), rot_deg=(78.0, 0.0, -28.0), segments=16)

    for db in dark_backings:
        append_bmesh_with_material(obj, db, m["ps_sensor_black"], mirror_x=True)
    append_bmesh_with_material(obj, cam_bezel, m["ps_sensor_black"])
    append_bmesh_with_material(obj, cam_lens, m["foil_metallic_red"])
    append_bmesh_with_material(obj, v_ring, m["ps_dark_grey"], mirror_x=True)
    append_bmesh_with_material(obj, v_bore, m["ps_sensor_black"], mirror_x=True)

    finalize_hardops_shading(obj, bevel_width_mm=0.06, bevel_angle_deg=38.0, smooth_angle_deg=38.0)
    return obj


def _build_b20(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any:
    """B-20: Seamless Two-Tier Samurai Rear Helmet with Sleek Step Ledge & Rear Red Camera."""
    master_bm = _make_two_tier_helmet_master((0.0, -3.7, 1.9))
    obj = create_mesh_object("PART_B-20", master_bm, col)
    m = _assign_materials(obj, ["ps_white", "ps_sensor_black", "foil_metallic_red"], mat_cache)

    boolean_op(obj, make_box_bmesh((18.0, 16.0, 20.0), (0, 4.90, 1.0)), operation="INTERSECT")

    # Seamless Rear Mohawk Crest matching B-19 top (z = 5.74 + 2.2 = 7.94 in B-20 local!)
    mohawk_sec = [
        [(-1.78, -3.10, 4.20), (1.78, -3.10, 4.20), (1.78, 2.72, 4.20), (-1.78, 2.72, 4.20)],
        [(-1.52, -3.10, 6.75), (1.52, -3.10, 6.75), (1.52, 2.08, 6.75), (-1.52, 2.08, 6.75)],
        [(-1.28, -3.10, 7.62), (1.28, -3.10, 7.62), (1.28, 1.65, 7.62), (-1.28, 1.65, 7.62)],
        [(-0.92, -3.10, 7.94), (0.92, -3.10, 7.94), (0.92, 1.38, 7.94), (-0.92, 1.38, 7.94)],
    ]
    boolean_op(obj, make_lofted_quad_bmesh(mohawk_sec), operation="UNION")

    rcam_cut = make_box_bmesh((1.50, 1.15, 1.38), loc=(0.0, 2.48, 5.48), rot_deg=(16.0, 0.0, 0.0))
    boolean_op(obj, rcam_cut, operation="DIFFERENCE")
    rcam_bezel = make_box_bmesh((1.42, 0.24, 1.30), loc=(0.0, 2.08, 5.50), rot_deg=(16.0, 0.0, 0.0))
    rcam_lens = make_box_bmesh((1.16, 0.24, 1.02), loc=(0.0, 2.18, 5.50), rot_deg=(16.0, 0.0, 0.0))

    boolean_op(obj, make_ellipsoid_bmesh((4.05, 4.85, 4.05), (0, -3.4, 1.4), 24, 14), operation="DIFFERENCE")
    boolean_op(obj, make_box_bmesh((8.0, 4.8, 7.2), (0, -1.9, -2.8)), operation="DIFFERENCE")

    boss_bm = bmesh.new()
    cut_bms = []
    for conn in part_spec.get("connectors", []):
        sub = add_connector_to_bmesh(boss_bm, conn)
        if sub is not None:
            cut_bms.append(sub)
    append_bmesh_with_material(obj, boss_bm, m["ps_white"])
    for cb in cut_bms:
        boolean_op(obj, cb, operation="DIFFERENCE")

    # Crisp 0.14 mm vertical center rear parting groove
    v_groove = make_box_bmesh((0.14, 1.2, 10.8), loc=(0.0, 2.65, -0.7))
    boolean_op(obj, v_groove, operation="DIFFERENCE")

    append_bmesh_with_material(obj, rcam_bezel, m["ps_sensor_black"])
    append_bmesh_with_material(obj, rcam_lens, m["foil_metallic_red"])

    finalize_hardops_shading(obj, bevel_width_mm=0.06, bevel_angle_deg=38.0, smooth_angle_deg=40.0)
    return obj


def _build_b21(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any:
    """B-21: Razor-Sharp Multi-Faceted Chisel V-Fin calibrated to X-Ray (~31 deg open angle)."""
    spine = [
        Vector((0.0, -0.56, 0.45)),
        Vector((1.85, -0.35, 1.52)),
        Vector((4.95, 0.20, 3.35)),
        Vector((8.45, 1.02, 5.42)),
        Vector((10.45, 1.55, 6.62)),
    ]
    widths = [1.46, 1.38, 1.12, 0.56, 0.12]
    thicks = [0.96, 0.88, 0.72, 0.42, 0.14]

    sections: list[list[tuple[float, float, float]]] = []
    for i, (pt, w, t) in enumerate(zip(spine, widths, thicks)):
        tan = (spine[1] - spine[0]).normalized() if i == 0 else (
            (spine[-1] - spine[-2]).normalized() if i == len(spine) - 1 else (spine[i + 1] - spine[i - 1]).normalized()
        )
        up = Vector((0, -1, 0)).cross(tan).normalized()
        fwd = tan.cross(up).normalized()
        hw, ht = w * 0.5, t * 0.5
        prof = [
            (ht, 0.0), (ht * 0.25, hw * 0.78), (-ht * 0.35, hw),
            (-ht * 0.65, hw * 0.55), (-ht * 0.65, -hw * 0.55),
            (-ht * 0.35, -hw), (ht * 0.25, -hw * 0.78),
        ]
        sections.append([tuple(pt + fwd * fc + up * uc) for fc, uc in prof])

    end_tan = (spine[-1] - spine[-2]).normalized()
    apex = spine[-1] + end_tan * 0.45
    up = Vector((0, -1, 0)).cross(end_tan).normalized()
    fwd = end_tan.cross(up).normalized()
    ew, et = 0.035, 0.035
    prof_tip = [
        (et, 0.0), (et * 0.25, ew * 0.78), (-et * 0.35, ew),
        (-et * 0.65, ew * 0.55), (-et * 0.65, -ew * 0.55),
        (-et * 0.35, -ew), (et * 0.25, -ew * 0.78),
    ]
    sections.append([tuple(apex + fwd * fc + up * uc) for fc, uc in prof_tip])

    blade_r = make_lofted_quad_bmesh(sections)
    obj = create_mesh_object("PART_B-21", blade_r, col)
    m = _assign_materials(obj, ["ps_white"], mat_cache)

    mir = obj.modifiers.new(name="MirrorX", type="MIRROR")
    mir.use_axis = (True, False, False)
    mir.use_clip = True
    bake_modifiers(obj)

    append_bmesh_with_material(obj, make_box_bmesh((2.05, 1.25, 1.95), (0, -0.46, 0.35), bevel_mm=0.14), m["ps_white"])
    conn_bm = bmesh.new()
    for conn in part_spec.get("connectors", []):
        add_connector_to_bmesh(conn_bm, conn)
    append_bmesh_with_material(obj, conn_bm, m["ps_white"])

    finalize_hardops_shading(obj, smooth_angle_deg=24.0)
    return obj


def _build_a2(mat_cache: dict[str, Any], col: Any) -> Any:
    """A-2: Bold 2-Tier Bent Red Forehead Crest Jewel locked onto X-Ray overlay."""
    jewel_sections = [
        [(0.0, -0.82, -2.18), (0.12, -0.58, -2.12), (0.10, 0.02, -2.05), (-0.10, 0.02, -2.05), (-0.12, -0.58, -2.12)],
        [(0.0, -1.68, -0.35), (1.34, -1.18, -0.35), (1.28, 0.05, -0.35), (-1.28, 0.05, -0.35), (-1.34, -1.18, -0.35)],
        [(0.0, -1.08, 1.75), (1.06, -0.78, 1.75), (1.02, 0.25, 1.75), (-1.02, 0.25, 1.75), (-1.06, -0.78, 1.75)],
        [(0.0, -0.72, 2.15), (0.82, -0.52, 2.15), (0.82, 0.35, 2.15), (-0.82, 0.35, 2.15), (-0.82, -0.52, 2.15)],
    ]
    obj = create_mesh_object("PART_A-2", make_lofted_quad_bmesh(jewel_sections), col)
    _assign_materials(obj, ["ps_red"], mat_cache)
    finalize_hardops_shading(obj, bevel_width_mm=0.07, smooth_angle_deg=26.0)
    return obj


def build_hg_h191_head_part_hs(
    part_spec: dict[str, Any],
    mat_cache: dict[str, Any],
    col: Any,
) -> Any | None:
    """Dispatch pure Blender native hard-surface builder for HGUC #191 Head parts."""
    pid = part_spec["part_id"]
    if pid == "PC-1":
        return _build_pc1(mat_cache, col)
    if pid == "A-3":
        return _build_a3(part_spec, mat_cache, col)
    if pid == "A-1":
        return _build_a1(mat_cache, col)
    if pid == "B-25":
        return _build_b25(mat_cache, col)
    if pid == "B-19":
        return _build_b19(mat_cache, col)
    if pid == "B-20":
        return _build_b20(part_spec, mat_cache, col)
    if pid == "B-21":
        return _build_b21(part_spec, mat_cache, col)
    if pid == "A-2":
        return _build_a2(mat_cache, col)
    return None
