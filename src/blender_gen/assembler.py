"""Kit-agnostic Gunpla Assembly, Animation, and Rigid-Bone Rigging Compiler.

Builds:
  - 01_Reference_Sheets: calibrated orthographic reference images from CV stage
  - 02_Runners: single-color & System Injection multi-color sprues with exact gates
  - 03_Parts: compiled meshes + CONN_* Empty markers
  - 04_Rig: Armature with JNT_* bones, Limit Rotation constraints, and rigid bone parenting
  - 240-frame master timeline:
      Frames   1- 40: Runner View (all parts attached to runner gates)
      Frames  41- 90: Gate Detachment -> Manual Exploded View
      Frames  91-190: Step-by-Step Bandai Manual Snap-Fit Assembly
      Frames 191-240: Joint Articulation Showcase (rigid posing within joint limits)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Matrix, Vector

from src.blender_gen.compat import configure_millimeter_scene
from src.blender_gen.geometry_compiler import compile_part
from src.blender_gen.joinery import axis_to_matrix, build_runner_sprue
from src.blender_gen.materials import build_material_library


def _get_or_create_collection(name: str, parent: Any = None) -> Any:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _topological_sort_steps(steps: list[dict[str, Any]], root_part_id: str) -> list[dict[str, Any]]:
    """Sort assembly steps in manual step_index order while guaranteeing parent-before-child."""
    ordered: list[dict[str, Any]] = []
    assembled = {root_part_id}
    remaining = sorted(steps, key=lambda s: s["step_index"])
    guard = len(remaining) * 2 + 5
    while remaining and guard > 0:
        guard -= 1
        progressed = False
        next_rem = []
        for st in remaining:
            if st["parent_part_id"] in assembled:
                ordered.append(st)
                assembled.add(st["child_part_id"])
                progressed = True
            else:
                next_rem.append(st)
        remaining = next_rem
        if not progressed:
            raise ValueError(
                f"Disconnected assembly graph; remaining steps cannot reach root '{root_part_id}': "
                f"{[s['child_part_id'] for s in remaining]}"
            )
    return ordered


def _compute_assembled_transforms(
    part_specs: dict[str, dict[str, Any]],
    ordered_steps: list[dict[str, Any]],
    root_part_id: str,
    root_world_offset_mm: list[float] | None = None,
) -> tuple[dict[str, Matrix], dict[str, Matrix]]:
    """Compute exact assembled and exploded world matrices for every part."""
    root_mat = Matrix.Translation(Vector(root_world_offset_mm or [0.0, 0.0, 0.0]))
    assembled_mats: dict[str, Matrix] = {root_part_id: root_mat}
    exploded_mats: dict[str, Matrix] = {root_part_id: root_mat}

    flip_x_pi = Matrix.Rotation(math.pi, 4, "X")

    for st in ordered_steps:
        p_id = st["parent_part_id"]
        c_id = st["child_part_id"]
        p_conn_spec = next(c for c in part_specs[p_id]["connectors"] if c["id"] == st["parent_connector_id"])
        c_conn_spec = next(c for c in part_specs[c_id]["connectors"] if c["id"] == st["child_connector_id"])

        m_p_conn = axis_to_matrix(p_conn_spec["position_mm"], p_conn_spec.get("axis", [0.0, 0.0, 1.0]))
        m_c_conn = axis_to_matrix(c_conn_spec["position_mm"], c_conn_spec.get("axis", [0.0, 0.0, 1.0]))
        align_rot = Euler([math.radians(a) for a in st.get("align_rotation_deg", [0.0, 0.0, 0.0])], "XYZ").to_matrix().to_4x4()

        # M_child_world = M_parent_world @ M_p_conn @ FlipX(pi) @ AlignRot @ inv(M_c_conn)
        # Guarantees child_conn_world_pos == parent_conn_world_pos AND child_axis == -parent_axis
        m_child_assembled = assembled_mats[p_id] @ m_p_conn @ flip_x_pi @ align_rot @ m_c_conn.inverted()
        assembled_mats[c_id] = m_child_assembled

        # Compute exploded position: pull outward along parent connector world axis
        if st.get("exploded_offset_mm") is not None:
            exp_delta = Vector(st["exploded_offset_mm"])
        else:
            p_world_axis = (assembled_mats[p_id].to_3x3() @ Vector(p_conn_spec.get("axis", [0.0, 0.0, 1.0]))).normalized()
            exp_delta = p_world_axis * float(st.get("insertion_distance_mm", 12.0))

        # Inherit parent's exploded delta so sub-trees explode cleanly without colliding
        parent_exp_shift = exploded_mats[p_id].to_translation() - assembled_mats[p_id].to_translation()
        exploded_mats[c_id] = Matrix.Translation(parent_exp_shift + exp_delta) @ m_child_assembled

    return assembled_mats, exploded_mats


def _compute_runner_transforms(
    runners: list[dict[str, Any]],
    part_specs: dict[str, dict[str, Any]],
) -> dict[str, Matrix]:
    """Compute world transform of every part while attached to its runner sprue."""
    runner_map = {r["runner_id"]: r for r in runners}
    runner_mats: dict[str, Matrix] = {}
    for pid, pspec in part_specs.items():
        r = runner_map[pspec["runner_id"]]
        r_origin = Vector(r.get("origin_offset_mm", [0.0, 0.0, 0.0]))
        rp = pspec.get("runner_placement", {})
        pos = r_origin + Vector(rp.get("position_mm", [0.0, 0.0, 0.0]))
        rot = Euler([math.radians(a) for a in rp.get("rotation_deg", [0.0, 0.0, 0.0])], "XYZ").to_matrix().to_4x4()
        runner_mats[pid] = Matrix.Translation(pos) @ rot
    return runner_mats


def _load_reference_sheets(
    calibration_path: Path | None,
    collection: Any,
) -> None:
    """Import calibrated CV reference plates into Blender (viewport-toggleable, hidden in renders)."""
    if not calibration_path or not calibration_path.exists():
        return
    cal = json.loads(calibration_path.read_text(encoding="utf-8"))
    plates = cal.get("plates", [])
    x_cursor = -90.0
    loaded = 0
    for pl in plates:
        name = pl.get("name", "")
        if not (name.startswith("layout_") or name == "review_front" or name.endswith("_full")):
            continue
        if loaded >= 4:
            break
        img_path = Path(pl["plate_path"])
        if not img_path.exists():
            continue
        try:
            img = bpy.data.images.load(str(img_path.resolve()), check_existing=True)
        except Exception:
            continue
        emp = bpy.data.objects.new(f"REF_{name}", None)
        emp.empty_display_type = "IMAGE"
        emp.data = img
        emp.empty_display_size = max(20.0, float(pl.get("physical_width_mm", 40.0)) * 0.4)
        emp.location = Vector((x_cursor, 45.0, 15.0))
        emp.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        emp.hide_render = True
        emp.hide_viewport = True  # Toggle on in Outliner when comparing 3D vs scans
        collection.objects.link(emp)
        x_cursor += 55.0
        loaded += 1


def _build_articulation_rig(
    blueprint: dict[str, Any],
    ordered_steps: list[dict[str, Any]],
    part_specs: dict[str, dict[str, Any]],
    assembled_mats: dict[str, Matrix],
    rig_col: Any,
) -> tuple[Any, dict[str, str], list[dict[str, Any]]]:
    """Create Blender Armature with JNT_* bones, Limit Rotation constraints, and bone assignment map."""
    meta = blueprint["kit_meta"]
    sub = meta["sub_assembly"]
    arm_data = bpy.data.armatures.new(f"ARM_DATA_{meta['kit_id']}_{sub}")
    arm_obj = bpy.data.objects.new(f"ARMATURE_{meta['kit_id']}_{sub}", arm_data)
    rig_col.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    root_bone_name = f"JNT_{sub}_root"
    root_eb = arm_data.edit_bones.new(root_bone_name)
    root_eb.head = Vector((0.0, 0.0, 0.0))
    root_eb.tail = Vector((0.0, 0.0, 4.0))

    # Map every part_id -> governing bone name (propagated down assembly tree)
    part_to_bone: dict[str, str] = {meta["root_part_id"]: root_bone_name}
    joint_records: list[dict[str, Any]] = []

    for st in ordered_steps:
        p_id = st["parent_part_id"]
        c_id = st["child_part_id"]
        parent_bone_name = part_to_bone[p_id]

        if st.get("joint_type", "fixed") != "fixed":
            j_short = st.get("joint_name") or f"{c_id.lower()}_joint"
            bone_name = f"JNT_{sub}_{j_short}"

            p_conn = next(c for c in part_specs[p_id]["connectors"] if c["id"] == st["parent_connector_id"])
            pivot_world = assembled_mats[p_id] @ Vector(p_conn["position_mm"])
            axis_world = (assembled_mats[p_id].to_3x3() @ Vector(p_conn.get("axis", [0.0, 0.0, 1.0]))).normalized()

            # Unify all joint bone axes to world-aligned (+Z tail, roll=0):
            # Local X = World +X (Pitch), Local Y = World +Z (Yaw/Twist), Local Z = World -Y (Abduction/Roll)
            eb = arm_data.edit_bones.new(bone_name)
            eb.head = pivot_world
            eb.tail = pivot_world + Vector((0.0, 0.0, 6.0))
            eb.roll = 0.0
            eb.parent = arm_data.edit_bones[parent_bone_name]
            part_to_bone[c_id] = bone_name

            joint_records.append(
                {
                    "bone_name": bone_name,
                    "joint_type": st["joint_type"],
                    "child_part_id": c_id,
                    "parent_part_id": p_id,
                    "pivot_mm": [round(v, 3) for v in pivot_world],
                    "limits_deg": st.get("joint_limits_deg", {}),
                }
            )
        else:
            part_to_bone[c_id] = parent_bone_name

    bpy.ops.object.mode_set(mode="OBJECT")

    # Apply rotation limit constraints in Pose Mode
    for jrec in joint_records:
        pb = arm_obj.pose.bones[jrec["bone_name"]]
        pb.rotation_mode = "XYZ"
        lim = jrec["limits_deg"]
        con = pb.constraints.new(type="LIMIT_ROTATION")
        con.owner_space = "LOCAL"
        con.use_transform_limit = True
        con.use_limit_x = True
        con.use_limit_y = True
        con.use_limit_z = True
        con.min_x = math.radians(float(lim.get("x_min", 0.0)))
        con.max_x = math.radians(float(lim.get("x_max", 0.0)))
        con.min_y = math.radians(float(lim.get("y_min", 0.0)))
        con.max_y = math.radians(float(lim.get("y_max", 0.0)))
        con.min_z = math.radians(float(lim.get("z_min", 0.0)))
        con.max_z = math.radians(float(lim.get("z_max", 0.0)))

    return arm_obj, part_to_bone, joint_records


def _keyframe_object_matrix(
    obj: Any,
    mat_world: Matrix,
    frame: int,
    scale_val: float | None = None,
) -> None:
    """Set object's transform (and optional uniform scale) cleanly at `frame`."""
    bpy.context.scene.frame_set(frame)
    obj.matrix_world = mat_world
    if scale_val is not None:
        obj.scale = (scale_val, scale_val, scale_val)
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale_val is not None:
        obj.keyframe_insert(data_path="scale", frame=frame)


def _keyframe_staged_manual_timeline(
    blueprint: dict[str, Any],
    part_specs: dict[str, dict[str, Any]],
    part_objs: dict[str, Any],
    runner_objs: dict[str, Any],
    assembled_mats: dict[str, Matrix],
    exploded_mats: dict[str, Matrix],
    runner_mats: dict[str, Matrix],
    total_frames: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Keyframe exact multi-stage Bandai manual assembly (Steps 1..9 + Step 10 Weapons)."""
    stages = blueprint["kit_meta"]["sub_assembly_stages"]
    manual_steps = sorted(blueprint.get("assembly_steps", []), key=lambda s: s["step_index"])

    timeline = {
        "runner_end": 30,
        "exploded_frame": 48,
        "asm_start": 60,
        "asm_end": total_frames - 60,   # e.g. 540 for 600 frames
        "stand_frame": total_frames - 48,  # e.g. 552
        "pose_frame": total_frames - 28,   # e.g. 572
        "pose_hold_end": total_frames - 10,  # e.g. 590
        "total_frames": total_frames,
    }

    # Group manual steps into chronological beats by (major_step, sub_step)
    beats: list[dict[str, Any]] = []
    beat_index: dict[tuple[int, str], dict[str, Any]] = {}
    for st in manual_steps:
        mj = int(st.get("major_step") or 1)
        ss = str(st.get("sub_step") or f"{mj}-{st['step_index']}")
        key = (mj, ss)
        if key not in beat_index:
            b = {
                "major_step": mj,
                "sub_step": ss,
                "manual_ref": st["manual_ref"],
                "title": st["title"],
                "steps": [],
                "is_mate": bool(st.get("is_subassembly_mate", False)),
                "camera_angle_deg": st.get("camera_angle_deg"),
            }
            beat_index[key] = b
            beats.append(b)
        beat_index[key]["steps"].append(st)

    # Allocate frames across beats (giving sub-assembly mating beats slightly more breathing room)
    weights = [1.45 if b["is_mate"] else 1.0 for b in beats]
    w_total = max(sum(weights), 1.0)
    span_frames = timeline["asm_end"] - timeline["asm_start"]

    cursor = float(timeline["asm_start"])
    for b, w in zip(beats, weights):
        f_s = int(round(cursor))
        cursor += (w / w_total) * span_frames
        f_e = min(timeline["asm_end"], max(f_s + 3, int(round(cursor))))
        b["frame_start"] = f_s
        b["frame_end"] = f_e

    # Record per-group major build start frame & mate events
    group_build_start: dict[str, int] = {}
    group_inter_event: dict[str, tuple[int, int, Vector]] = {}
    group_final_event: dict[str, tuple[int, int]] = {}
    part_attach_beat: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}

    for b in beats:
        for st in b["steps"]:
            cid = st["child_part_id"]
            grp = part_specs[cid]["sub_assembly"]
            if b["is_mate"]:
                # Determine whether this mate moves the group to intermediate or final (0,0,0)
                st_cfg = stages.get(grp, {})
                inter_step = st_cfg.get("intermediate_mate_step")
                final_step = st_cfg.get("final_mate_step")
                if inter_step is not None and b["major_step"] == inter_step:
                    inter_off = Vector(st_cfg.get("intermediate_offset_mm") or [0.0, 0.0, 0.0])
                    group_inter_event[grp] = (b["frame_start"], b["frame_end"], inter_off)
                elif final_step is not None and b["major_step"] == final_step:
                    group_final_event[grp] = (b["frame_start"], b["frame_end"])
                    # Special propagation: when Upper Body ("body") mates at Step 9, head/arm_r/arm_l move WITH it!
                    if grp == "body":
                        for sub_g, scfg in stages.items():
                            if scfg.get("final_mate_step") == final_step and sub_g != "body" and scfg.get("intermediate_mate_step") is not None:
                                group_final_event[sub_g] = (b["frame_start"], b["frame_end"])
            else:
                part_attach_beat[cid] = (b, st)
                if grp not in group_build_start or b["frame_start"] < group_build_start[grp]:
                    group_build_start[grp] = b["frame_start"]

    # Keyframe every single 1:1 assembled part cleanly across Runner -> Exploded -> Hidden -> Build -> Mate -> Assembled!
    for pid, obj in part_objs.items():
        if pid not in assembled_mats:
            continue
        grp = part_specs[pid]["sub_assembly"]
        scfg = stages.get(grp, {})
        build_off = Vector(scfg.get("build_offset_mm") or [0.0, 0.0, 0.0])
        base_asm = assembled_mats[pid]

        # 1. Runner view (1..30) & Exploded view (48)
        _keyframe_object_matrix(obj, runner_mats[pid], 1, scale_val=1.0)
        _keyframe_object_matrix(obj, runner_mats[pid], timeline["runner_end"], scale_val=1.0)
        _keyframe_object_matrix(obj, exploded_mats[pid], timeline["exploded_frame"], scale_val=1.0)

        # 2. Hide cleanly off-stage before its manual sub-step arrives
        _keyframe_object_matrix(obj, Matrix.Translation(build_off) @ base_asm, 54, scale_val=0.0001)

        # 3. Sub-assembly piece-by-piece build!
        if pid in part_attach_beat:
            b, st = part_attach_beat[pid]
            f_s, f_e = b["frame_start"], b["frame_end"]
            p_id = st["parent_part_id"]
            p_conn = next(c for c in part_specs[p_id]["connectors"] if c["id"] == st["parent_connector_id"])
            p_axis_w = (assembled_mats[p_id].to_3x3() @ Vector(p_conn.get("axis", [0.0, 0.0, 1.0]))).normalized()
            hover_dist = float(st.get("insertion_distance_mm", 10.0))
            hover_mat = Matrix.Translation(build_off + p_axis_w * hover_dist) @ base_asm
            target_mat = Matrix.Translation(build_off) @ base_asm

            if f_s - 1 > 54:
                _keyframe_object_matrix(obj, hover_mat, f_s - 1, scale_val=0.0001)
            _keyframe_object_matrix(obj, hover_mat, f_s, scale_val=1.0)
            _keyframe_object_matrix(obj, target_mat, f_e, scale_val=1.0)
            cur_f = f_e
        else:
            # Sub-assembly root part (e.g. A-6 for Body, A-3 for Head, B-13 for Arm, A-4 for Leg, B-7 for Shield)
            appear_f = max(timeline["asm_start"], group_build_start.get(grp, timeline["asm_start"]) - 2)
            target_mat = Matrix.Translation(build_off) @ base_asm
            if appear_f - 1 > 54:
                _keyframe_object_matrix(obj, target_mat, appear_f - 1, scale_val=0.0001)
            _keyframe_object_matrix(obj, target_mat, appear_f, scale_val=1.0)
            cur_f = appear_f

        cur_off = build_off

        # 4. Intermediate sub-assembly mate (e.g. Step 5: Head / R-Arm / L-Arm glide onto Body!)
        if grp in group_inter_event:
            m_s, m_e, inter_off = group_inter_event[grp]
            if m_s > cur_f:
                _keyframe_object_matrix(obj, Matrix.Translation(cur_off) @ base_asm, m_s, scale_val=1.0)
            _keyframe_object_matrix(obj, Matrix.Translation(inter_off) @ base_asm, m_e, scale_val=1.0)
            cur_off = inter_off
            cur_f = m_e

        # 5. Final sub-assembly mate (e.g. Step 9: Upper Body & Legs -> Waist; Step 10: Rifle & Shield -> Hands!)
        if grp in group_final_event:
            m_s, m_e = group_final_event[grp]
            if m_s > cur_f:
                _keyframe_object_matrix(obj, Matrix.Translation(cur_off) @ base_asm, m_s, scale_val=1.0)
            _keyframe_object_matrix(obj, base_asm, m_e, scale_val=1.0)
            cur_off = Vector((0.0, 0.0, 0.0))
            cur_f = m_e

        # 6. Hold exact assembled pose through asm_end (and keep scale=1 through end of timeline)
        if cur_f < timeline["asm_end"]:
            _keyframe_object_matrix(obj, base_asm, timeline["asm_end"], scale_val=1.0)

    # Drop runners cleanly below scene right after runner overview
    for rid, r_obj in runner_objs.items():
        base_loc = r_obj.location.copy()
        r_obj.location = base_loc
        r_obj.keyframe_insert(data_path="location", frame=1)
        r_obj.keyframe_insert(data_path="location", frame=timeline["runner_end"] + 4)
        r_obj.location = base_loc + Vector((0.0, 0.0, -240.0))
        r_obj.keyframe_insert(data_path="location", frame=timeline["exploded_frame"] - 2)
        r_obj.keyframe_insert(data_path="location", frame=total_frames)

    # Emit beat-level step_timings for video_director HUD & camera sub-assembly zooming!
    step_timings: list[dict[str, Any]] = []
    built_by_group: dict[str, list[str]] = {}
    for pid, pspec in part_specs.items():
        built_by_group.setdefault(pspec["sub_assembly"], []).append(pid)

    for idx, b in enumerate(beats, start=1):
        child_ids = [s["child_part_id"] for s in b["steps"]]
        parent_ids = [s["parent_part_id"] for s in b["steps"]]
        codes = [part_specs[c].get("manual_part_code") or c for c in child_ids]
        # Unique preserving order
        seen_c: list[str] = []
        for cd in codes:
            if cd not in seen_c:
                seen_c.append(cd)
        grp = part_specs[child_ids[0]]["sub_assembly"]
        if b["major_step"] == 5:
            focus_ids = built_by_group.get("body", []) + built_by_group.get("head", []) + built_by_group.get("arm_r", []) + built_by_group.get("arm_l", [])
        elif b["major_step"] == 9:
            focus_ids = list(part_specs.keys())
        elif b["is_mate"] and b["major_step"] == 10:
            focus_ids = list(part_specs.keys())
        else:
            focus_ids = built_by_group.get(grp, child_ids + parent_ids)

        step_timings.append(
            {
                "step_index": idx,
                "major_step": b["major_step"],
                "sub_step": b["sub_step"],
                "manual_ref": b["manual_ref"],
                "title": b["title"],
                "child_part_id": "+".join(seen_c),
                "parent_part_id": part_specs[parent_ids[0]].get("manual_part_code") or parent_ids[0],
                "focus_part_ids": focus_ids,
                "frame_start": b["frame_start"],
                "frame_end": b["frame_end"],
                "time_start_sec": round((b["frame_start"] - 1) / 30.0, 3),
                "time_end_sec": round((b["frame_end"] - 1) / 30.0, 3),
                "joint_type": b["steps"][0].get("joint_type", "fixed"),
                "camera_angle_deg": b["camera_angle_deg"] or stages.get(grp, {}).get("camera_angle_deg", [-22.0, 12.0]),
            }
        )

    return step_timings, timeline


def assemble_kit_scene(
    blueprint: dict[str, Any],
    calibration_path: Path | None = None,
) -> dict[str, Any]:
    """Build the complete Gunpla scene in Blender and return rich build metadata."""
    _clear_scene()
    scene = bpy.context.scene
    configure_millimeter_scene(scene, fps=30)
    total_frames = int(blueprint["kit_meta"].get("timeline_frames", 240))
    scene.frame_start = 1
    scene.frame_end = total_frames

    col_ref = _get_or_create_collection("01_Reference_Sheets")
    col_runners = _get_or_create_collection("02_Runners")
    col_parts = _get_or_create_collection("03_Parts")
    col_rig = _get_or_create_collection("04_Rig")

    # 1. Build Bandai PBR material library
    mat_cache = build_material_library(blueprint.get("materials", {}))

    # 2. Load optional CV reference sheets
    _load_reference_sheets(calibration_path, col_ref)

    # 3. Compile all parts from declarative GeometryOp DSL
    kit_id = blueprint["kit_meta"]["kit_id"]
    part_specs = {p["part_id"]: p for p in blueprint["parts"]}
    part_objs: dict[str, Any] = {}
    conn_empties: dict[str, dict[str, Any]] = {}
    for pid, pspec in part_specs.items():
        obj, emps = compile_part(pspec, mat_cache, col_parts, kit_id=kit_id)
        obj.rotation_mode = "XYZ"
        part_objs[pid] = obj
        conn_empties[pid] = emps

    # 4. Compute exact transforms across all 3 states: Runner, Exploded, Assembled
    root_id = blueprint["kit_meta"]["root_part_id"]
    root_off = blueprint["kit_meta"].get("root_world_offset_mm", [0.0, 0.0, 0.0])
    ordered_steps = _topological_sort_steps(blueprint.get("assembly_steps", []), root_id)
    assembled_mats, exploded_mats = _compute_assembled_transforms(
        part_specs, ordered_steps, root_id, root_world_offset_mm=root_off
    )
    runner_mats = _compute_runner_transforms(blueprint.get("runners", []), part_specs)

    # 5. Build Runners with tapered gates matching each part's Runner View gate connector
    runner_objs: dict[str, Any] = {}
    all_gate_tips: list[dict[str, Any]] = []
    for rspec in blueprint.get("runners", []):
        rid = rspec["runner_id"]
        targets: list[dict[str, Any]] = []
        for pid, pspec in part_specs.items():
            if pspec["runner_id"] != rid:
                continue
            rmat = runner_mats[pid]
            for conn in pspec.get("connectors", []):
                if conn["kind"] == "gate":
                    g_pos_w = rmat @ Vector(conn["position_mm"])
                    g_axis_w = (rmat.to_3x3() @ Vector(conn.get("axis", [0.0, -1.0, 0.0]))).normalized()
                    targets.append(
                        {
                            "part_id": pid,
                            "connector_id": conn["id"],
                            "gate_world_pos": g_pos_w,
                            "gate_world_axis": g_axis_w,
                            "material_ref": pspec["material_ref"],
                            "diameter_mm": float(conn.get("diameter_mm") or 1.2),
                            "tip_diameter_mm": float(conn.get("tip_diameter_mm") or 0.5),
                        }
                    )
        r_obj, tips = build_runner_sprue(rspec, targets, mat_cache, col_runners)
        runner_objs[rid] = r_obj
        all_gate_tips.extend(tips)

    # 6. Build Rigid-Bone Articulation Rig & parent every part to its governing bone
    arm_obj, part_to_bone, joint_records = _build_articulation_rig(
        blueprint, ordered_steps, part_specs, assembled_mats, col_rig
    )

    # Parent assembled parts to their governing bone at rest pose; keep optional_runner_only parts on their runner!
    bpy.context.view_layer.update()
    for pid, obj in part_objs.items():
        if pid not in part_to_bone:
            # Optional/spare runner part (e.g. spare open hands, Bazooka, SB-13) stays parented cleanly to its runner!
            rid = part_specs[pid]["runner_id"]
            r_obj = runner_objs[rid]
            obj.parent = r_obj
            obj.matrix_world = runner_mats[pid]
            continue
        bone_name = part_to_bone[pid]
        obj.parent = arm_obj
        obj.parent_type = "BONE"
        obj.parent_bone = bone_name
        # Reset matrix_parent_inverse cleanly so bone transforms act predictably
        bone_mat = arm_obj.matrix_world @ arm_obj.pose.bones[bone_name].matrix
        # In Blender BONE parenting, child origin sits at bone TAIL; compute exact inverse
        tail_mat = Matrix.Translation(arm_obj.pose.bones[bone_name].tail - arm_obj.pose.bones[bone_name].head)
        obj.matrix_parent_inverse = (bone_mat @ tail_mat).inverted()

    bpy.context.view_layer.update()

    # 7. Keyframe Master Timeline (Classic 240-frame OR Staged Bandai 9+1 Step Manual Timeline!)
    stages = blueprint["kit_meta"].get("sub_assembly_stages") or {}
    if stages:
        step_timings, timeline = _keyframe_staged_manual_timeline(
            blueprint=blueprint,
            part_specs=part_specs,
            part_objs=part_objs,
            runner_objs=runner_objs,
            assembled_mats=assembled_mats,
            exploded_mats=exploded_mats,
            runner_mats=runner_mats,
            total_frames=total_frames,
        )
    else:
        timeline = {
            "runner_end": 40,
            "exploded_frame": 85,
            "asm_start": 91,
            "asm_end": 190,
            "stand_frame": 196 if blueprint["kit_meta"]["sub_assembly"] == "full" else 190,
            "pose_frame": 206,
            "pose_hold_end": 224,
            "total_frames": total_frames,
        }
        step_timings = []
        n_steps = max(len(ordered_steps), 1)
        step_span = 100.0 / n_steps

        root_obj = part_objs[root_id]
        _keyframe_object_matrix(root_obj, runner_mats[root_id], 1)
        _keyframe_object_matrix(root_obj, runner_mats[root_id], 40)
        _keyframe_object_matrix(root_obj, exploded_mats[root_id], 85)
        _keyframe_object_matrix(root_obj, assembled_mats[root_id], 91)
        _keyframe_object_matrix(root_obj, assembled_mats[root_id], 190)

        for idx, st in enumerate(ordered_steps):
            c_id = st["child_part_id"]
            c_obj = part_objs[c_id]
            f_start = int(round(91 + idx * step_span))
            f_end = int(round(91 + (idx + 1) * step_span))
            f_end = min(190, max(f_start + 4, f_end))

            p_id = st["parent_part_id"]
            p_conn = next(c for c in part_specs[p_id]["connectors"] if c["id"] == st["parent_connector_id"])
            p_axis_w = (assembled_mats[p_id].to_3x3() @ Vector(p_conn.get("axis", [0.0, 0.0, 1.0]))).normalized()
            hover_dist = float(st.get("insertion_distance_mm", 12.0))
            hover_mat = Matrix.Translation(p_axis_w * hover_dist) @ assembled_mats[c_id]

            _keyframe_object_matrix(c_obj, runner_mats[c_id], 1)
            _keyframe_object_matrix(c_obj, runner_mats[c_id], 40)
            _keyframe_object_matrix(c_obj, exploded_mats[c_id], 85)
            if f_start > 85:
                _keyframe_object_matrix(c_obj, hover_mat, f_start)
            _keyframe_object_matrix(c_obj, assembled_mats[c_id], f_end)
            if f_end < 190:
                _keyframe_object_matrix(c_obj, assembled_mats[c_id], 190)

            step_timings.append(
                {
                    "step_index": st["step_index"],
                    "manual_ref": st["manual_ref"],
                    "title": st["title"],
                    "child_part_id": c_id,
                    "parent_part_id": p_id,
                    "frame_start": f_start,
                    "frame_end": f_end,
                    "time_start_sec": round((f_start - 1) / 30.0, 3),
                    "time_end_sec": round((f_end - 1) / 30.0, 3),
                    "joint_type": st.get("joint_type", "fixed"),
                    "camera_angle_deg": st.get("camera_angle_deg"),
                }
            )

        is_full_sub = blueprint["kit_meta"]["sub_assembly"] == "full"
        runner_drop_z = -180.0 if is_full_sub else -45.0
        for rid, r_obj in runner_objs.items():
            base_loc = r_obj.location.copy()
            r_obj.location = base_loc
            r_obj.keyframe_insert(data_path="location", frame=1)
            r_obj.keyframe_insert(data_path="location", frame=52)
            r_obj.location = base_loc + Vector((0.0, 0.0, runner_drop_z))
            r_obj.keyframe_insert(data_path="location", frame=78)
            r_obj.keyframe_insert(data_path="location", frame=total_frames)

    # 8. Keyframe Joint Articulation Showcase on Armature Pose Bones (Frames 191-240)
    # Unified Bone Axes: X = Pitch (-X forward / +X back), Y = Yaw/Twist, Z = Abduction (+Z left / -Z right)
    # Frame 196: Iconic Katoki Standing A-Stance (matches Dalong h191_02/03 standing photos!)
    katoki_stand_deg = {
        "waist": (2.0, 0.0, 0.0),
        "neck": (3.0, 0.0, 0.0),
        "shoulder_r": (-4.0, -10.0, -16.0),
        "elbow_r": (-10.0, 0.0, 0.0),
        "shoulder_l": (3.0, -8.0, 12.0),
        "elbow_l": (-12.0, 0.0, 0.0),
        "hip_r": (-3.0, -12.0, -11.0),
        "knee_r": (5.0, 0.0, 0.0),
        "ankle_r": (-2.0, 4.0, 11.0),
        "hip_l": (-3.0, 12.0, 11.0),
        "knee_l": (5.0, 0.0, 0.0),
        "ankle_l": (-2.0, -4.0, -11.0),
        "skirt_f_r": (-8.0, 0.0, 0.0),
        "skirt_f_l": (-8.0, 0.0, 0.0),
    }
    # Frame 206-224: Dynamic Gundam Beam Rifle Aiming Action Pose!
    hero_pose_map_deg = {
        "waist": (4.0, -16.0, 0.0),
        "neck": (4.0, 22.0, -4.0),
        "shoulder_r": (-44.0, -4.0, -16.0),
        "elbow_r": (-10.0, 0.0, 0.0),
        "shoulder_l": (-24.0, -16.0, 16.0),
        "elbow_l": (-46.0, 0.0, 0.0),
        "hip_r": (-20.0, -12.0, -14.0),
        "knee_r": (24.0, 0.0, 0.0),
        "ankle_r": (-4.0, 6.0, 13.0),
        "hip_l": (14.0, 14.0, 15.0),
        "knee_l": (16.0, 0.0, 0.0),
        "ankle_l": (-18.0, -6.0, -14.0),
        "skirt_f_r": (-26.0, 0.0, 0.0),
        "skirt_f_l": (-10.0, 0.0, 0.0),
    }
    is_full = blueprint["kit_meta"]["sub_assembly"] == "full"

    for jrec in joint_records:
        pb = arm_obj.pose.bones[jrec["bone_name"]]
        lim = jrec["limits_deg"]
        short = jrec["bone_name"].replace(f"JNT_{blueprint['kit_meta']['sub_assembly']}_", "")
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pb.keyframe_insert(data_path="rotation_euler", frame=1)
        pb.keyframe_insert(data_path="rotation_euler", frame=timeline["asm_end"])

        if is_full:
            kx, ky, kz = katoki_stand_deg.get(short, (0.0, 0.0, 0.0))
            pb.rotation_euler = Euler((math.radians(kx), math.radians(ky), math.radians(kz)), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=timeline["stand_frame"])

            rx, ry, rz = hero_pose_map_deg.get(short, (0.0, 0.0, 0.0))
            pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=timeline["pose_frame"])
            pb.keyframe_insert(data_path="rotation_euler", frame=timeline["pose_hold_end"])

            pb.rotation_euler = Euler((math.radians(kx), math.radians(ky), math.radians(kz)), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=total_frames)
        else:
            yaw_r = math.radians(min(32.0, float(lim.get("z_max", 30.0)) * 0.72))
            pitch_u = math.radians(min(14.0, float(lim.get("x_max", 15.0)) * 0.65))
            roll_s = math.radians(min(8.0, float(lim.get("y_max", 10.0)) * 0.6))
            pb.rotation_euler = Euler((pitch_u, roll_s, yaw_r), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=timeline["pose_frame"])

            yaw_l = math.radians(max(-32.0, float(lim.get("z_min", -30.0)) * 0.72))
            pitch_d = math.radians(max(-14.0, float(lim.get("x_min", -15.0)) * 0.65))
            roll_l = math.radians(max(-8.0, float(lim.get("y_min", -10.0)) * 0.6))
            pb.rotation_euler = Euler((pitch_d, roll_l, yaw_l), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=timeline["pose_hold_end"] - 2)

            pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            pb.keyframe_insert(data_path="rotation_euler", frame=total_frames)

    scene.frame_set(timeline["asm_end"])
    bpy.context.view_layer.update()

    return {
        "part_objs": part_objs,
        "runner_objs": runner_objs,
        "conn_empties": conn_empties,
        "armature_obj": arm_obj,
        "part_to_bone": part_to_bone,
        "joint_records": joint_records,
        "step_timings": step_timings,
        "gate_tips": all_gate_tips,
        "ordered_steps": ordered_steps,
        "assembled_mats": assembled_mats,
        "exploded_mats": exploded_mats,
        "runner_mats": runner_mats,
        "timeline": timeline,
    }
