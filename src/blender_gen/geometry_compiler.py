"""Kit-agnostic declarative Geometry DSL -> Blender bmesh compiler.

Compiles any `PartSpec` JSON (box, cylinder, cone, sphere, extrude_polygon,
loft_profiles with spline smoothing, tapered_blade for sharp V-fins/wings,
mirror, bevel, boolean add/subtract) plus standardized Bandai joinery connectors
into crisp, auto-smoothed hard-surface Blender meshes and named Empty markers.
"""

from __future__ import annotations

import math
import struct
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from src.blender_gen.joinery import add_connector_to_bmesh, axis_to_matrix
from src.blender_gen.parts.hg_h191_arms_1to1 import build_hg_h191_arms_1to1
from src.blender_gen.parts.hg_h191_body_1to1 import build_hg_h191_body_1to1
from src.blender_gen.parts.hg_h191_body_hs import build_hg_h191_body_part_hs
from src.blender_gen.parts.hg_h191_head_hs import build_hg_h191_head_part_hs
from src.blender_gen.parts.hg_h191_legs_1to1 import build_hg_h191_legs_1to1
from src.blender_gen.parts.hg_h191_limbs_weapons_hs import build_hg_h191_limb_weapon_part_hs
from src.blender_gen.parts.hg_h191_weapons_1to1 import build_hg_h191_weapons_1to1


def _transform_to_matrix(tf: dict[str, Any] | None) -> Matrix:
    if not tf:
        return Matrix.Identity(4)
    loc = Vector(tf.get("location_mm", [0.0, 0.0, 0.0]))
    rot_deg = tf.get("rotation_deg", [0.0, 0.0, 0.0])
    rot = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    sc = tf.get("scale", [1.0, 1.0, 1.0])
    scale_m = Matrix.Diagonal((sc[0], sc[1], sc[2], 1.0))
    return Matrix.Translation(loc) @ rot @ scale_m


def _project_2d_to_3d(pt: list[float], plane: str, offset: float = 0.0) -> Vector:
    u, v = float(pt[0]), float(pt[1])
    if plane == "XY":
        return Vector((u, v, offset))
    if plane == "XZ":
        return Vector((u, offset, v))
    if plane == "YZ":
        return Vector((offset, u, v))
    return Vector((u, v, offset))


def _chaikin_smooth_closed(pts: list[list[float]], iterations: int) -> list[list[float]]:
    """Apply Chaikin corner-cutting subdivision to a closed 2D polygon for silky smooth curves."""
    cur = [[float(p[0]), float(p[1])] for p in pts]
    for _ in range(max(0, iterations)):
        nxt: list[list[float]] = []
        n = len(cur)
        for i in range(n):
            p0 = cur[i]
            p1 = cur[(i + 1) % n]
            q = [0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]]
            r = [0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]]
            nxt.append(q)
            nxt.append(r)
        cur = nxt
    return cur


def _interpolate_loft_sections(
    sections: list[tuple[float, list[list[float]]]], axis_subdiv: int
) -> list[tuple[float, list[list[float]]]]:
    """Insert smooth Catmull-Rom-like intermediate rings along the loft axis."""
    if axis_subdiv <= 0 or len(sections) < 2:
        return sections
    out: list[tuple[float, list[list[float]]]] = []
    n_sec = len(sections)
    steps = axis_subdiv + 1
    for i in range(n_sec - 1):
        z0, p0 = sections[i]
        z1, p1 = sections[i + 1]
        # Neighboring sections for gentle curvature smoothing
        z_prev, p_prev = sections[max(0, i - 1)]
        z_next, p_next = sections[min(n_sec - 1, i + 2)]
        for s in range(steps):
            t = s / steps
            # Catmull-Rom basis weights
            t2 = t * t
            t3 = t2 * t
            w0 = -0.5 * t3 + t2 - 0.5 * t
            w1 = 1.5 * t3 - 2.5 * t2 + 1.0
            w2 = -1.5 * t3 + 2.0 * t2 + 0.5 * t
            w3 = 0.5 * t3 - 0.5 * t2
            zi = z0 * (1.0 - t) + z1 * t
            pts_i: list[list[float]] = []
            for k in range(len(p0)):
                x = w0 * p_prev[k][0] + w1 * p0[k][0] + w2 * p1[k][0] + w3 * p_next[k][0]
                y = w0 * p_prev[k][1] + w1 * p0[k][1] + w2 * p1[k][1] + w3 * p_next[k][1]
                pts_i.append([x, y])
            out.append((zi, pts_i))
    out.append(sections[-1])
    return out


def _build_tapered_blade_bmesh(bm: bmesh.types.BMesh, op_spec: dict[str, Any]) -> None:
    """Build a crisp tapered Gunpla blade (V-fin antenna, fin, wing) with sharp pointed tip."""
    spine_pts = [Vector(p) for p in (op_spec.get("blade_spine") or [[0, 0, 0], [10, 0, 6]])]
    if len(spine_pts) < 2:
        raise ValueError("tapered_blade requires at least 2 blade_spine 3D points")

    w_root = float(op_spec.get("root_width_mm") or 1.6)
    w_tip = float(op_spec.get("tip_width_mm") or 0.16)
    t_root = float(op_spec.get("root_thickness_mm") or 1.0)
    t_tip = float(op_spec.get("tip_thickness_mm") or 0.16)
    cs = op_spec.get("cross_section", "hex")

    # Resample spine densely for smooth taper
    cum_len = [0.0]
    for i in range(len(spine_pts) - 1):
        cum_len.append(cum_len[-1] + (spine_pts[i + 1] - spine_pts[i]).length)
    total_len = max(cum_len[-1], 1e-4)

    rings: list[list[Any]] = []
    for idx, pt in enumerate(spine_pts):
        u = cum_len[idx] / total_len
        # Slightly convex taper near root, sharpening crisply toward tip
        taper = u ** 1.15
        hw = (w_root * (1.0 - taper) + w_tip * taper) * 0.5
        ht = (t_root * (1.0 - taper) + t_tip * taper) * 0.5

        if idx == 0:
            tangent = (spine_pts[1] - spine_pts[0]).normalized()
        elif idx == len(spine_pts) - 1:
            tangent = (spine_pts[-1] - spine_pts[-2]).normalized()
        else:
            tangent = (spine_pts[idx + 1] - spine_pts[idx - 1]).normalized()

        # Frame: `fwd` roughly along -Y (blade thickness normal), `up` roughly perpendicular in XZ (blade height/width)
        ref_fwd = Vector((0.0, -1.0, 0.0))
        if abs(tangent.dot(ref_fwd)) > 0.92:
            ref_fwd = Vector((0.0, 0.0, 1.0))
        up_dir = ref_fwd.cross(tangent).normalized()
        fwd_dir = tangent.cross(up_dir).normalized()

        if cs == "diamond":
            profile_2d = [
                (0.0, hw),
                (ht, 0.0),
                (0.0, -hw),
                (-ht, 0.0),
            ]
        elif cs == "hex":
            # Classic Bandai sharp-beveled V-fin hex cross-section (crisp front ridge + flat rear)
            profile_2d = [
                (0.0, hw),
                (ht * 0.72, hw * 0.55),
                (ht, 0.0),
                (ht * 0.72, -hw * 0.55),
                (0.0, -hw),
                (-ht * 0.78, -hw * 0.65),
                (-ht * 0.78, hw * 0.65),
            ]
        else:
            profile_2d = [
                (ht, hw),
                (ht, -hw),
                (-ht, -hw),
                (-ht, hw),
            ]

        ring = [bm.verts.new(pt + fwd_dir * f_c + up_dir * u_c) for (f_c, u_c) in profile_2d]
        rings.append(ring)

    bm.verts.ensure_lookup_table()
    n_p = len(rings[0])
    # Cap root end
    bm.faces.new(list(reversed(rings[0])))
    # Bridge along spine
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        for k in range(n_p):
            k2 = (k + 1) % n_p
            bm.faces.new([r0[k], r0[k2], r1[k2], r1[k]])

    # Close sharp tip with a razor pointed apex slightly beyond last ring!
    last_tangent = (spine_pts[-1] - spine_pts[-2]).normalized()
    apex = bm.verts.new(spine_pts[-1] + last_tangent * max(0.35, w_tip * 1.4))
    last_ring = rings[-1]
    for k in range(n_p):
        k2 = (k + 1) % n_p
        bm.faces.new([last_ring[k], last_ring[k2], apex])


def _build_op_bmesh(op_spec: dict[str, Any]) -> bmesh.types.BMesh:
    """Compile a single GeometryOp into a standalone BMesh in local coordinates."""
    bm = bmesh.new()
    op_type = op_spec["type"]
    segs = int(op_spec.get("segments", 24))

    if op_type == "box":
        sx, sy, sz = op_spec.get("size_mm") or [4.0, 4.0, 4.0]
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))

    elif op_type == "cylinder":
        r = float(op_spec.get("radius_mm") or 1.5)
        depth = float(op_spec.get("depth_mm") or 3.0)
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r,
            radius2=r,
            depth=depth,
        )

    elif op_type == "cone":
        r1 = float(op_spec.get("radius_bottom_mm") or op_spec.get("radius_mm") or 1.5)
        r2 = float(
            op_spec.get("radius_top_mm")
            if op_spec.get("radius_top_mm") is not None
            else r1 * 0.5
        )
        depth = float(op_spec.get("depth_mm") or 3.0)
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r1,
            radius2=r2,
            depth=depth,
        )

    elif op_type == "sphere":
        r = float(op_spec.get("radius_mm") or 2.0)
        bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(10, segs // 2), radius=r)

    elif op_type == "extrude_polygon":
        pts = op_spec.get("points_2d") or []
        if len(pts) < 3:
            raise ValueError("extrude_polygon requires at least 3 points_2d")
        plane = op_spec.get("plane", "XZ")
        depth = float(op_spec.get("depth_mm") or 1.0)
        center_ext = bool(op_spec.get("center_extrude", True))
        o0 = -depth * 0.5 if center_ext else 0.0
        o1 = depth * 0.5 if center_ext else depth

        v_bot = [bm.verts.new(_project_2d_to_3d(p, plane, o0)) for p in pts]
        v_top = [bm.verts.new(_project_2d_to_3d(p, plane, o1)) for p in pts]
        bm.verts.ensure_lookup_table()
        n = len(pts)
        bm.faces.new(list(reversed(v_bot)))
        bm.faces.new(v_top)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([v_bot[i], v_bot[j], v_top[j], v_top[i]])

    elif op_type == "loft_profiles":
        profiles = op_spec.get("profiles") or []
        if len(profiles) < 2:
            raise ValueError("loft_profiles requires at least 2 profiles")
        loft_axis = op_spec.get("loft_axis", "Z")
        plane_map = {"Z": "XY", "Y": "XZ", "X": "YZ"}
        plane = plane_map[loft_axis]
        prof_subdiv = int(op_spec.get("profile_subdiv", 0))
        axis_subdiv = int(op_spec.get("axis_subdiv", 0))

        raw_sections: list[tuple[float, list[list[float]]]] = []
        n_pts = len(profiles[0]["points_2d"])
        for prof in profiles:
            axis_val = float(
                prof.get("offset_mm", prof.get("z_mm", prof.get("y_mm", prof.get("x_mm", 0.0))))
            )
            pts2d = prof["points_2d"]
            if len(pts2d) != n_pts:
                raise ValueError("All loft_profiles must have identical vertex counts")
            if prof_subdiv > 0:
                pts2d = _chaikin_smooth_closed(pts2d, prof_subdiv)
            raw_sections.append((axis_val, pts2d))

        sections = _interpolate_loft_sections(raw_sections, axis_subdiv)
        rings: list[list[Any]] = []
        n_final = len(sections[0][1])
        for axis_val, pts2d in sections:
            ring = [bm.verts.new(_project_2d_to_3d(p, plane, axis_val)) for p in pts2d]
            rings.append(ring)

        bm.verts.ensure_lookup_table()
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        for r_idx in range(len(rings) - 1):
            r0, r1 = rings[r_idx], rings[r_idx + 1]
            for i in range(n_final):
                j = (i + 1) % n_final
                bm.faces.new([r0[i], r0[j], r1[j], r1[i]])

    elif op_type == "tapered_blade":
        _build_tapered_blade_bmesh(bm, op_spec)

    else:
        raise ValueError(f"Unsupported GeometryOp type: {op_type}")

    # Optional bevel before transform
    bevel_mm = float(op_spec.get("bevel_mm", 0.0))
    if bevel_mm > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_mm,
            offset_type="OFFSET",
            segments=2,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    # Apply op transform
    xf = _transform_to_matrix(op_spec.get("transform"))
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)

    # Optional mirroring (duplicates geometry across symmetry plane)
    for flag, axis_vec in (
        ("mirror_x", Vector((-1.0, 1.0, 1.0))),
        ("mirror_y", Vector((1.0, -1.0, 1.0))),
        ("mirror_z", Vector((1.0, 1.0, -1.0))),
    ):
        if op_spec.get(flag, False):
            dup = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
            dup_verts = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
            mirror_mat = Matrix.Diagonal((axis_vec.x, axis_vec.y, axis_vec.z, 1.0))
            bmesh.ops.transform(bm, matrix=mirror_mat, verts=dup_verts)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _apply_boolean_difference(target_obj: Any, cutter_bm: bmesh.types.BMesh) -> None:
    """Apply a clean Blender Boolean DIFFERENCE modifier using a temporary cutter mesh."""
    bmesh.ops.triangulate(cutter_bm, faces=cutter_bm.faces)
    bmesh.ops.recalc_face_normals(cutter_bm, faces=cutter_bm.faces)

    cutter_mesh = bpy.data.meshes.new("_tmp_cutter_mesh")
    cutter_bm.to_mesh(cutter_mesh)
    cutter_bm.free()

    cutter_obj = bpy.data.objects.new("_tmp_cutter_obj", cutter_mesh)
    bpy.context.scene.collection.objects.link(cutter_obj)

    mod = target_obj.modifiers.new(name="BoolDiff", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter_obj
    if hasattr(mod, "solver"):
        for solver_name in ("EXACT", "MANIFOLD", "FLOAT", "FAST"):
            try:
                mod.solver = solver_name
                break
            except TypeError:
                continue

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = target_obj.evaluated_get(depsgraph)
    new_mesh = bpy.data.meshes.new_from_object(eval_obj)

    old_mesh = target_obj.data
    target_obj.modifiers.remove(mod)
    target_obj.data = new_mesh
    bpy.data.meshes.remove(old_mesh)

    bpy.data.objects.remove(cutter_obj, do_unlink=True)
    bpy.data.meshes.remove(cutter_mesh)


def _merge_bmesh_into(dst_bm: bmesh.types.BMesh, src_bm: bmesh.types.BMesh, mat_idx: int) -> None:
    """Copy all vertices and faces from src_bm into dst_bm with assigned material index."""
    vert_map: dict[int, Any] = {}
    src_bm.verts.ensure_lookup_table()
    for i, v in enumerate(src_bm.verts):
        vert_map[i] = dst_bm.verts.new(v.co)
    for f in src_bm.faces:
        try:
            nf = dst_bm.faces.new([vert_map[v.index] for v in f.verts])
            nf.material_index = mat_idx
        except ValueError:
            pass


def _load_binary_stl_into_bmesh(stl_path: Path, dst_bm: bmesh.types.BMesh, mat_idx: int) -> None:
    """Fast pure-Python binary STL reader importing watertight CAD triangles directly into bmesh."""
    data = stl_path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"Invalid STL file: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_len = 84 + tri_count * 50
    if len(data) < expected_len:
        raise ValueError(f"Truncated binary STL ({len(data)} < {expected_len}): {stl_path}")

    # Deduplicate vertices within this STL body at 1e-4 mm precision for smooth shading
    vcache: dict[tuple[int, int, int], Any] = {}
    offset = 84
    unpack_tri = struct.Struct("<12fH").unpack_from
    for _ in range(tri_count):
        vals = unpack_tri(data, offset)
        offset += 50
        tri_verts = []
        for k in (3, 6, 9):
            x, y, z = vals[k], vals[k + 1], vals[k + 2]
            key = (int(round(x * 10000.0)), int(round(y * 10000.0)), int(round(z * 10000.0)))
            v = vcache.get(key)
            if v is None:
                v = dst_bm.verts.new((x, y, z))
                vcache[key] = v
            tri_verts.append(v)
        if len({tri_verts[0], tri_verts[1], tri_verts[2]}) == 3:
            # Skip microscopic CAD chamfer sliver triangles (< 1e-6 mm^2)
            v0, v1, v2 = tri_verts[0].co, tri_verts[1].co, tri_verts[2].co
            if (v1 - v0).cross(v2 - v0).length * 0.5 < 2e-6:
                continue
            try:
                f = dst_bm.faces.new(tri_verts)
                f.material_index = mat_idx
            except ValueError:
                pass


def compile_part(
    part_spec: dict[str, Any],
    mat_cache: dict[str, Any],
    collection: Any,
    kit_id: str = "",
) -> tuple[Any, dict[str, Any]]:
    """Compile a PartSpec via Blender Native Hard-Surface builder or declarative GeometryOp DSL."""
    part_id = part_spec["part_id"]
    base_mat_key = part_spec["material_ref"]
    cad_entries = part_spec.get("cad_mesh_entries") or []

    # Check if a calibrated Blender-native hard-surface builder is registered for THIS specific kit
    hs_obj = None
    if not cad_entries and kit_id == "h191":
        for fn in (
            build_hg_h191_head_part_hs,
            build_hg_h191_body_1to1,
            build_hg_h191_arms_1to1,
            build_hg_h191_legs_1to1,
            build_hg_h191_weapons_1to1,
            build_hg_h191_body_part_hs,
            build_hg_h191_limb_weapon_part_hs,
        ):
            hs_obj = fn(part_spec, mat_cache, collection)
            if hs_obj is not None:
                break

    if hs_obj is not None:
        obj = hs_obj
    elif cad_entries:
        # High-precision OpenCASCADE B-Rep CAD path
        mat_keys: list[str] = []
        for entry in cad_entries:
            mk = entry["material_ref"]
            if mk not in mat_keys:
                mat_keys.append(mk)
        mat_key_to_idx = {k: i for i, k in enumerate(mat_keys)}

        cad_bm = bmesh.new()
        for entry in cad_entries:
            _load_binary_stl_into_bmesh(Path(entry["stl_path"]), cad_bm, mat_key_to_idx[entry["material_ref"]])

        bmesh.ops.dissolve_degenerate(cad_bm, dist=5e-4, edges=cad_bm.edges)
        tiny_faces = [f for f in cad_bm.faces if f.calc_area() < 1e-6]
        if tiny_faces:
            bmesh.ops.delete(cad_bm, geom=tiny_faces, context="FACES")
        bmesh.ops.recalc_face_normals(cad_bm, faces=cad_bm.faces)
        mesh = bpy.data.meshes.new(f"MESH_{part_id}")
        cad_bm.to_mesh(mesh)
        cad_bm.free()

        obj = bpy.data.objects.new(f"PART_{part_id}", mesh)
        collection.objects.link(obj)
        for mk in mat_keys:
            mat = mat_cache.get(mk)
            if mat:
                obj.data.materials.append(mat)
    else:
        mat_keys = [base_mat_key]
        for op in part_spec.get("geometry_ops", []):
            mo = op.get("material_override")
            if mo and mo not in mat_keys:
                mat_keys.append(mo)
        mat_key_to_idx = {k: i for i, k in enumerate(mat_keys)}

        # 1. Build structural base BMesh, surface-detail BMesh (material_override), and boolean cutters
        main_bm = bmesh.new()
        detail_ops: list[tuple[bmesh.types.BMesh, int]] = []
        subtract_bms: list[bmesh.types.BMesh] = []

        for op in part_spec.get("geometry_ops", []):
            op_bm = _build_op_bmesh(op)
            if op.get("op", "add") == "add":
                mo = op.get("material_override")
                if mo:
                    detail_ops.append((op_bm, mat_key_to_idx[mo]))
                else:
                    _merge_bmesh_into(main_bm, op_bm, mat_key_to_idx[base_mat_key])
                    op_bm.free()
            else:
                subtract_bms.append(op_bm)

        # 2. Add Bandai joinery connector geometry (pegs, sockets, tabs, polycap housings)
        for conn in part_spec.get("connectors", []):
            sub_bm = add_connector_to_bmesh(main_bm, conn)
            if sub_bm is not None:
                subtract_bms.append(sub_bm)

        bmesh.ops.recalc_face_normals(main_bm, faces=main_bm.faces)
        mesh = bpy.data.meshes.new(f"MESH_{part_id}")
        main_bm.to_mesh(mesh)
        main_bm.free()

        obj = bpy.data.objects.new(f"PART_{part_id}", mesh)
        collection.objects.link(obj)
        for mk in mat_keys:
            mat = mat_cache.get(mk)
            if mat:
                obj.data.materials.append(mat)

        # 3. Apply all boolean subtractions cleanly to the structural shell
        for sub_bm in subtract_bms:
            _apply_boolean_difference(obj, sub_bm)

        # 4. Merge surface detail ops (lenses, vents, panel lines) & final topology cleanup
        clean_bm = bmesh.new()
        clean_bm.from_mesh(obj.data)
        for d_bm, m_idx in detail_ops:
            _merge_bmesh_into(clean_bm, d_bm, m_idx)
            d_bm.free()
        bmesh.ops.dissolve_degenerate(clean_bm, dist=1e-4, edges=clean_bm.edges)
        bmesh.ops.recalc_face_normals(clean_bm, faces=clean_bm.faces)
        clean_bm.to_mesh(obj.data)
        clean_bm.free()
        obj.data.update()

    # 5. Hard-surface Bandai shading (skip if already finalized by native hard-surface builder)
    if hs_obj is None:
        smooth_angle_deg = float(part_spec.get("smooth_angle_deg", 34.0))
        if hasattr(obj.data, "polygons"):
            for poly in obj.data.polygons:
                poly.use_smooth = smooth_angle_deg > 0.0
        if smooth_angle_deg > 0.0:
            es = obj.modifiers.new(name="BandaiCrispEdges", type="EDGE_SPLIT")
            es.use_edge_angle = True
            es.split_angle = math.radians(smooth_angle_deg)
            es.use_edge_sharp = True

    obj["bandai_part_id"] = part_id
    obj["display_name"] = part_spec.get("display_name", part_id)
    obj["runner_id"] = part_spec.get("runner_id", "")
    obj["sub_assembly"] = part_spec.get("sub_assembly", "")

    # 6. Create explicit child Empty markers for every connector
    conn_empties: dict[str, Any] = {}
    for conn in part_spec.get("connectors", []):
        cid = conn["id"]
        emp = bpy.data.objects.new(f"CONN_{part_id}_{cid}", None)
        emp.empty_display_type = "ARROWS"
        emp.empty_display_size = 1.6
        emp.matrix_basis = axis_to_matrix(conn["position_mm"], conn.get("axis", [0.0, 0.0, 1.0]))
        emp.parent = obj
        emp["connector_id"] = cid
        emp["connector_kind"] = conn["kind"]
        collection.objects.link(emp)
        conn_empties[cid] = emp

    return obj, conn_empties
