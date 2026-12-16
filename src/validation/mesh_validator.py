"""Automated Gunpla build verification running inside Blender after scene assembly.

Validates all quality gates defined in docs/SPEC.md Section 6:
  1. Topology integrity (zero degenerate faces, non-empty mesh)
  2. Assembled bounding-box scale accuracy vs expected_bbox_mm
  3. Snap-fit connector alignment (< 0.05 mm position error, |cos| > 0.999)
  4. Runner gate tip contact (< 0.05 mm at Frame 1)
  5. Rigid bone rigging kinematics (assembled sub-parts stay rigid under articulation)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector

from src.blender_gen.video_director import compute_objects_bbox


def validate_scene(
    blueprint: dict[str, Any],
    build_info: dict[str, Any],
    out_dir: Path,
) -> dict[str, Any]:
    scene = bpy.context.scene
    part_objs = build_info["part_objs"]
    conn_empties = build_info["conn_empties"]
    ordered_steps = build_info["ordered_steps"]
    gate_tips = build_info["gate_tips"]
    joint_records = build_info["joint_records"]

    report: dict[str, Any] = {
        "kit": f"{blueprint['kit_meta']['grade']}/{blueprint['kit_meta']['kit_id']}",
        "sub_assembly": blueprint["kit_meta"]["sub_assembly"],
        "checks": {},
        "all_passed": True,
    }

    # 1. Topology integrity per part
    topo_details: dict[str, Any] = {}
    topo_passed = True
    for pid, obj in part_objs.items():
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        n_verts = len(bm.verts)
        n_faces = len(bm.faces)
        zero_area = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()

        ok = n_verts >= 8 and n_faces >= 6 and zero_area == 0
        if not ok:
            topo_passed = False
        topo_details[pid] = {
            "verts": n_verts,
            "faces": n_faces,
            "zero_area_faces": zero_area,
            "non_manifold_edges": non_manifold_edges,
            "passed": ok,
        }
    report["checks"]["topology"] = {"passed": topo_passed, "parts": topo_details}

    tl = build_info.get("timeline", {"asm_end": 190, "pose_frame": 206})
    asm_frame = int(tl["asm_end"])
    pose_frame = int(tl["pose_frame"])

    # 2. Assembled Bounding-Box Scale Check (Canonical Completed Assembly Frame — assembled parts only!)
    scene.frame_set(asm_frame)
    bpy.context.view_layer.update()
    assembled_objs = [obj for pid, obj in part_objs.items() if pid in build_info.get("assembled_mats", {})]
    center, size, _ = compute_objects_bbox(assembled_objs or list(part_objs.values()))
    exp = blueprint["kit_meta"].get("expected_bbox_mm")
    bbox_passed = True
    if exp:
        w_ok = exp["width_mm"][0] <= size.x <= exp["width_mm"][1]
        d_ok = exp["depth_mm"][0] <= size.y <= exp["depth_mm"][1]
        h_ok = exp["height_mm"][0] <= size.z <= exp["height_mm"][1]
        bbox_passed = w_ok and d_ok and h_ok
    report["checks"]["scale_bbox"] = {
        "passed": bbox_passed,
        "measured_mm": [round(size.x, 2), round(size.y, 2), round(size.z, 2)],
        "expected_mm": exp,
    }

    # 3. Snap-Fit Connector Alignment Check (Frame 190)
    align_details: list[dict[str, Any]] = []
    align_passed = True
    for st in ordered_steps:
        p_emp = conn_empties[st["parent_part_id"]][st["parent_connector_id"]]
        c_emp = conn_empties[st["child_part_id"]][st["child_connector_id"]]

        p_pos = p_emp.matrix_world.to_translation()
        c_pos = c_emp.matrix_world.to_translation()
        dist_mm = (p_pos - c_pos).length

        p_axis = (p_emp.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        c_axis = (c_emp.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        abs_cos = abs(p_axis.dot(c_axis))

        ok = dist_mm < 0.05 and abs_cos > 0.999
        if not ok:
            align_passed = False
        align_details.append(
            {
                "step_index": st["step_index"],
                "pair": f"{st['parent_part_id']}.{st['parent_connector_id']} <-> {st['child_part_id']}.{st['child_connector_id']}",
                "distance_mm": round(dist_mm, 5),
                "abs_axis_cos": round(abs_cos, 6),
                "passed": ok,
            }
        )
    report["checks"]["connector_alignment"] = {
        "passed": align_passed,
        "steps": align_details,
    }

    # 4. Runner Gate Contact Check (Frame 1)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    gate_details: list[dict[str, Any]] = []
    gate_passed = True
    for tip in gate_tips:
        emp = conn_empties[tip["part_id"]][tip["connector_id"]]
        emp_pos = emp.matrix_world.to_translation()
        tip_pos = Vector(tip["tip_world_pos"])
        dist_mm = (emp_pos - tip_pos).length
        ok = dist_mm < 0.05
        if not ok:
            gate_passed = False
        gate_details.append(
            {
                "part_id": tip["part_id"],
                "runner_id": tip["runner_id"],
                "distance_mm": round(dist_mm, 5),
                "passed": ok,
            }
        )
    report["checks"]["runner_gates"] = {"passed": gate_passed, "gates": gate_details}

    # 5. Rigid Kinematics Check (Compare Canonical Assembly vs Posed Frame via Connector Mate Drift)
    scene.frame_set(asm_frame)
    bpy.context.view_layer.update()
    rest_fwd_map = {
        j["child_part_id"]: (
            part_objs[j["child_part_id"]].matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))
        ).normalized()
        for j in joint_records
    }

    scene.frame_set(pose_frame)
    bpy.context.view_layer.update()
    max_drift = 0.0
    for st in ordered_steps:
        p_emp = conn_empties[st["parent_part_id"]][st["parent_connector_id"]]
        c_emp = conn_empties[st["child_part_id"]][st["child_connector_id"]]
        mate_dist = (p_emp.matrix_world.to_translation() - c_emp.matrix_world.to_translation()).length
        max_drift = max(max_drift, mate_dist)

    max_rot_deg = 0.0
    for j in joint_records:
        cid = j["child_part_id"]
        posed_fwd = (part_objs[cid].matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
        ang = math.degrees(math.acos(max(-1.0, min(1.0, rest_fwd_map[cid].dot(posed_fwd)))))
        max_rot_deg = max(max_rot_deg, ang)

    rig_passed = max_drift < 0.08 and (not joint_records or max_rot_deg > 8.0)
    report["checks"]["rigid_kinematics"] = {
        "passed": rig_passed,
        "joint_count": len(joint_records),
        "max_part_drift_mm": round(max_drift, 5),
        "measured_pose_rotation_deg": round(max_rot_deg, 2),
    }

    # 6. 1:1 Bandai Manual BOM & Major-Step Chronology Check (active when manual_part_code is declared)
    bom_parts = [p for p in blueprint.get("parts", []) if p.get("manual_part_code")]
    if bom_parts:
        mismatches: list[str] = []
        for p in blueprint.get("parts", []):
            code = p.get("manual_part_code")
            rid = p["runner_id"]
            if not code:
                mismatches.append(f"{p['part_id']}: missing manual_part_code")
                continue
            expected_pfx = "PC-" if rid.startswith("PC") else f"{rid}-"
            if not code.startswith(expected_pfx):
                mismatches.append(f"{p['part_id']}: code '{code}' mismatches runner '{rid}'")
        steps_sorted = sorted(blueprint.get("assembly_steps", []), key=lambda s: s["step_index"])
        major_seq = [int(s["major_step"]) for s in steps_sorted if s.get("major_step") is not None]
        monotonic = all(major_seq[i] <= major_seq[i + 1] for i in range(len(major_seq) - 1))
        required_majors = set(range(1, 10))
        missing_majors = sorted(required_majors - set(major_seq)) if blueprint["kit_meta"]["sub_assembly"] == "full" else []
        bom_passed = (len(mismatches) == 0) and monotonic and (len(missing_majors) == 0)
        report["checks"]["manual_bom_1to1"] = {
            "passed": bom_passed,
            "total_parts": len(blueprint.get("parts", [])),
            "unique_manual_codes": len({p.get("manual_part_code") for p in bom_parts}),
            "major_steps_present": sorted(set(major_seq)),
            "chronology_monotonic": monotonic,
            "mismatches": mismatches,
            "missing_majors": missing_majors,
        }

    report["all_passed"] = all(c["passed"] for c in report["checks"].values())

    # Restore canonical assembly frame
    scene.frame_set(asm_frame)
    bpy.context.view_layer.update()

    val_path = out_dir / "validation_report.json"
    val_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
