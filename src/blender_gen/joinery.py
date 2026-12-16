"""Standardized Bandai Gunpla joinery primitives and multi-color runner sprue builder."""

from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector


def axis_to_matrix(position: list[float], axis: list[float]) -> Matrix:
    """Build a 4x4 transform matrix positioned at `position` with local +Z aligned to `axis`."""
    pos = Vector(position)
    z_vec = Vector(axis)
    if z_vec.length < 1e-6:
        z_vec = Vector((0.0, 0.0, 1.0))
    else:
        z_vec.normalize()

    dot = z_vec.dot(Vector((0.0, 0.0, 1.0)))
    if dot > 0.99999:
        rot_mat = Matrix.Identity(4)
    elif dot < -0.99999:
        # Deterministic 180-deg flip around X axis so antiparallel Z connectors stay aligned
        rot_mat = Matrix.Rotation(math.pi, 4, "X")
    else:
        rot_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(z_vec)
        rot_mat = rot_quat.to_matrix().to_4x4()
    return Matrix.Translation(pos) @ rot_mat


def _append_cylinder_bmesh(
    bm: bmesh.types.BMesh,
    radius_bottom: float,
    radius_top: float,
    length: float,
    z_offset: float,
    xf: Matrix,
    segments: int = 20,
) -> None:
    """Create a tapered or straight closed cylinder aligned with local +Z starting at z_offset."""
    local_mat = xf @ Matrix.Translation(Vector((0.0, 0.0, z_offset + length * 0.5)))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius_bottom,
        radius2=radius_top,
        depth=length,
        matrix=local_mat,
    )


def add_connector_to_bmesh(bm: bmesh.types.BMesh, conn: dict[str, Any]) -> bmesh.types.BMesh | None:
    """Add physical Bandai joinery geometry for a connector.

    Returns an optional boolean-subtract BMesh (for socket/slot/polycap cavities)
    or None if the feature is purely additive.
    """
    if not conn.get("generate_geometry", True):
        return None

    kind = conn["kind"]
    if kind in ("gate", "mount"):
        return None

    pos = conn["position_mm"]
    axis = conn.get("axis", [0.0, 0.0, 1.0])
    dia = float(conn.get("diameter_mm") or 2.0)
    length = float(conn.get("length_mm") or 2.5)
    chamfer = float(conn.get("chamfer_mm") or 0.2)
    wall = float(conn.get("wall_mm") or 0.75)
    clearance = float(conn.get("clearance_mm") or 0.06)

    xf = axis_to_matrix(pos, axis)
    rad = dia * 0.5

    if kind == "peg":
        # Main shaft + chamfered insertion tip along +axis
        shaft_len = max(0.2, length - chamfer)
        _append_cylinder_bmesh(bm, rad, rad, shaft_len, 0.0, xf)
        if chamfer > 0.02:
            _append_cylinder_bmesh(
                bm, rad, max(0.15, rad - chamfer * 0.75), chamfer, shaft_len, xf
            )
        return None

    if kind == "tab":
        # Rectangular snap-fit blade tab
        tab_mat = xf @ Matrix.Translation(Vector((0.0, 0.0, length * 0.5)))
        scale_mat = Matrix.Diagonal((dia, dia * 0.65, length, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=tab_mat @ scale_mat)
        return None

    if kind == "socket":
        # Outer reinforced cylindrical boss extending inward (-axis) + inner cavity subtract
        outer_rad = rad + clearance * 0.5 + wall
        inner_rad = rad + clearance * 0.5
        # Boss sits behind the mating surface along -axis
        _append_cylinder_bmesh(bm, outer_rad, outer_rad, length, -length, xf)
        sub_bm = bmesh.new()
        _append_cylinder_bmesh(sub_bm, inner_rad, inner_rad, length + 0.4, -length + 0.15, xf)
        return sub_bm

    if kind == "slot":
        # Rectangular receiving slot pocket along -axis
        sub_bm = bmesh.new()
        slot_mat = xf @ Matrix.Translation(Vector((0.0, 0.0, -length * 0.5 + 0.1)))
        scale_mat = Matrix.Diagonal(
            (dia + clearance, dia * 0.65 + clearance, length + 0.3, 1.0)
        )
        bmesh.ops.create_cube(sub_bm, size=1.0, matrix=slot_mat @ scale_mat)
        return sub_bm

    if kind == "polycap_ball":
        # Neck/joint spherical ball on a short stalk
        stalk_len = max(0.5, length - rad)
        _append_cylinder_bmesh(bm, rad * 0.65, rad * 0.65, stalk_len, 0.0, xf)
        ball_mat = xf @ Matrix.Translation(Vector((0.0, 0.0, stalk_len + rad * 0.6)))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad, matrix=ball_mat)
        return None

    if kind == "polycap_socket":
        # Outer cylindrical housing + spherical ball cavity cut
        outer_rad = rad + wall
        _append_cylinder_bmesh(bm, outer_rad, outer_rad, length, -length * 0.5, xf)
        sub_bm = bmesh.new()
        bmesh.ops.create_uvsphere(
            sub_bm, u_segments=20, v_segments=14, radius=rad + clearance * 0.5, matrix=xf
        )
        # Entry mouth cylinder along +axis
        _append_cylinder_bmesh(
            sub_bm, rad * 0.82, rad * 0.92, length * 0.6, 0.0, xf
        )
        return sub_bm

    return None


def _add_tube_between(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    segments: int = 14,
    mat_index: int = 0,
) -> None:
    """Create a cylindrical/tapered runner bar or gate directly between p0 and p1."""
    vec = p1 - p0
    dist = vec.length
    if dist < 1e-4:
        return
    xf = axis_to_matrix(list(p0), list(vec))
    local_mat = xf @ Matrix.Translation(Vector((0.0, 0.0, dist * 0.5)))
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=r0,
        radius2=r1,
        depth=dist,
        matrix=local_mat,
    )
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            f.material_index = mat_index


def _resolve_zone_mat_index(
    point: Vector,
    color_zones: list[dict[str, Any]],
    mat_key_to_idx: dict[str, int],
) -> int:
    for z in color_zones:
        if (
            z["x_min_mm"] <= point.x <= z["x_max_mm"]
            and z["y_min_mm"] <= point.y <= z["y_max_mm"]
        ):
            return mat_key_to_idx.get(z["material_ref"], 0)
    return 0


def _closest_point_on_segment_2d(pt: Vector, a: Vector, b: Vector) -> tuple[float, Vector]:
    ab = b - a
    len2 = ab.x * ab.x + ab.y * ab.y
    if len2 < 1e-8:
        d = (pt - a).length
        return d, a.copy()
    t = max(0.0, min(1.0, ((pt.x - a.x) * ab.x + (pt.y - a.y) * ab.y) / len2))
    proj = Vector((a.x + ab.x * t, a.y + ab.y * t, 0.0))
    return (pt - proj).length, proj


def build_runner_sprue(
    runner_spec: dict[str, Any],
    part_gate_targets: list[dict[str, Any]],
    mat_cache: dict[str, Any],
    collection: Any,
) -> Any:
    """Build a realistic Bandai runner frame (exact custom rail topology, circular rings, multi-color zones, & gates)."""
    runner_id = runner_spec["runner_id"]
    fw, fh = runner_spec.get("frame_size_mm", [90.0, 65.0])
    origin = Vector(runner_spec.get("origin_offset_mm", [0.0, 0.0, 0.0]))
    outer_r = float(runner_spec.get("outer_rail_diameter_mm", 3.0)) * 0.5
    sub_r = float(runner_spec.get("sub_rail_diameter_mm", 2.0)) * 0.5
    color_zones = runner_spec.get("color_zones", [])
    custom_rails = runner_spec.get("custom_rails", [])
    custom_rings = runner_spec.get("custom_rings", [])
    label_plate = runner_spec.get("label_plate")

    # Material slot list for this runner (index 0 = runner default material)
    mat_keys: list[str] = [runner_spec["material_ref"]]
    for z in color_zones:
        if z["material_ref"] not in mat_keys:
            mat_keys.append(z["material_ref"])
    for rseg in custom_rails:
        mk = rseg.get("material_ref")
        if mk and mk not in mat_keys:
            mat_keys.append(mk)
    for ring in custom_rings:
        mk = ring.get("material_ref")
        if mk and mk not in mat_keys:
            mat_keys.append(mk)
    if label_plate and label_plate.get("material_ref") and label_plate["material_ref"] not in mat_keys:
        mat_keys.append(label_plate["material_ref"])
    for g in part_gate_targets:
        if g["material_ref"] not in mat_keys:
            mat_keys.append(g["material_ref"])
    mat_key_to_idx = {k: i for i, k in enumerate(mat_keys)}

    bm = bmesh.new()
    hw, hh = fw * 0.5, fh * 0.5

    def _uv_to_vec(uv: list[float]) -> Vector:
        return Vector(((float(uv[0]) - 0.5) * fw, (0.5 - float(uv[1])) * fh, 0.0))

    rail_segments: list[tuple[Vector, Vector]] = []

    if custom_rails:
        # Build EXACT Bandai runner topology from normalized (u, v) rail segments!
        endpoints_seen: list[tuple[Vector, float, int]] = []
        for rseg in custom_rails:
            p0 = _uv_to_vec(rseg["p0"])
            p1 = _uv_to_vec(rseg["p1"])
            rad = float(rseg.get("diameter_mm", outer_r * 2.0)) * 0.5
            mk = rseg.get("material_ref")
            midx = mat_key_to_idx[mk] if mk in mat_key_to_idx else _resolve_zone_mat_index((p0 + p1) * 0.5, color_zones, mat_key_to_idx)
            _add_tube_between(bm, p0, p1, rad, rad, segments=12, mat_index=midx)
            rail_segments.append((p0, p1))
            endpoints_seen.append((p0, rad, midx))
            endpoints_seen.append((p1, rad, midx))

        # Smooth rounded junction spheres at rail corners
        added_pts: list[Vector] = []
        for pt, rad, midx in endpoints_seen:
            if any((pt - ap).length < 0.8 for ap in added_pts):
                continue
            added_pts.append(pt)
            ret = bmesh.ops.create_uvsphere(
                bm, u_segments=10, v_segments=6, radius=rad * 1.02, matrix=Matrix.Translation(pt)
            )
            verts = set(ret["verts"])
            for f in bm.faces:
                if all(v in verts for v in f.verts):
                    f.material_index = midx

        # Authentic smooth circular Bandai injection rings (Runners A, B, C!)
        for ring in custom_rings:
            ctr = _uv_to_vec(ring["center"])
            rrad = float(ring.get("radius_mm", 10.0))
            tube_r = float(ring.get("diameter_mm", 3.2)) * 0.5
            mk = ring.get("material_ref")
            midx = mat_key_to_idx[mk] if mk in mat_key_to_idx else _resolve_zone_mat_index(ctr, color_zones, mat_key_to_idx)
            n_ring = 32
            for i in range(n_ring):
                a0 = 2.0 * math.pi * i / n_ring
                a1 = 2.0 * math.pi * (i + 1) / n_ring
                q0 = ctr + Vector((math.cos(a0) * rrad, math.sin(a0) * rrad, 0.0))
                q1 = ctr + Vector((math.cos(a1) * rrad, math.sin(a1) * rrad, 0.0))
                # Overlap endpoints slightly & add junction spheres so ring is silky smooth with zero notches
                t_dir = (q1 - q0).normalized()
                _add_tube_between(bm, q0 - t_dir * 0.35, q1 + t_dir * 0.35, tube_r, tube_r, segments=12, mat_index=midx)
                rail_segments.append((q0, q1))

        # Authentic runner label plate!
        if label_plate:
            tag_pos = _uv_to_vec(label_plate["center"])
            tw, th = [float(v) for v in label_plate.get("size_mm", [18.0, 7.0])]
            mk = label_plate.get("material_ref")
            t_midx = mat_key_to_idx[mk] if mk in mat_key_to_idx else 0
            tag_mat = Matrix.Translation(tag_pos) @ Matrix.Diagonal((tw, th, 1.8, 1.0))
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=tag_mat)
            t_verts = set(ret["verts"])
            for f in bm.faces:
                if all(v in t_verts for v in f.verts):
                    f.material_index = t_midx
        else:
            tag_pos = Vector((-hw + 8.0, hh - 4.0, 0.0))
    else:
        corners = [
            Vector((-hw, -hh, 0.0)),
            Vector((hw, -hh, 0.0)),
            Vector((hw, hh, 0.0)),
            Vector((-hw, hh, 0.0)),
        ]
        n_seg = 4 if color_zones else 1
        for i in range(4):
            c0 = corners[i]
            c1 = corners[(i + 1) % 4]
            rail_segments.append((c0, c1))
            for s in range(n_seg):
                p0 = c0.lerp(c1, s / n_seg)
                p1 = c0.lerp(c1, (s + 1) / n_seg)
                mid = (p0 + p1) * 0.5
                midx = _resolve_zone_mat_index(mid, color_zones, mat_key_to_idx)
                _add_tube_between(bm, p0, p1, outer_r, outer_r, segments=14, mat_index=midx)
            c_midx = _resolve_zone_mat_index(c0, color_zones, mat_key_to_idx)
            ret = bmesh.ops.create_uvsphere(
                bm, u_segments=12, v_segments=8, radius=outer_r * 1.05, matrix=Matrix.Translation(c0)
            )
            verts = set(ret["verts"])
            for f in bm.faces:
                if all(v in verts for v in f.verts):
                    f.material_index = c_midx

        tag_w = max(11.0, len(runner_id) * 3.0 + 4.5)
        tag_pos = Vector((-hw + tag_w * 0.5 + 2.0, hh - 4.0, 0.0))
        tag_mat = Matrix.Translation(tag_pos) @ Matrix.Diagonal((tag_w, 6.5, 1.8, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=tag_mat)
        t_verts = set(ret["verts"])
        for f in bm.faces:
            if all(v in t_verts for v in f.verts):
                f.material_index = 0

    # Connect each part's gate to the NEAREST actual rail/sub-rail segment with a clean short tapered gate!
    gate_tip_records: list[dict[str, Any]] = []
    for gt in part_gate_targets:
        local_tip = gt["gate_world_pos"] - origin
        local_dir = gt["gate_world_axis"].normalized()
        if local_dir.length < 1e-6:
            local_dir = Vector((0.0, -1.0, 0.0))

        gate_r0 = float(gt.get("diameter_mm", 1.2)) * 0.5
        gate_r1 = float(gt.get("tip_diameter_mm", 0.5)) * 0.5
        mat_idx = mat_key_to_idx.get(gt["material_ref"], 0)

        gate_base = Vector((local_tip.x + local_dir.x * 2.2, local_tip.y + local_dir.y * 2.2, 0.0))
        gate_base.x = max(-hw + 1.0, min(hw - 1.0, gate_base.x))
        gate_base.y = max(-hh + 1.0, min(hh - 1.0, gate_base.y))

        _add_tube_between(bm, gate_base, local_tip, gate_r0, gate_r1, segments=12, mat_index=mat_idx)

        best_dist = 1e9
        best_pt = gate_base
        for sa, sb in rail_segments:
            d, proj = _closest_point_on_segment_2d(gate_base, sa, sb)
            if d < best_dist:
                best_dist = d
                best_pt = proj
        if best_dist > 0.2:
            _add_tube_between(bm, best_pt, gate_base, sub_r, sub_r, segments=10, mat_index=mat_idx)

        gate_tip_records.append(
            {
                "part_id": gt["part_id"],
                "connector_id": gt["connector_id"],
                "runner_id": runner_id,
                "tip_world_pos": list(local_tip + origin),
            }
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"MESH_RUNNER_{runner_id}")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"RUNNER_{runner_id}", mesh)
    obj.location = origin
    collection.objects.link(obj)

    for mk in mat_keys:
        mat = mat_cache.get(mk)
        if mat:
            obj.data.materials.append(mat)

    # Add 3D embossed runner letter text object parented to runner tag
    font_curve = bpy.data.curves.new(name=f"TXT_RUNNER_{runner_id}", type="FONT")
    font_curve.body = runner_id
    font_curve.size = 4.2
    font_curve.extrude = 0.35
    font_curve.align_x = "CENTER"
    font_curve.align_y = "CENTER"
    txt_obj = bpy.data.objects.new(f"TAG_RUNNER_{runner_id}", font_curve)
    txt_obj.location = tag_pos + Vector((0.0, 0.0, 1.0))
    txt_obj.parent = obj
    if mat_keys and mat_cache.get(mat_keys[0]):
        txt_obj.data.materials.append(mat_cache[mat_keys[0]])
    collection.objects.link(txt_obj)

    obj["gate_tips_json"] = str(gate_tip_records)
    return obj, gate_tip_records
