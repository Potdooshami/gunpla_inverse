"""Pure Blender Native Hard-Surface Builder for HGUC #191 RX-78-2 Revive Torso, Waist & Backpack.

Iteration 2 — Refined directly against 2D X-Ray projection overlays (h191_02.jpg, h191_03.jpg, h191_08.jpg):
  - Deeper recessed neck cavity inside ribbed yellow collar so head sits naturally low
  - Multi-faceted blue chest with flanking shoulder-top vents, sculpted cockpit hatch & dark seam lines
  - Recessed beveled yellow helium core panels on front skirts & taller beveled crotch V-block
  - Wider authentic trapezoidal backpack with dual recessed vernier cones & sleeker beam saber hilts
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


def _assign_materials(obj: Any, mat_keys: list[str], mat_cache: dict[str, Any]) -> dict[str, int]:
    idx_map: dict[str, int] = {}
    for mk in mat_keys:
        if mk not in idx_map:
            idx_map[mk] = len(idx_map)
            mat = mat_cache.get(mk)
            if mat:
                obj.data.materials.append(mat)
    return idx_map


def _build_waist_core(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any:
    """WAIST_CORE (Pelvis Frame + Tall Faceted Crotch V-Block + Red Hatch + Yellow V + Rear Skirt).

    Origin at World (0, 0, 75.5 mm) when assembled!
    """
    bm = make_box_bmesh((16.8, 11.4, 8.6), (0, 0.2, -1.2), bevel_mm=0.25)
    obj = create_mesh_object("PART_WAIST_CORE", bm, col)
    m = _assign_materials(obj, ["ps_dark_grey", "ps_white", "ps_red", "ps_yellow", "ps_sensor_black"], mat_cache)

    # Hip joint axle & ball joints at X = ±8.4, Z = -3.8
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.2, 20.4, (0, 0.2, -3.8), rot_deg=(0, 90, 0), segments=22), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_ellipsoid_bmesh((2.6, 2.6, 2.6), (8.4, 0.2, -3.8), 20, 14), m["ps_dark_grey"], mirror_x=True)

    # Iconic White Front Center Crotch Armor (taller sculpted Revive lower front bevel!)
    crotch_sec = [
        [(-2.4, -5.8, -9.4), (2.4, -5.8, -9.4), (3.0, 4.4, -9.4), (-3.0, 4.4, -9.4)],
        [(-3.1, -8.4, -4.6), (3.1, -8.4, -4.6), (3.5, 4.8, -4.6), (-3.5, 4.8, -4.6)],
        [(-3.5, -8.8, -1.2), (3.5, -8.8, -1.2), (3.8, 4.8, -1.2), (-3.8, 4.8, -1.2)],
        [(-3.4, -7.8, 5.4), (3.4, -7.8, 5.4), (3.8, 4.6, 5.4), (-3.8, 4.6, 5.4)],
        [(-2.8, -6.6, 7.0), (2.8, -6.6, 7.0), (3.4, 4.5, 7.0), (-3.4, 4.5, 7.0)],
    ]
    crotch_obj = create_mesh_object("_tmp_crotch", make_lofted_quad_bmesh(crotch_sec), col)
    # Recessed bay for Red Center Crotch Panel
    boolean_op(crotch_obj, make_box_bmesh((4.0, 2.2, 7.8), (0, -8.5, 1.8), rot_deg=(-8, 0, 0)), operation="DIFFERENCE")
    crotch_bm = bmesh.new()
    crotch_bm.from_mesh(crotch_obj.data)
    bpy.data.objects.remove(crotch_obj, do_unlink=True)
    append_bmesh_with_material(obj, crotch_bm, m["ps_white"])

    # Flush Red Center Crotch Panel + Crisp Yellow V-Emblem (h191_08.jpg!)
    append_bmesh_with_material(obj, make_box_bmesh((3.6, 1.5, 7.2), (0, -7.95, 1.8), rot_deg=(-8, 0, 0), bevel_mm=0.14), m["ps_red"])
    v_bar = make_box_bmesh((1.85, 0.32, 0.48), (0.68, -8.72, 2.85), rot_deg=(-8, 36, 0))
    append_bmesh_with_material(obj, v_bar, m["ps_yellow"], mirror_x=True)
    # Subtle lower center crotch accent notch
    append_bmesh_with_material(obj, make_box_bmesh((2.2, 0.45, 0.9), (0, -8.55, -3.4), rot_deg=(28, 0, 0)), m["ps_sensor_black"])

    # Sculpted White Upper Waist Belt Rim wrapping cleanly under red abdomen
    belt_sec = [
        [(-12.6, -6.8, 4.2), (12.6, -6.8, 4.2), (12.2, 7.2, 4.2), (-12.2, 7.2, 4.2)],
        [(-12.2, -6.4, 6.8), (12.2, -6.4, 6.8), (11.8, 6.8, 6.8), (-11.8, 6.8, 6.8)],
    ]
    append_bmesh_with_material(obj, make_lofted_quad_bmesh(belt_sec), m["ps_white"])

    # Rear Waist Skirt Armor (h191_03.jpg: flared beveled twin rear plates + recessed yellow helium blocks!)
    rear_skirt_sec = [
        [(-12.8, 4.8, -7.8), (12.8, 4.8, -7.8), (11.8, 9.2, -7.8), (-11.8, 9.2, -7.8)],
        [(-12.6, 4.6, 0.2), (12.6, 4.6, 0.2), (11.8, 8.6, 0.2), (-11.8, 8.6, 0.2)],
        [(-12.0, 4.4, 6.0), (12.0, 4.4, 6.0), (11.2, 7.4, 6.0), (-11.2, 7.4, 6.0)],
    ]
    rs_obj = create_mesh_object("_tmp_rskirt", make_lofted_quad_bmesh(rear_skirt_sec), col)
    # Recessed twin pockets for rear yellow helium core blocks + center panel seam
    boolean_op(rs_obj, make_box_bmesh((4.9, 1.6, 5.4), (6.6, 8.75, -0.2), rot_deg=(-8, 0, 0)), operation="DIFFERENCE", mirror_x=True)
    rs_bm = bmesh.new()
    rs_bm.from_mesh(rs_obj.data)
    bpy.data.objects.remove(rs_obj, do_unlink=True)
    append_bmesh_with_material(obj, rs_bm, m["ps_white"])

    # Rear center bazooka latch plate + dark seam border + flush beveled twin yellow blocks
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 1.3, 11.4), (0, 8.6, -1.0), rot_deg=(-7, 0, 0), bevel_mm=0.20), m["ps_white"])
    append_bmesh_with_material(obj, make_box_bmesh((4.3, 1.2, 4.8), (6.6, 8.45, -0.2), rot_deg=(-8, 0, 0), bevel_mm=0.30), m["ps_yellow"], mirror_x=True)

    # Waist upper ball joint stud for torso articulation
    append_bmesh_with_material(obj, make_cylinder_bmesh(1.7, 3.2, (0, 0.0, 6.6), segments=20), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_ellipsoid_bmesh((2.35, 2.35, 2.35), (0, 0.0, 8.2), 20, 14), m["ps_dark_grey"])

    finalize_hardops_shading(obj, bevel_width_mm=0.09, smooth_angle_deg=34.0)
    return obj


def _build_front_skirt(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Front Articulated Waist Skirt (L/R) — Revive flared trapezoid with flush-recessed Yellow Helium Panel!"""
    tag = "L" if side > 0 else "R"
    # Built for +X (Left), mirrored if side < 0 (Right) so outer bottom bevel sits cleanly on outside!
    skirt_sec = [
        [(-4.3, -2.0, -12.4), (3.4, -2.0, -12.4), (3.8, 0.7, -12.4), (-4.3, 0.7, -12.4)],
        [(-4.5, -1.7, -9.2), (4.8, -1.6, -9.2), (4.9, 0.9, -9.2), (-4.5, 0.9, -9.2)],
        [(-4.5, -1.2, -3.2), (4.8, -1.1, -3.2), (4.9, 1.0, -3.2), (-4.5, 1.0, -3.2)],
        [(-4.1, -0.6, 0.6), (4.3, -0.6, 0.6), (4.4, 0.9, 0.6), (-4.1, 0.9, 0.6)],
    ]
    bm = make_lofted_quad_bmesh(skirt_sec)
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1, 1, 1, 1)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(f"PART_SKIRT_F_{tag}", bm, col)
    m = _assign_materials(obj, ["ps_white", "ps_yellow", "ps_dark_grey"], mat_cache)

    # Carve recessed framed pocket on front face so yellow helium block sits flush-beveled (h191_08.jpg!)
    pocket = make_box_bmesh((5.1, 1.5, 5.5), (side * 0.25, -1.65, -4.6), rot_deg=(-5, 0, 0))
    boolean_op(obj, pocket, operation="DIFFERENCE")
    y_blk = make_box_bmesh((4.5, 1.25, 4.9), (side * 0.25, -1.55, -4.6), rot_deg=(-5, 0, 0), bevel_mm=0.30)
    append_bmesh_with_material(obj, y_blk, m["ps_yellow"])
    # Dark inner skirt backing detail (authentic Gunpla underside)
    append_bmesh_with_material(obj, make_box_bmesh((6.8, 0.6, 9.6), (side * 0.1, 0.75, -5.6), bevel_mm=0.1), m["ps_dark_grey"])

    finalize_hardops_shading(obj, bevel_width_mm=0.12, smooth_angle_deg=32.0)
    return obj


def _build_side_skirt(side: float, mat_cache: dict[str, Any], col: Any) -> Any:
    """Side Articulated Waist Skirt (L/R) — flared beveled white trapezoid plate with dark inner backing."""
    tag = "L" if side > 0 else "R"
    s_sec = [
        [(-0.5, -5.6, -12.0), (1.7, -4.8, -12.0), (1.7, 4.8, -12.0), (-0.5, 5.6, -12.0)],
        [(-0.6, -5.8, -4.8), (1.4, -5.1, -4.8), (1.4, 5.1, -4.8), (-0.6, 5.8, -4.8)],
        [(-0.6, -5.0, 0.6), (0.9, -4.5, 0.6), (0.9, 4.5, 0.6), (-0.6, 5.0, 0.6)],
    ]
    bm = make_lofted_quad_bmesh(s_sec)
    if side < 0:
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((-1, 1, 1, 1)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = create_mesh_object(f"PART_SKIRT_S_{tag}", bm, col)
    m = _assign_materials(obj, ["ps_white", "ps_dark_grey"], mat_cache)
    # Dark inner backing plate
    bk = make_box_bmesh((0.5, 8.2, 9.2), (side * -0.4, 0.0, -5.6), bevel_mm=0.08)
    append_bmesh_with_material(obj, bk, m["ps_dark_grey"])
    finalize_hardops_shading(obj, bevel_width_mm=0.12, smooth_angle_deg=32.0)
    return obj


def _build_torso_core(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any:
    """TORSO_CORE: Hourglass Red Core-Block Abdomen + Multi-Faceted Blue Chest + Cockpit Hatch +
    Recessed 3-Fin Yellow Chest Vents + Ribbed Yellow Collar + Flanking Blue Shoulder-Top Vents!

    Local origin = waist ball socket at world (0, 0, 83.7 mm)!
    Neck mount sits recessed at local Z = 17.6 so head drops right onto the collar!
    """
    # 1. Sleek Hourglass Tapered Red Abdomen / Core Block (Z = -1.6 .. +9.8)
    ab_sec = [
        [(-8.4, -6.0, -1.6), (8.4, -6.0, -1.6), (8.4, 6.0, -1.6), (-8.4, 6.0, -1.6)],
        [(-9.2, -6.7, 3.8), (9.2, -6.7, 3.8), (9.2, 6.5, 3.8), (-9.2, 6.5, 3.8)],
        [(-10.8, -7.2, 9.6), (10.8, -7.2, 9.6), (10.8, 7.0, 9.6), (-10.8, 7.0, 9.6)],
    ]
    obj = create_mesh_object("PART_TORSO_CORE", make_lofted_quad_bmesh(ab_sec), col)
    m = _assign_materials(obj, ["ps_red", "ps_blue", "ps_yellow", "ps_dark_grey", "ps_sensor_black"], mat_cache)
    # Lower stepped red belly trim rim
    append_bmesh_with_material(obj, make_box_bmesh((17.6, 12.6, 1.4), (0, 0.0, -0.7), bevel_mm=0.18), m["ps_red"])

    # 2. Iconic Multi-Faceted Blue Chest Armor (h191_08.jpg: sharper pectoral bevels & wider upper shoulders!)
    chest_sec = [
        [(-13.2, -8.6, 8.4), (13.2, -8.6, 8.4), (13.0, 8.2, 8.4), (-13.0, 8.2, 8.4)],
        [(-14.6, -10.2, 14.8), (14.6, -10.2, 14.8), (13.8, 8.8, 14.8), (-13.8, 8.8, 14.8)],
        [(-14.8, -9.4, 19.6), (14.8, -9.4, 19.6), (13.8, 8.6, 19.6), (-13.8, 8.6, 19.6)],
        [(-13.8, -7.4, 23.6), (13.8, -7.4, 23.6), (12.8, 7.8, 23.6), (-12.8, 7.8, 23.6)],
        [(-12.4, -6.0, 24.8), (12.4, -6.0, 24.8), (11.6, 7.0, 24.8), (-11.6, 7.0, 24.8)],
    ]
    chest_obj = create_mesh_object("_tmp_chest", make_lofted_quad_bmesh(chest_sec), col)
    # Carve deep twin rectangular intake bays for the Yellow Chest Vents (A-12)!
    vent_cut = make_box_bmesh((7.4, 4.0, 5.2), (8.6, -9.6, 13.0), rot_deg=(-10, 0, 0))
    boolean_op(chest_obj, vent_cut, operation="DIFFERENCE", mirror_x=True)
    # Carve top center collar recess for Yellow Collar (A-14)
    collar_cut = make_box_bmesh((14.2, 12.0, 4.2), (0, -1.4, 24.0))
    boolean_op(chest_obj, collar_cut, operation="DIFFERENCE")
    # Protruding Iconic Blue Center Cockpit Hatch extending cleanly down over red abdomen!
    cockpit_sec = [
        [(-3.1, -9.0, 0.2), (3.1, -9.0, 0.2), (3.4, -6.0, 0.2), (-3.4, -6.0, 0.2)],
        [(-3.7, -11.6, 8.6), (3.7, -11.6, 8.6), (4.0, -6.0, 8.6), (-4.0, -6.0, 8.6)],
        [(-4.0, -11.2, 16.4), (4.0, -11.2, 16.4), (4.3, -6.0, 16.4), (-4.3, -6.0, 16.4)],
        [(-3.5, -8.8, 22.0), (3.5, -8.8, 22.0), (3.9, -6.0, 22.0), (-3.9, -6.0, 22.0)],
    ]
    boolean_op(chest_obj, make_lofted_quad_bmesh(cockpit_sec), operation="UNION")
    # Subtle horizontal cockpit hatch seam cut
    boolean_op(chest_obj, make_box_bmesh((8.4, 1.2, 0.42), (0, -11.55, 11.2)), operation="DIFFERENCE")

    c_bm = bmesh.new()
    c_bm.from_mesh(chest_obj.data)
    bpy.data.objects.remove(chest_obj, do_unlink=True)
    append_bmesh_with_material(obj, c_bm, m["ps_blue"])

    # Raised Blue Shoulder-Top Structural Blocks flanking yellow collar (h191_08.jpg!)
    append_bmesh_with_material(obj, make_box_bmesh((4.2, 7.6, 2.2), (9.8, 0.2, 24.6), rot_deg=(0, -8, 0), bevel_mm=0.22), m["ps_blue"], mirror_x=True)

    # 3. TWIN 3-FIN YELLOW CHEST INTAKE VENTS (A-12, h191_08.jpg!)
    append_bmesh_with_material(obj, make_box_bmesh((7.0, 0.5, 4.8), (8.6, -8.0, 13.0), rot_deg=(-10, 0, 0)), m["ps_sensor_black"], mirror_x=True)
    for z_fin in (11.3, 13.0, 14.7):
        fin = make_box_bmesh((7.1, 2.2, 0.68), (8.6, -9.35, z_fin), rot_deg=(-24, 0, 0), bevel_mm=0.09)
        append_bmesh_with_material(obj, fin, m["ps_yellow"], mirror_x=True)

    # 4. STEPPED RIBBED YELLOW COLLAR (A-14, h191_08.jpg — hugging low around neck!)
    collar_sec = [
        [(-7.0, -7.8, 21.8), (7.0, -7.8, 21.8), (6.8, 5.6, 21.8), (-6.8, 5.6, 21.8)],
        [(-6.4, -6.6, 25.8), (6.4, -6.6, 25.8), (6.2, 5.0, 25.8), (-6.2, 5.0, 25.8)],
    ]
    col_obj = create_mesh_object("_tmp_col", make_lofted_quad_bmesh(collar_sec), col)
    # Deep central neck opening cavity so PC-1 polycap & chin sit recessed inside!
    boolean_op(col_obj, make_box_bmesh((8.4, 8.2, 6.2), (0, -0.4, 24.4)), operation="DIFFERENCE")
    col_bm = bmesh.new()
    col_bm.from_mesh(col_obj.data)
    bpy.data.objects.remove(col_obj, do_unlink=True)
    append_bmesh_with_material(obj, col_bm, m["ps_yellow"])

    # 3 crisp front horizontal collar louver slats
    for z_r, y_r in ((22.6, -7.65), (23.7, -7.30), (24.8, -6.92)):
        append_bmesh_with_material(obj, make_box_bmesh((11.8, 0.55, 0.44), (0, y_r, z_r), bevel_mm=0.07), m["ps_yellow"])

    # Dark-grey inner neck socket base + shoulder drum housings at X = ±14.8, Z = 19.0
    append_bmesh_with_material(obj, make_cylinder_bmesh(2.5, 4.0, (0, 0.0, 20.6), segments=24), m["ps_dark_grey"])
    append_bmesh_with_material(obj, make_cylinder_bmesh(3.1, 4.4, (14.8, 0.0, 19.0), rot_deg=(0, 90, 0), segments=24), m["ps_dark_grey"], mirror_x=True)

    finalize_hardops_shading(obj, bevel_width_mm=0.09, smooth_angle_deg=34.0)
    return obj


def _build_backpack(mat_cache: dict[str, Any], col: Any) -> Any:
    """C-24 Wide Trapezoidal Dark-Grey Backpack + Twin Vernier Thrusters + Dual White Beam Saber Hilts.

    Calibrated directly to FULL REAR STANDING (h191_03.jpg)!
    """
    bp_sec = [
        [(-10.4, 0.0, -7.8), (10.4, 0.0, -7.8), (9.2, 6.8, -7.8), (-9.2, 6.8, -7.8)],
        [(-12.2, 0.0, 5.4), (12.2, 0.0, 5.4), (10.8, 7.2, 5.4), (-10.8, 7.2, 5.4)],
        [(-12.6, 0.0, 7.8), (12.6, 0.0, 7.8), (11.0, 6.0, 7.8), (-11.0, 6.0, 7.8)],
    ]
    obj = create_mesh_object("PART_BACKPACK", make_lofted_quad_bmesh(bp_sec), col)
    m = _assign_materials(obj, ["ps_dark_grey", "ps_sensor_black", "ps_white"], mat_cache)

    # Center 3mm shield mount port + upper recessed vent strip
    boolean_op(obj, make_cylinder_bmesh(1.65, 3.6, (0, 6.8, 2.0), rot_deg=(90, 0, 0), segments=22), operation="DIFFERENCE")
    boolean_op(obj, make_box_bmesh((13.0, 1.4, 1.8), (0, 7.1, 6.4)), operation="DIFFERENCE")
    # Twin circular slotted detail caps flanking center port (h191_03.jpg!)
    cap_c = make_cylinder_bmesh(2.75, 1.0, (5.4, 7.05, 2.0), rot_deg=(90, 0, 0), segments=24)
    append_bmesh_with_material(obj, cap_c, m["ps_dark_grey"], mirror_x=True)
    slot_c = make_box_bmesh((4.5, 1.3, 0.50), (5.4, 7.55, 2.0), rot_deg=(0, 32, 0))
    boolean_op(obj, slot_c, operation="DIFFERENCE", mirror_x=True)

    # Twin Prominent Angled Vernier Thruster Nozzles (C-36) with inner core cones!
    for side in (1.0, -1.0):
        noz = make_cylinder_bmesh(3.15, 4.8, (side * 5.0, 4.8, -7.8), rot_deg=(-24, 0, 0), segments=26, radius_top=1.85)
        noz_obj = create_mesh_object("_tmp_noz", noz, col)
        bore = make_cylinder_bmesh(2.45, 4.2, (side * 5.0, 5.4, -8.8), rot_deg=(-24, 0, 0), segments=24, radius_top=1.30)
        boolean_op(noz_obj, bore, operation="DIFFERENCE")
        nbm = bmesh.new()
        nbm.from_mesh(noz_obj.data)
        bpy.data.objects.remove(noz_obj, do_unlink=True)
        append_bmesh_with_material(obj, nbm, m["ps_dark_grey"])
        # Inner dark thruster cone
        cone = make_cylinder_bmesh(0.9, 2.2, (side * 5.0, 4.9, -8.0), rot_deg=(-24, 0, 0), segments=16, radius_top=0.35)
        append_bmesh_with_material(obj, cone, m["ps_sensor_black"])

    # Twin Sleek Diagonal White Beam Saber Hilts (B-8/B-9) canted 15° outward!
    for side in (1.0, -1.0):
        sock = make_cylinder_bmesh(1.85, 4.4, (side * 9.8, 3.8, 6.4), rot_deg=(-11, side * 15, 0), segments=20)
        append_bmesh_with_material(obj, sock, m["ps_dark_grey"])
        hilt = make_cylinder_bmesh(1.28, 17.5, (side * 12.1, 5.5, 14.8), rot_deg=(-11, side * 15, 0), segments=22, radius_top=1.12)
        append_bmesh_with_material(obj, hilt, m["ps_white"])
        # Emitter collar ring + tip cap
        ring = make_cylinder_bmesh(1.42, 1.4, (side * 14.0, 6.9, 21.8), rot_deg=(-11, side * 15, 0), segments=20)
        append_bmesh_with_material(obj, ring, m["ps_white"])
        tip = make_cylinder_bmesh(0.98, 1.8, (side * 14.5, 7.3, 23.4), rot_deg=(-11, side * 15, 0), segments=18, radius_top=0.75)
        append_bmesh_with_material(obj, tip, m["ps_white"])

    finalize_hardops_shading(obj, bevel_width_mm=0.08, smooth_angle_deg=34.0)
    return obj


def build_hg_h191_body_part_hs(part_spec: dict[str, Any], mat_cache: dict[str, Any], col: Any) -> Any | None:
    pid = part_spec["part_id"]
    if pid == "WAIST_CORE":
        return _build_waist_core(part_spec, mat_cache, col)
    if pid == "SKIRT_F_L":
        return _build_front_skirt(1.0, mat_cache, col)
    if pid == "SKIRT_F_R":
        return _build_front_skirt(-1.0, mat_cache, col)
    if pid == "SKIRT_S_L":
        return _build_side_skirt(1.0, mat_cache, col)
    if pid == "SKIRT_S_R":
        return _build_side_skirt(-1.0, mat_cache, col)
    if pid == "TORSO_CORE":
        return _build_torso_core(part_spec, mat_cache, col)
    if pid == "BACKPACK":
        return _build_backpack(mat_cache, col)
    return None
