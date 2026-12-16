"""Pure Blender Native Hard-Surface Modeling Utilities (HardOps / Boxcutter style in Python).

Provides clean quad-based edge-loop modeling helpers, Subdivision Surface + Edge Crease
control, non-destructive Mirror/Bevel/WeightedNormal modifiers, and Boxcutter-style
Boolean carving — 100% native inside Blender without external CAD dependencies.
"""

from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def create_mesh_object(name: str, bm: bmesh.types.BMesh, collection: Any) -> Any:
    """Finalize a BMesh into a Blender Object linked to `collection`."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"MESH_{name}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def make_lofted_quad_bmesh(
    sections: list[list[tuple[float, float, float]]],
    closed_ring: bool = True,
    cap_start: bool = True,
    cap_end: bool = True,
) -> bmesh.types.BMesh:
    """Create a clean quad-topology lofted BMesh from 3D section rings."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for sec in sections:
        rings.append([bm.verts.new(Vector(p)) for p in sec])
    bm.verts.ensure_lookup_table()

    n_pts = len(rings[0])
    for r_i in range(len(rings) - 1):
        r0, r1 = rings[r_i], rings[r_i + 1]
        count = n_pts if closed_ring else n_pts - 1
        for i in range(count):
            j = (i + 1) % n_pts
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])

    if closed_ring and cap_start and n_pts >= 3:
        bm.faces.new(list(reversed(rings[0])))
    if closed_ring and cap_end and n_pts >= 3:
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_box_bmesh(
    size: tuple[float, float, float],
    loc: tuple[float, float, float] = (0, 0, 0),
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    bevel_mm: float = 0.0,
    bevel_segs: int = 2,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    mat = (
        Matrix.Translation(Vector(loc))
        @ Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel_mm > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_mm,
            offset_type="OFFSET",
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_cylinder_bmesh(
    radius: float,
    depth: float,
    loc: tuple[float, float, float] = (0, 0, 0),
    rot_deg: tuple[float, float, float] = (0, 0, 0),
    segments: int = 28,
    radius_top: float | None = None,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    mat = Matrix.Translation(Vector(loc)) @ Euler(
        [math.radians(a) for a in rot_deg], "XYZ"
    ).to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if radius_top is None else radius_top,
        depth=depth,
        matrix=mat,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_ellipsoid_bmesh(
    radii: tuple[float, float, float],
    loc: tuple[float, float, float] = (0, 0, 0),
    u_segments: int = 40,
    v_segments: int = 24,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    mat = Matrix.Translation(Vector(loc)) @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=u_segments, v_segments=v_segments, radius=1.0, matrix=mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def apply_subsurf_with_creases(
    obj: Any,
    levels: int = 2,
    sharp_angle_deg: float = 42.0,
    crease_val: float = 0.88,
) -> None:
    """Apply Subdivision Surface while keeping hard Bandai armor creases crisp via Edge Crease."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    crease_layer = bm.edges.layers.float.get("crease_edge")
    if crease_layer is None:
        crease_layer = bm.edges.layers.float.new("crease_edge")

    thresh = math.radians(sharp_angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            if ang >= thresh:
                e[crease_layer] = crease_val
        elif len(e.link_faces) == 1:
            e[crease_layer] = 1.0
    bm.to_mesh(obj.data)
    bm.free()

    mod = obj.modifiers.new(name="SubD", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    mod.use_creases = True
    bake_modifiers(obj)


def boolean_op(
    target_obj: Any,
    operand_bm: bmesh.types.BMesh,
    operation: str = "DIFFERENCE",
    mirror_x: bool = False,
) -> None:
    """Boxcutter-style native Blender Boolean (UNION / DIFFERENCE / INTERSECT)."""
    if mirror_x:
        dup = bmesh.ops.duplicate(
            operand_bm,
            geom=list(operand_bm.verts) + list(operand_bm.edges) + list(operand_bm.faces),
        )
        dup_verts = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.transform(
            operand_bm, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=dup_verts
        )

    bmesh.ops.triangulate(operand_bm, faces=operand_bm.faces)
    bmesh.ops.recalc_face_normals(operand_bm, faces=operand_bm.faces)

    op_mesh = bpy.data.meshes.new("_hs_bool_mesh")
    operand_bm.to_mesh(op_mesh)
    operand_bm.free()

    op_obj = bpy.data.objects.new("_hs_bool_obj", op_mesh)
    bpy.context.scene.collection.objects.link(op_obj)

    mod = target_obj.modifiers.new(name=f"HS_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.object = op_obj
    if hasattr(mod, "solver"):
        for s in ("EXACT", "MANIFOLD", "FLOAT", "FAST"):
            try:
                mod.solver = s
                break
            except TypeError:
                continue

    bake_modifiers(target_obj)
    bpy.data.objects.remove(op_obj, do_unlink=True)
    bpy.data.meshes.remove(op_mesh)


def append_bmesh_with_material(target_obj: Any, add_bm: bmesh.types.BMesh, mat_idx: int, mirror_x: bool = False) -> None:
    """Append clean sub-detail geometry directly into target_obj with assigned material slot."""
    if mirror_x:
        dup = bmesh.ops.duplicate(
            add_bm, geom=list(add_bm.verts) + list(add_bm.edges) + list(add_bm.faces)
        )
        dup_verts = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.transform(add_bm, matrix=Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)), verts=dup_verts)
    bmesh.ops.recalc_face_normals(add_bm, faces=add_bm.faces)

    dst = bmesh.new()
    dst.from_mesh(target_obj.data)
    vmap: dict[int, Any] = {}
    add_bm.verts.ensure_lookup_table()
    for i, v in enumerate(add_bm.verts):
        vmap[i] = dst.verts.new(v.co)
    for f in add_bm.faces:
        try:
            nf = dst.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = mat_idx
        except ValueError:
            pass
    add_bm.free()

    bmesh.ops.dissolve_degenerate(dst, dist=2e-4, edges=dst.edges)
    bmesh.ops.recalc_face_normals(dst, faces=dst.faces)
    dst.to_mesh(target_obj.data)
    dst.free()
    target_obj.data.update()


def bake_modifiers(obj: Any) -> None:
    """Evaluate and bake all modifiers cleanly on `obj` without relying on active UI context."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    new_mesh = bpy.data.meshes.new_from_object(eval_obj)
    old_mesh = obj.data
    obj.modifiers.clear()
    obj.data = new_mesh
    bpy.data.meshes.remove(old_mesh)


def finalize_hardops_shading(
    obj: Any,
    bevel_width_mm: float = 0.0,
    bevel_angle_deg: float = 35.0,
    smooth_angle_deg: float = 36.0,
) -> None:
    """Clean degenerate faces, apply optional HardOps angle bevel, and crisp Edge-Split shading."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm, dist=3e-4, edges=bm.edges)
    tiny = [f for f in bm.faces if f.calc_area() < 1e-6]
    if tiny:
        bmesh.ops.delete(bm, geom=tiny, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    if bevel_width_mm > 0.0:
        bev = obj.modifiers.new(name="HardOpsBevel", type="BEVEL")
        bev.width = bevel_width_mm
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(bevel_angle_deg)
        bev.use_clamp_overlap = True
        bake_modifiers(obj)
        # Clean any micro-sliver faces introduced by clamped bevel
        bm2 = bmesh.new()
        bm2.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(bm2, dist=3e-4, edges=bm2.edges)
        tiny2 = [f for f in bm2.faces if f.calc_area() < 1e-6]
        if tiny2:
            bmesh.ops.delete(bm2, geom=tiny2, context="FACES")
        bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        bm2.to_mesh(obj.data)
        bm2.free()

    for poly in obj.data.polygons:
        poly.use_smooth = True

    es = obj.modifiers.new(name="BandaiCrispEdges", type="EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(smooth_angle_deg)
    es.use_edge_sharp = True
    obj.data.update()
