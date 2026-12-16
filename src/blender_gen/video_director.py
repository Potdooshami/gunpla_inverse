"""Automated Video Instruction Manual Director (Application #3).

Sets up neutral studio 3-point lighting, seamless backdrop, automated step-tracking
camera choreography, renders frame sequence, and composites Bandai-manual-style
HUD overlays (step badge, part ID callout, progress bar) into an MP4 video manual.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

from src.blender_gen.compat import configure_render_engine


def compute_objects_bbox(objs: list[Any]) -> tuple[Vector, Vector, float]:
    """Return (center, size, radius) of world-space bounding box across mesh objects."""
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    found = False
    for obj in objs:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
            found = True
    if not found:
        return Vector((0.0, 0.0, 0.0)), Vector((20.0, 20.0, 20.0)), 15.0
    center = (mins + maxs) * 0.5
    size = maxs - mins
    radius = max(size.length * 0.5, 4.0)
    return center, size, radius


def setup_studio_environment() -> tuple[Any, Any]:
    """Create 3-point studio lighting, neutral world backdrop, and a tracked director camera."""
    scene = bpy.context.scene
    col_studio = bpy.data.collections.get("05_Studio")
    if col_studio is None:
        col_studio = bpy.data.collections.new("05_Studio")
        scene.collection.children.link(col_studio)

    # Medium-cool studio backdrop: bright enough for product look, crisp contrast for white Gunpla armor
    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    wnodes = world.node_tree.nodes
    wlinks = world.node_tree.links
    wnodes.clear()
    bg = wnodes.new(type="ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.26, 0.30, 0.36, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    wout = wnodes.new(type="ShaderNodeOutputWorld")
    wlinks.new(bg.outputs["Background"], wout.inputs["Surface"])

    # 3-Point Area Lights scaled for millimeter scene (1 unit = 1 mm); rescaled dynamically in choreograph_video_manual
    lights_cfg = [
        ("Key_Light", (52.0, -78.0, 82.0), 42000.0, 34.0, (1.0, 0.99, 0.96)),
        ("Fill_Light", (-68.0, -52.0, 42.0), 20000.0, 50.0, (0.92, 0.95, 1.0)),
        ("Rim_Light", (8.0, 76.0, 62.0), 28000.0, 30.0, (0.97, 0.99, 1.0)),
    ]
    for lname, loc, energy, size, color in lights_cfg:
        ldata = bpy.data.lights.new(name=lname, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        lobj.location = Vector(loc)
        direction = Vector((0.0, 0.0, 8.0)) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col_studio.objects.link(lobj)

    # Camera target empty & tracked camera
    target_empty = bpy.data.objects.new("CAM_TARGET", None)
    target_empty.location = Vector((0.0, 0.0, 8.0))
    col_studio.objects.link(target_empty)

    cam_data = bpy.data.cameras.new("CAM_DIRECTOR_DATA")
    cam_data.lens = 52.0
    cam_data.clip_start = 0.5
    cam_data.clip_end = 2000.0
    cam_obj = bpy.data.objects.new("CAM_DIRECTOR", cam_data)
    cam_obj.location = Vector((35.0, -45.0, 28.0))
    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    col_studio.objects.link(cam_obj)
    scene.camera = cam_obj

    return cam_obj, target_empty


def rescale_studio_lights(center: Vector, radius: float) -> None:
    """Dynamically rescale 3-point studio lights to match assembled subject scale (25mm Head -> 125mm HG -> 300mm PG)."""
    scale = max(1.0, radius / 15.0)
    base_cfg = {
        "Key_Light": (Vector((52.0, -78.0, 74.0)), 42000.0, 34.0),
        "Fill_Light": (Vector((-68.0, -52.0, 34.0)), 20000.0, 50.0),
        "Rim_Light": (Vector((8.0, 76.0, 54.0)), 28000.0, 30.0),
    }
    for lname, (offset, energy, size) in base_cfg.items():
        lobj = bpy.data.objects.get(lname)
        if lobj is None or lobj.type != "LIGHT":
            continue
        lobj.location = center + offset * scale
        lobj.data.energy = energy * (scale ** 2)
        lobj.data.size = size * scale
        direction = center - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _spherical_offset(azimuth_deg: float, elevation_deg: float, distance: float) -> Vector:
    """Azimuth 0 = -Y (front), +90 = +X (right side of viewer)."""
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    horiz = distance * math.cos(el)
    x = horiz * math.sin(az)
    y = -horiz * math.cos(az)
    z = distance * math.sin(el)
    return Vector((x, y, z))


def _safe_framing_dist(
    size: Vector,
    radius: float,
    elevation_deg: float = 14.0,
    lens_mm: float = 52.0,
    margin_v: float = 1.50,
    margin_h: float = 1.38,
) -> float:
    """Compute exact 16:9 perspective camera distance so bounding box never clips HUD or edges."""
    # Blender default full-frame sensor is 36mm wide; for 16:9 vertical height is 20.25mm
    tan_v = (20.25 * 0.5) / max(lens_mm, 1.0)
    tan_h = (36.0 * 0.5) / max(lens_mm, 1.0)
    el_rad = math.radians(abs(elevation_deg))
    # Projected vertical & horizontal half-extents as seen from elevation angle
    half_v = max(
        (size.z * math.cos(el_rad) + max(size.x, size.y) * math.sin(el_rad)) * 0.5,
        radius * 0.62,
    )
    half_h = max(max(size.x, size.y) * 0.55, radius * 0.62)
    dist_v = (half_v / tan_v) * margin_v
    dist_h = (half_h / tan_h) * margin_h
    return max(dist_v, dist_h, 45.0)


def choreograph_video_manual(
    blueprint: dict[str, Any],
    build_info: dict[str, Any],
    cam_obj: Any,
    target_empty: Any,
    out_dir: Path,
) -> dict[str, Any]:
    """Keyframe CAM_DIRECTOR and CAM_TARGET across the manual timeline and write video_script.json."""
    scene = bpy.context.scene
    part_objs_map = build_info["part_objs"]
    all_part_objs = list(part_objs_map.values())
    asm_mats = build_info.get("assembled_mats", {})
    part_objs = [o for pid, o in part_objs_map.items() if pid in asm_mats] or all_part_objs
    runner_objs = list(build_info["runner_objs"].values())
    step_timings = build_info["step_timings"]
    tl = build_info.get(
        "timeline",
        {"runner_end": 40, "exploded_frame": 85, "asm_start": 91, "asm_end": 190, "stand_frame": 196, "pose_frame": 206, "total_frames": 240},
    )
    total_frames = int(tl["total_frames"])

    # Measure key framing bboxes at canonical frames
    scene.frame_set(1)
    bpy.context.view_layer.update()
    run_center, run_size, run_rad = compute_objects_bbox(runner_objs + all_part_objs)

    scene.frame_set(tl["exploded_frame"])
    bpy.context.view_layer.update()
    exp_center, exp_size, exp_rad = compute_objects_bbox(part_objs)

    scene.frame_set(tl["asm_end"])
    bpy.context.view_layer.update()
    asm_center, asm_size, asm_rad = compute_objects_bbox(part_objs)
    rescale_studio_lights(asm_center, asm_rad)
    lens_mm = float(cam_obj.data.lens)
    cam_obj.data.clip_end = max(3500.0, run_rad * 20.0, asm_rad * 45.0)

    def key_cam(frame: int, target: Vector, az: float, el: float, dist: float) -> None:
        target_empty.location = target
        target_empty.keyframe_insert(data_path="location", frame=frame)
        cam_obj.location = target + _spherical_offset(az, el, dist)
        cam_obj.keyframe_insert(data_path="location", frame=frame)

    # 1. Runner overview — frame ALL 5 runners (A, B, C, PC-002, SB-13) 100% inside 16:9 HUD margins!
    run_dist_1 = _safe_framing_dist(run_size, run_rad, 68.0, lens_mm, margin_v=1.32, margin_h=1.22)
    run_dist_2 = _safe_framing_dist(run_size, run_rad, 62.0, lens_mm, margin_v=1.30, margin_h=1.22)
    key_cam(1, run_center, -6.0, 68.0, run_dist_1)
    key_cam(tl["runner_end"], run_center, 6.0, 62.0, run_dist_2)

    # 2. Gate detach -> Exploded view
    exp_dist = _safe_framing_dist(exp_size, exp_rad, 20.0, lens_mm, margin_v=1.42, margin_h=1.32)
    key_cam(tl["exploded_frame"], exp_center, -26.0, 20.0, exp_dist)

    segments: list[dict[str, Any]] = [
        {
            "type": "runner_overview",
            "frame_start": 1,
            "frame_end": tl["runner_end"],
            "badge": "RUNNERS",
            "caption": f"{blueprint['kit_meta']['name']} — 1:1 Runner Inspection",
            "highlight_parts": list(part_objs_map.keys()),
        },
        {
            "type": "detach",
            "frame_start": tl["runner_end"] + 1,
            "frame_end": tl["asm_start"] - 1,
            "badge": "PREPARE",
            "caption": "Detach 1:1 parts cleanly from runner gates",
            "highlight_parts": list(part_objs_map.keys()),
        },
    ]

    # 3. Step-by-step assembly closeups zooming into each active Bandai manual sub-assembly!
    stages = blueprint["kit_meta"].get("sub_assembly_stages") or {}
    prev_cam_az = -28.0
    prev_cam_frame = tl["exploded_frame"]
    for st in step_timings:
        cam_ang = st.get("camera_angle_deg") or [-22.0, 14.0]
        az, el = float(cam_ang[0]), float(cam_ang[1])
        focus_ids = st.get("focus_part_ids")
        if stages and focus_ids:
            scene.frame_set(st["frame_end"])
            bpy.context.view_layer.update()
            focus_objs = [part_objs_map[fid] for fid in focus_ids if fid in part_objs_map and part_objs_map[fid].scale.x > 0.5]
            if focus_objs:
                f_center, f_size, f_rad = compute_objects_bbox(focus_objs)
                f_rad = max(f_rad, 16.0)
            else:
                f_center, f_size, f_rad = asm_center, asm_size, asm_rad
            f_dist = _safe_framing_dist(f_size, f_rad, el, lens_mm, margin_v=1.55, margin_h=1.45)
            # Prevent camera from cutting straight through the model on front<->rear azimuth flips!
            d_az = ((az - prev_cam_az + 180.0) % 360.0) - 180.0
            if abs(d_az) > 85.0 and st["frame_start"] - prev_cam_frame >= 2:
                mid_f = (prev_cam_frame + st["frame_start"]) // 2
                mid_az = prev_cam_az + d_az * 0.5
                key_cam(mid_f, f_center, mid_az, max(el, 16.0), f_dist * 1.12)
            key_cam(st["frame_start"], f_center, az, el, f_dist * 1.04)
            key_cam(st["frame_end"], f_center, az + 4.0, el - 1.0, f_dist)
            prev_cam_az = az + 4.0
            prev_cam_frame = st["frame_end"]
        else:
            s_dist = _safe_framing_dist(asm_size, asm_rad, el, lens_mm, margin_v=1.48, margin_h=1.35)
            key_cam(st["frame_start"], asm_center, az, el, s_dist * 1.04)
            key_cam(st["frame_end"], asm_center, az + 8.0, el - 2.0, s_dist)

        sub_lbl = st.get("sub_step")
        badge = f"STEP {sub_lbl}" if sub_lbl else f"STEP {st['step_index']:02d}"
        segments.append(
            {
                "type": "assemble_step",
                "step_index": st["step_index"],
                "frame_start": st["frame_start"],
                "frame_end": st["frame_end"],
                "badge": badge,
                "caption": f"{st['child_part_id']} -> {st['parent_part_id']} | {st['title']}",
                "highlight_parts": [st["child_part_id"], st["parent_part_id"]],
            }
        )

    # 4. Hero Articulation & Turnaround showcase — full head-to-toe framing with zero clipping!
    hero_dist = _safe_framing_dist(asm_size, asm_rad, 10.0, lens_mm, margin_v=1.48, margin_h=1.35)
    key_cam(tl["stand_frame"], asm_center, -20.0, 10.0, hero_dist)
    key_cam(tl["pose_frame"], asm_center, -26.0, 10.0, hero_dist * 1.04)
    key_cam(total_frames, asm_center, 18.0, 10.0, hero_dist)

    sub_asm = blueprint["kit_meta"]["sub_assembly"]
    art_caption = (
        "Full-Body 14-Joint Articulation & Hero Pose"
        if sub_asm == "full"
        else "Joint Articulation Test (Neck Ball Joint)"
    )
    segments.append(
        {
            "type": "articulation",
            "frame_start": tl["asm_end"] + 1,
            "frame_end": total_frames,
            "badge": "COMPLETE",
            "caption": art_caption,
            "highlight_parts": [j["child_part_id"] for j in build_info["joint_records"]],
        }
    )

    script = {
        "kit_id": f"{blueprint['kit_meta']['grade']}/{blueprint['kit_meta']['kit_id']}",
        "kit_name": blueprint["kit_meta"]["name"],
        "sub_assembly": blueprint["kit_meta"]["sub_assembly"],
        "fps": 30,
        "resolution": [1280, 720],
        "total_frames": total_frames,
        "segments": segments,
    }
    script_path = out_dir / "video_script.json"
    script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    return script


def render_video_frames(out_dir: Path, frame_step: int = 2, width: int = 1280, height: int = 720) -> Path:
    """Render director camera animation frames headlessly into `out_dir/video_frames/`."""
    scene = bpy.context.scene
    configure_render_engine(scene, prefer_eevee=True)
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.frame_step = frame_step

    frames_dir = out_dir / "video_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale PNGs from previous frame_step/resolution runs
    for old_png in frames_dir.glob("frame_*.png"):
        try:
            old_png.unlink()
        except OSError:
            pass
    scene.render.filepath = str(frames_dir / "frame_")
    bpy.ops.render.render(animation=True)
    scene.frame_step = 1
    return frames_dir
