"""Exporters for all 3 target applications:
  1. Rigged Master `.blend`
  2. Web Deployment Bundle (`.glb` + `web_manifest.json`)
  3. Verification still PNG renders + MP4 video manual assembly (post-process HUD overlay)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

from src.blender_gen.compat import configure_render_engine
from src.blender_gen.video_director import compute_objects_bbox


def _frame_camera_on(
    cam_obj: Any,
    target_empty: Any,
    target: Vector,
    azimuth_deg: float,
    elevation_deg: float,
    distance: float,
) -> None:
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    horiz = distance * math.cos(el)
    offset = Vector((horiz * math.sin(az), -horiz * math.cos(az), distance * math.sin(el)))
    target_empty.location = target
    cam_obj.location = target + offset
    bpy.context.view_layer.update()


def render_verification_stills(
    build_info: dict[str, Any],
    out_dir: Path,
    width: int = 960,
    height: int = 720,
) -> list[str]:
    """Render 5 canonical verification views using a dedicated temporary still camera."""
    scene = bpy.context.scene
    configure_render_engine(scene, prefer_eevee=True)
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    renders_dir = out_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    # Create temporary static camera without animation curves so director camera stays intact
    prev_cam = scene.camera
    tmp_target = bpy.data.objects.new("_TMP_STILL_TARGET", None)
    scene.collection.objects.link(tmp_target)
    tmp_cam_data = bpy.data.cameras.new("_TMP_STILL_CAM_DATA")
    tmp_cam_data.lens = 52.0
    tmp_cam_data.clip_start = 0.5
    tmp_cam_data.clip_end = 2000.0
    tmp_cam = bpy.data.objects.new("_TMP_STILL_CAM", tmp_cam_data)
    trk = tmp_cam.constraints.new(type="TRACK_TO")
    trk.target = tmp_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.collection.objects.link(tmp_cam)
    scene.camera = tmp_cam

    asm_mats = build_info.get("assembled_mats", {})
    all_part_objs = list(build_info["part_objs"].values())
    part_objs = [obj for pid, obj in build_info["part_objs"].items() if pid in asm_mats] or all_part_objs
    runner_objs = list(build_info["runner_objs"].values())

    sub_name = bpy.context.scene.get("gunpla_sub_assembly", "head")
    tl = build_info.get(
        "timeline",
        {"exploded_frame": 85, "asm_end": 190, "stand_frame": 196 if sub_name == "full" else 190, "pose_frame": 206},
    )
    stand_frame = tl["stand_frame"]
    beauty_mul = 3.55 if sub_name == "full" else 2.95
    shots = [
        ("01_runners_top.png", 1, runner_objs + all_part_objs, 0.0, 74.0, 2.65),
        ("02_exploded_iso.png", tl["exploded_frame"], part_objs, -32.0, 22.0, 3.30 if sub_name == "full" else 3.10),
        ("03_assembled_front_iso.png", stand_frame, part_objs, -20.0, 7.0, beauty_mul),
        ("04_assembled_rear_iso.png", stand_frame, part_objs, 158.0, 10.0, beauty_mul),
        ("05_rig_posed.png", tl["pose_frame"], part_objs, -24.0, 9.0, beauty_mul + 0.10),
    ]

    rendered_paths: list[str] = []
    for fname, frame, focus_objs, az, el, dist_mul in shots:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        center, _, rad = compute_objects_bbox(focus_objs)
        _frame_camera_on(tmp_cam, tmp_target, center, az, el, rad * dist_mul)
        out_path = renders_dir / fname
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        rendered_paths.append(out_path.as_posix())

    # Render matched transparent-alpha (RGBA) 2D projection views for X-Ray Direct Overlay loop!
    prev_transp = scene.render.film_transparent
    prev_color_mode = scene.render.image_settings.color_mode
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    tmp_cam_data.lens = 85.0  # Telephoto lens matching Dalong.net close-up product photography

    if sub_name == "full":
        upper_objs = [
            o for k, o in build_info["part_objs"].items()
            if k in ("TORSO_CORE", "BACKPACK", "ARM_UPPER_L", "ARM_UPPER_R", "A-3", "B-19", "B-20", "B-21", "A-2", "B-25", "A-1", "PC-1", "WAIST_CORE", "SKIRT_F_L", "SKIRT_F_R")
            or any(k.startswith(pfx) for pfx in ("A-5", "A-6", "A-7", "A-8", "A-9", "A-10", "A-11", "A-12", "A-14", "B-1", "B-5", "B-8", "B-9", "B-13", "B-14", "C-24", "C-31"))
        ]
        proj_shots = [
            ("proj_front_34.png", stand_frame, part_objs, -14.0, 4.0, 4.45),
            ("proj_rear_34.png", stand_frame, part_objs, 166.0, 6.0, 4.45),
            ("proj_upper_34.png", stand_frame, upper_objs or part_objs, -22.0, 6.0, 4.15),
        ]
    else:
        proj_shots = [
            ("proj_front_34.png", 190, part_objs, -26.0, 5.0, 4.45),
            ("proj_front_ortho.png", 190, part_objs, 6.0, 3.0, 4.45),
            ("proj_rear_34.png", 190, part_objs, 140.0, 12.0, 4.45),
        ]
    for fname, frame, focus_objs, az, el, dist_mul in proj_shots:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        center, _, rad = compute_objects_bbox(focus_objs)
        _frame_camera_on(tmp_cam, tmp_target, center, az, el, rad * dist_mul)
        out_path = renders_dir / fname
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        rendered_paths.append(out_path.as_posix())

    scene.render.film_transparent = prev_transp
    scene.render.image_settings.color_mode = prev_color_mode
    scene.render.resolution_x = width
    scene.render.resolution_y = height

    # Restore director camera and clean temporary camera
    scene.camera = prev_cam
    bpy.data.objects.remove(tmp_cam, do_unlink=True)
    bpy.data.cameras.remove(tmp_cam_data)
    bpy.data.objects.remove(tmp_target, do_unlink=True)
    return rendered_paths


def render_runner_orthographic_projections(
    blueprint: dict[str, Any],
    build_info: dict[str, Any],
    out_dir: Path,
) -> list[str]:
    """Render true 0° orthographic top-down RGBA projections of EACH individual runner for Tier-1 validation."""
    scene = bpy.context.scene
    configure_render_engine(scene, prefer_eevee=True)
    renders_dir = out_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)

    prev_cam = scene.camera
    prev_transp = scene.render.film_transparent
    prev_cm = scene.render.image_settings.color_mode
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y

    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.frame_set(1)
    bpy.context.view_layer.update()

    ortho_data = bpy.data.cameras.new("_TMP_RUNNER_ORTHO_DATA")
    ortho_data.type = "ORTHO"
    ortho_data.clip_start = 1.0
    ortho_data.clip_end = 2000.0
    ortho_cam = bpy.data.objects.new("_TMP_RUNNER_ORTHO_CAM", ortho_data)
    scene.collection.objects.link(ortho_cam)
    scene.camera = ortho_cam

    all_runner_objs = build_info["runner_objs"]
    all_part_objs = build_info["part_objs"]
    part_runner_map = {p["part_id"]: p["runner_id"] for p in blueprint.get("parts", [])}

    # Save hide_render state of all runners, parts, and text labels
    tracked = list(all_runner_objs.values()) + list(all_part_objs.values())
    for col_name in ("02_Runners",):
        col = bpy.data.collections.get(col_name)
        if col:
            for o in col.objects:
                if o not in tracked:
                    tracked.append(o)
    saved_hide = {o: o.hide_render for o in tracked}

    rendered: list[str] = []
    for rspec in blueprint.get("runners", []):
        rid = rspec["runner_id"]
        fw, fh = float(rspec["frame_size_mm"][0]), float(rspec["frame_size_mm"][1])
        ox, oy, oz = [float(v) for v in rspec["origin_offset_mm"]]

        # Isolate ONLY this runner & its attached parts
        for o in tracked:
            o.hide_render = True
        if rid in all_runner_objs:
            all_runner_objs[rid].hide_render = False
        txt_obj = bpy.data.objects.get(f"TAG_RUNNER_{rid}") or bpy.data.objects.get(f"TXT_RUNNER_{rid}")
        if txt_obj:
            txt_obj.hide_render = False
        for pid, pobj in all_part_objs.items():
            if part_runner_map.get(pid) == rid:
                pobj.hide_render = False

        # Set exact resolution aspect matching runner frame_size_mm!
        max_dim = max(fw, fh)
        scene.render.resolution_x = max(320, int(round(760 * fw / max_dim)))
        scene.render.resolution_y = max(320, int(round(760 * fh / max_dim)))
        ortho_data.ortho_scale = max(fw, fh) * 1.04
        ortho_cam.location = Vector((ox, oy, oz + 260.0))
        ortho_cam.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        out_path = renders_dir / f"runner_ortho_{rid}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        rendered.append(out_path.as_posix())

        # Also render PARTS-ONLY orthographic projection (hiding runner frame rails) for honest part-shape IoU!
        if rid in all_runner_objs:
            all_runner_objs[rid].hide_render = True
        if txt_obj:
            txt_obj.hide_render = True
        bpy.context.view_layer.update()
        parts_only_path = renders_dir / f"runner_parts_ortho_{rid}.png"
        scene.render.filepath = str(parts_only_path)
        bpy.ops.render.render(write_still=True)

    # Restore visibility & camera
    for o, hval in saved_hide.items():
        o.hide_render = hval
    scene.render.film_transparent = prev_transp
    scene.render.image_settings.color_mode = prev_cm
    scene.render.resolution_x, scene.render.resolution_y = prev_rx, prev_ry
    scene.camera = prev_cam
    bpy.data.objects.remove(ortho_cam, do_unlink=True)
    bpy.data.cameras.remove(ortho_data)
    return rendered


def render_individual_part_cards(
    blueprint: dict[str, Any],
    build_info: dict[str, Any],
    out_dir: Path,
) -> list[str]:
    """Render an isolated 3/4 studio card for EVERY unique Bandai manual part code (used in PiP & part videos)."""
    scene = bpy.context.scene
    configure_render_engine(scene, prefer_eevee=True)
    cards_dir = out_dir / "renders" / "part_cards"
    cards_dir.mkdir(parents=True, exist_ok=True)

    prev_cam = scene.camera
    prev_transp = scene.render.film_transparent
    prev_cm = scene.render.image_settings.color_mode
    prev_rx, prev_ry = scene.render.resolution_x, scene.render.resolution_y

    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = 320
    scene.render.resolution_y = 240
    tl = build_info.get("timeline", {"asm_end": 190})
    scene.frame_set(int(tl["asm_end"]))
    bpy.context.view_layer.update()

    tmp_target = bpy.data.objects.new("_TMP_CARD_TARGET", None)
    scene.collection.objects.link(tmp_target)
    tmp_cam_data = bpy.data.cameras.new("_TMP_CARD_CAM_DATA")
    tmp_cam_data.lens = 58.0
    tmp_cam_data.clip_start = 0.2
    tmp_cam_data.clip_end = 1000.0
    tmp_cam = bpy.data.objects.new("_TMP_CARD_CAM", tmp_cam_data)
    trk = tmp_cam.constraints.new(type="TRACK_TO")
    trk.target = tmp_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.collection.objects.link(tmp_cam)
    scene.camera = tmp_cam

    all_runner_objs = list(build_info["runner_objs"].values())
    all_part_objs = build_info["part_objs"]
    tracked = list(all_runner_objs) + list(all_part_objs.values())
    col_r = bpy.data.collections.get("02_Runners")
    if col_r:
        for o in col_r.objects:
            if o not in tracked:
                tracked.append(o)
    saved_hide = {o: o.hide_render for o in tracked}
    for o in tracked:
        o.hide_render = True

    seen_codes: set[str] = set()
    rendered: list[str] = []
    for pspec in blueprint.get("parts", []):
        code = pspec.get("manual_part_code") or pspec["part_id"]
        if code in seen_codes:
            continue
        seen_codes.add(code)
        pobj = all_part_objs.get(pspec["part_id"])
        if pobj is None:
            continue
        pobj.hide_render = False
        bpy.context.view_layer.update()
        center, size, rad = compute_objects_bbox([pobj])
        rad = max(rad, 2.5)
        # Frame shield/flat YZ parts from +X 3/4 so the emblem & cutout face the viewer cleanly!
        az = 58.0 if pspec.get("sub_assembly") == "shield" else -32.0
        _frame_camera_on(tmp_cam, tmp_target, center, az, 18.0, rad * 4.20)
        out_path = cards_dir / f"{code}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        rendered.append(out_path.as_posix())
        pobj.hide_render = True

    for o, hval in saved_hide.items():
        o.hide_render = hval
    scene.render.film_transparent = prev_transp
    scene.render.image_settings.color_mode = prev_cm
    scene.render.resolution_x, scene.render.resolution_y = prev_rx, prev_ry
    scene.camera = prev_cam
    bpy.data.objects.remove(tmp_cam, do_unlink=True)
    bpy.data.cameras.remove(tmp_cam_data)
    bpy.data.objects.remove(tmp_target, do_unlink=True)
    return rendered


def export_blend_and_glb(
    blueprint: dict[str, Any],
    build_info: dict[str, Any],
    out_dir: Path,
) -> dict[str, str]:
    """Save master `.blend`, export web-optimized `.glb`, and emit `web_manifest.json`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sub = blueprint["kit_meta"]["sub_assembly"]

    blend_path = out_dir / f"{sub}.blend"
    glb_path = out_dir / f"{sub}.glb"

    # Set active frame to completed assembly before saving/exporting
    tl = build_info.get("timeline", {"asm_end": 190, "total_frames": 240, "asm_start": 91})
    bpy.context.scene.frame_set(tl["asm_end"])
    bpy.context.view_layer.update()

    # 1. Save master .blend
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path.resolve()))

    # 2. Export glTF 2.0 (.glb) excluding studio lights/reference sheets for clean web bundle
    # Temporarily hide 01_Reference_Sheets and 05_Studio from export via selection
    bpy.ops.object.select_all(action="DESELECT")
    for col_name in ("02_Runners", "03_Parts", "04_Rig"):
        col = bpy.data.collections.get(col_name)
        if col:
            for obj in col.objects:
                obj.select_set(True)

    gltf_kwargs: dict[str, Any] = {
        "filepath": str(glb_path.resolve()),
        "export_format": "GLB",
        "use_selection": True,
        "export_apply": False,
        "export_materials": "EXPORT",
        "export_extras": True,
        "export_animations": True,
        "export_frame_range": True,
        "export_force_sampling": True,
        "export_nla_strips": False,
    }
    # Filter kwargs against current Blender glTF operator RNA properties for 4.x/5.x safety
    try:
        op_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
        safe_kwargs = {k: v for k, v in gltf_kwargs.items() if k in op_props}
    except Exception:
        safe_kwargs = gltf_kwargs
    bpy.ops.export_scene.gltf(**safe_kwargs)

    # 3. Emit web_manifest.json for Three.js viewer & web deployment
    mats = blueprint.get("materials", {})
    total_f = int(tl.get("total_frames", 240))
    asm_s = int(tl.get("asm_start", 91))
    asm_e = int(tl.get("asm_end", 190))
    web_manifest = {
        "schema_version": "1.0",
        "kit_meta": blueprint["kit_meta"],
        "glb_file": glb_path.name,
        "fps": 30,
        "total_frames": total_f,
        "duration_sec": round(total_f / 30.0, 3),
        "clips": [
            {
                "id": "runner_to_exploded",
                "label": "Runner -> Exploded",
                "frame_start": 1,
                "frame_end": asm_s - 1,
                "time_start_sec": 0.0,
                "time_end_sec": round((asm_s - 1) / 30.0, 3),
            },
            {
                "id": "step_assembly",
                "label": "Step-by-Step Manual Assembly",
                "frame_start": asm_s,
                "frame_end": asm_e,
                "time_start_sec": round((asm_s - 1) / 30.0, 3),
                "time_end_sec": round(asm_e / 30.0, 3),
            },
            {
                "id": "joint_articulation",
                "label": "Joint Articulation",
                "frame_start": asm_e + 1,
                "frame_end": total_f,
                "time_start_sec": round(asm_e / 30.0, 3),
                "time_end_sec": round(total_f / 30.0, 3),
            },
        ],
        "runners": [
            {
                "runner_id": r["runner_id"],
                "display_name": r.get("display_name", f"Runner {r['runner_id']}"),
                "node_name": f"RUNNER_{r['runner_id']}",
                "material_hex": mats.get(r["material_ref"], {}).get("hex", "#CCCCCC"),
                "part_ids": r.get("part_ids", []),
            }
            for r in blueprint.get("runners", [])
        ],
        "parts": [
            {
                "part_id": p["part_id"],
                "display_name": p["display_name"],
                "runner_id": p["runner_id"],
                "node_name": f"PART_{p['part_id']}",
                "material_ref": p["material_ref"],
                "color_hex": mats.get(p["material_ref"], {}).get("hex", "#CCCCCC"),
            }
            for p in blueprint.get("parts", [])
        ],
        "steps": build_info["step_timings"],
        "joints": build_info["joint_records"],
    }
    manifest_path = out_dir / "web_manifest.json"
    manifest_path.write_text(
        json.dumps(web_manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "blend": blend_path.as_posix(),
        "glb": glb_path.as_posix(),
        "web_manifest": manifest_path.as_posix(),
    }
