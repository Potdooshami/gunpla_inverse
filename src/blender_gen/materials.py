"""Bandai PBR material compiler for Blender & glTF 2.0 export."""

from __future__ import annotations

from typing import Any

import bpy

from src.blender_gen.compat import set_bsdf_input


def hex_to_linear_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Convert sRGB #RRGGBB hex string into linear RGBA for Blender Principled BSDF."""
    s = hex_color.lstrip("#")
    if len(s) != 6:
        return (0.8, 0.8, 0.8, alpha)
    r, g, b = (int(s[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def srgb_to_linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def build_material_library(materials_dict: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Create Blender PBR materials from resolved KitBlueprint.materials dict."""
    created: dict[str, Any] = {}
    for mat_key, spec in materials_dict.items():
        mat_name = f"MAT_{mat_key}"
        mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()

        output = nodes.new(type="ShaderNodeOutputMaterial")
        output.location = (300, 0)

        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
        bsdf.location = (0, 0)
        links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

        rgba = hex_to_linear_rgba(spec.get("hex", "#CCCCCC"))
        plastic_type = spec.get("plastic_type", "PS")
        transmission = float(spec.get("transmission", 0.0))

        # Apply subtle crevice Ambient Occlusion ("Gundam Panel-Line Accent") on opaque PS plastics
        # so 0.14 mm carved CAD panel grooves, louvers, and mouth slits catch crisp dark shading!
        if plastic_type == "PS" and transmission <= 0.0:
            ao_node = nodes.new(type="ShaderNodeAmbientOcclusion")
            ao_node.location = (-420, 120)
            ao_node.samples = 16
            ao_node.inputs["Distance"].default_value = 1.6
            ao_node.inputs["Color"].default_value = rgba

            # Darken crevices smoothly via ColorRamp -> Mix Multiply
            ramp = nodes.new(type="ShaderNodeValToRGB")
            ramp.location = (-240, 260)
            ramp.color_ramp.elements[0].position = 0.22
            ramp.color_ramp.elements[0].color = (0.14, 0.15, 0.17, 1.0)
            ramp.color_ramp.elements[1].position = 0.88
            ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
            links.new(ao_node.outputs["AO"], ramp.inputs["Fac"])

            mix = nodes.new(type="ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.location = (-160, 40)
            mix.inputs["Factor"].default_value = 0.72
            mix.inputs["A"].default_value = rgba
            links.new(ramp.outputs["Color"], mix.inputs["B"])
            links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            set_bsdf_input(bsdf, ["Base Color"], rgba)

        set_bsdf_input(bsdf, ["Roughness"], float(spec.get("roughness", 0.32)))
        set_bsdf_input(bsdf, ["Metallic"], float(spec.get("metallic", 0.0)))

        subsurface = float(spec.get("subsurface", 0.0))
        if subsurface > 0.0:
            set_bsdf_input(bsdf, ["Subsurface Weight", "Subsurface"], subsurface)
            set_bsdf_input(bsdf, ["Subsurface Scale"], 0.15)

        if transmission > 0.0:
            set_bsdf_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
            set_bsdf_input(bsdf, ["IOR"], 1.52)
            # Keep slight alpha transparency for glTF 2.0 / EEVEE translucent clear parts
            set_bsdf_input(bsdf, ["Alpha"], max(0.38, 1.0 - transmission * 0.55))
            if hasattr(mat, "blend_method"):
                try:
                    mat.blend_method = "BLEND"
                except Exception:
                    pass

        # Subtle specular sheen characteristic of Bandai injection-molded PS plastic
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], 0.18 if spec.get("plastic_type") == "PS" else 0.0)
        set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.22)

        created[mat_key] = mat
    return created
