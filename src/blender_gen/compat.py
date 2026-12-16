"""Blender executable discovery and Blender 4.x/5.x API compatibility helpers."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any


def find_blender_executable() -> Path:
    """Locate Blender CLI executable across PATH and standard Windows install paths."""
    env_override = os.environ.get("BLENDER_EXECUTABLE")
    if env_override and Path(env_override).exists():
        return Path(env_override)

    in_path = shutil.which("blender")
    if in_path:
        return Path(in_path)

    search_roots = [
        Path(r"C:\Program Files\Blender Foundation"),
        Path(r"C:\Program Files (x86)\Steam\steamapps\common\Blender"),
        Path.home() / "AppData" / "Local" / "Programs",
    ]
    candidates: list[Path] = []
    for root in search_roots:
        if root.exists():
            candidates.extend(root.glob("**/blender.exe"))

    if candidates:
        # Prefer newest version directory lexicographically
        candidates.sort(key=lambda p: p.as_posix(), reverse=True)
        return candidates[0]

    raise FileNotFoundError(
        "Blender executable not found. Install via `winget install BlenderFoundation.Blender` "
        "or set BLENDER_EXECUTABLE environment variable."
    )


def set_bsdf_input(bsdf: Any, candidates: list[str], value: Any) -> bool:
    """Set the first matching Principled BSDF input socket across Blender 3.x/4.x/5.x."""
    for name in candidates:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return True
    return False


def configure_render_engine(scene: Any, prefer_eevee: bool = True) -> str:
    """Select an available render engine safely across Blender 4.x and 5.x."""
    enum_items = {
        item.identifier
        for item in scene.render.bl_rna.properties["engine"].enum_items
    }
    if prefer_eevee:
        order = ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"]
    else:
        order = ["CYCLES", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"]

    for eng in order:
        if eng in enum_items:
            scene.render.engine = eng
            if eng == "CYCLES":
                scene.cycles.device = "CPU"
                scene.cycles.samples = 32
            elif hasattr(scene, "eevee"):
                if hasattr(scene.eevee, "taa_render_samples"):
                    scene.eevee.taa_render_samples = 32
            return eng
    return scene.render.engine


def configure_millimeter_scene(scene: Any, fps: int = 30) -> None:
    """Configure Blender scene so 1.0 unit == 1.0 mm with clean 30fps timeline."""
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.fps = fps
    scene.render.fps_base = 1.0


def set_action_slot_if_needed(anim_data: Any, action: Any) -> None:
    """Assign an Action Slot on Blender 4.4+/5.x layered actions if supported."""
    if anim_data is None or action is None:
        return
    if hasattr(action, "slots") and hasattr(anim_data, "action_slot"):
        if len(action.slots) > 0 and anim_data.action_slot is None:
            try:
                anim_data.action_slot = action.slots[0]
            except Exception:
                pass
