"""Blender 5.3 Builder: Compile 1:1 Bandai CAD Individual Runner Part Preview GLB (`runner_meshes.glb`).

Reads `data/kits/<grade>/<kit_id>/runner_part_meshes_spec.json` and builds a
beveled, hard-surface 3D Gunpla mesh (`RPART_*`) for EVERY SINGLE PART on EVERY
runner, with exact outer silhouette, interior holes, stepped panel-line relief,
and true Bandai molded plastic PBR material (including clear translucent shaders).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]


def _hex_to_rgba(hx: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hx.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    # Convert sRGB -> linear for accurate Blender PBR shading
    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (_lin(r), _lin(g), _lin(b), alpha)


def _get_or_create_mat(cache: dict[tuple[str, bool], Any], hx: str, is_clear: bool) -> Any:
    key = (hx.upper(), bool(is_clear))
    if key in cache:
        return cache[key]
    mat = bpy.data.materials.new(name=f"MAT_{hx.lstrip('#')}_{'CLR' if is_clear else 'PS'}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = _hex_to_rgba(hx, 1.0)
        if is_clear:
            bsdf.inputs["Roughness"].default_value = 0.12
            if "Transmission Weight" in bsdf.inputs:
                bsdf.inputs["Transmission Weight"].default_value = 0.65
            bsdf.inputs["Alpha"].default_value = 0.68
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
        else:
            bsdf.inputs["Roughness"].default_value = 0.30
            bsdf.inputs["Metallic"].default_value = 0.05
    cache[key] = mat
    return mat


def _build_extruded_curve_mesh(
    name: str,
    polys: list[dict[str, Any]],
    w_mm: float,
    h_mm: float,
    extrude_half: float,
    bevel_depth: float,
    z_offset: float,
    mat: Any,
) -> bpy.types.Object | None:
    """Create a 2D filled curve with outer + hole splines, extrude & bevel, convert to clean mesh."""
    if not polys:
        return None
    cdata = bpy.data.curves.new(name=f"CRV_{name}", type="CURVE")
    cdata.dimensions = "2D"
    cdata.fill_mode = "BOTH"
    cdata.extrude = extrude_half
    cdata.bevel_depth = bevel_depth
    cdata.bevel_resolution = 1

    added = 0
    for pg in polys:
        outer = pg.get("outer", [])
        if len(outer) < 3:
            continue
        sp = cdata.splines.new("POLY")
        sp.points.add(len(outer) - 1)
        for i, (nx, ny) in enumerate(outer):
            # Center in X/Y; flip Y so top of manual diagram (+Y in Three.js view) is UP!
            px = (nx - 0.5) * w_mm
            py = (0.5 - ny) * h_mm
            sp.points[i].co = (px, py, 0.0, 1.0)
        sp.use_cyclic_u = True
        added += 1

        for hole in pg.get("holes", []):
            if len(hole) < 3:
                continue
            hsp = cdata.splines.new("POLY")
            hsp.points.add(len(hole) - 1)
            for i, (nx, ny) in enumerate(hole):
                px = (nx - 0.5) * w_mm
                py = (0.5 - ny) * h_mm
                hsp.points[i].co = (px, py, 0.0, 1.0)
            hsp.use_cyclic_u = True

    if added == 0:
        bpy.data.curves.remove(cdata)
        return None

    obj = bpy.data.objects.new(name, cdata)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, z_offset)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    # Crisp hard-surface Gunpla shading
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def build_runner_preview_glb(grade: str, kit_id: str) -> Path:
    spec_path = ROOT / "data" / "kits" / grade / kit_id / "runner_part_meshes_spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat_cache: dict[tuple[str, bool], Any] = {}

    created_count = 0
    for p in spec["parts"]:
        pname = p["preview_node"]
        w_mm = float(p["w_mm"])
        h_mm = float(p["h_mm"])
        depth = float(p["depth_mm"])
        hx = p["hex"]
        is_clr = bool(p.get("clear", False))
        mat = _get_or_create_mat(mat_cache, hx, is_clr)

        bevel = min(0.35, depth * 0.12)
        main_obj = _build_extruded_curve_mesh(
            pname,
            p["polys"],
            w_mm,
            h_mm,
            extrude_half=depth * 0.42,
            bevel_depth=bevel,
            z_offset=0.0,
            mat=mat,
        )
        if main_obj is None:
            continue

        # Add raised front-face panel-line relief step for authentic 3D Gunpla depth!
        relief_polys = p.get("relief_polys", [])
        if relief_polys:
            rel_obj = _build_extruded_curve_mesh(
                f"{pname}_rel",
                relief_polys,
                w_mm,
                h_mm,
                extrude_half=depth * 0.16,
                bevel_depth=bevel * 0.65,
                z_offset=depth * 0.42,
                mat=mat,
            )
            if rel_obj is not None:
                bpy.ops.object.select_all(action="DESELECT")
                main_obj.select_set(True)
                rel_obj.select_set(True)
                bpy.context.view_layer.objects.active = main_obj
                bpy.ops.object.join()

        # Center mesh cleanly at local origin so Three.js Part Preview orbits smoothly
        bpy.ops.object.select_all(action="DESELECT")
        main_obj.select_set(True)
        bpy.context.view_layer.objects.active = main_obj
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        main_obj.location = (0.0, 0.0, 0.0)
        # Rotate +90° around X? Wait: Blender XY (Z-up) -> glTF exports Blender Y as -Z and Z as +Y!
        # Rotate +90° around X in Blender so the part's flat front faces +Z (directly toward Three.js camera!)
        # and its manual UP (+Y in Blender) becomes +Z in Blender -> +Y (UP) in Three.js!
        main_obj.rotation_euler = (1.57079632679, 0.0, 0.0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        created_count += 1

    out_glb = ROOT / "outputs" / grade / kit_id / "runner_meshes.glb"
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    # Export standard glTF 2.0 binary (no Draco extension) so browser GLTFLoader decodes with zero external WASM!
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_draco_mesh_compression_enable=False,
        export_materials="EXPORT",
    )
    sz_mb = out_glb.stat().st_size / (1024 * 1024)
    print(f"[RUNNER_PREVIEW_GLB] Built {created_count} 1:1 beveled part meshes -> {out_glb} ({sz_mb:.2f} MB)")
    return out_glb


if __name__ == "__main__":
    kits = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["hg/h192", "hg/wmh26"]
    for k in kits:
        g, kid = k.split("/")
        build_runner_preview_glb(g, kid)
