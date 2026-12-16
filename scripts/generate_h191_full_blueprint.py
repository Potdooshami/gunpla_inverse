"""Deterministic Generator for 1:1 Bandai Manual HGUC #191 RX-78-2 [Revive] Full Blueprint.

Generates `data/kits/hg/h191/full.json` with:
  - 141 individual 1:1 Bandai runner parts across ALL 5 runners (A: 18, B: 53, C: 51, PC-002: 17, SB-13: 2)
  - Exact Bandai custom rail topology, circular injection rings, multi-color zones, and label plates
  - Exact Dalong.net manual chronology: Major Steps 1..9 (+ Step 10 Beam Rifle & Shield)
  - True sub-assembly staging & combination (Step 5 Upper Body, Step 9 Full Body, Step 10 Weapons)
  - 14 unified rigid-bone articulation joints (waist, neck, shoulders, elbows, front skirts, hips, knees, ankles)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _euler_xyz_z_axis(rx_deg: float, ry_deg: float, rz_deg: float = 0.0) -> list[float]:
    """Rotate (0, 0, 1) by XYZ Euler angles (degrees) and return normalized unit vector."""
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    # Rz @ Ry @ Rx @ (0, 0, 1)
    # Rx @ (0,0,1) = (0, -sin(rx), cos(rx))
    x1, y1, z1 = 0.0, -math.sin(rx), math.cos(rx)
    # Ry @ (x1,y1,z1)
    x2 = x1 * math.cos(ry) + z1 * math.sin(ry)
    y2 = y1
    z2 = -x1 * math.sin(ry) + z1 * math.cos(ry)
    # Rz
    x3 = x2 * math.cos(rz) - y2 * math.sin(rz)
    y3 = x2 * math.sin(rz) + y2 * math.cos(rz)
    z3 = z2
    n = math.sqrt(x3 * x3 + y3 * y3 + z3 * z3) or 1.0
    return [round(x3 / n, 6), round(y3 / n, 6), round(z3 / n, 6)]


def _rotate_xyz_vec(vec: tuple[float, float, float], rot_deg: list[float]) -> tuple[float, float, float]:
    """Rotate 3D vector by Blender XYZ Euler angles (degrees)."""
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    x, y, z = vec
    # Rx
    y1 = y * math.cos(rx) - z * math.sin(rx)
    z1 = y * math.sin(rx) + z * math.cos(rx)
    x1 = x
    # Ry
    x2 = x1 * math.cos(ry) + z1 * math.sin(ry)
    y2 = y1
    z2 = -x1 * math.sin(ry) + z1 * math.cos(ry)
    # Rz
    x3 = x2 * math.cos(rz) - y2 * math.sin(rz)
    y3 = x2 * math.sin(rz) + y2 * math.cos(rz)
    z3 = z2
    return (x3, y3, z3)


def _c(
    cid: str,
    pos: list[float],
    axis: list[float],
    kind: str = "mount",
    preset: str | None = None,
    gen: bool = False,
    **extra: Any,
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": cid,
        "kind": kind,
        "position_mm": pos,
        "axis": axis,
        "generate_geometry": gen,
    }
    if preset:
        d["preset"] = preset
    d.update(extra)
    return d


def _gate(pos: list[float], axis: list[float]) -> dict[str, Any]:
    return {
        "id": "gate_side",
        "kind": "gate",
        "preset": "side_gate_standard",
        "position_mm": pos,
        "axis": axis,
        "generate_geometry": True,
    }


def _align_for(p_axis: list[float], c_axis: list[float]) -> list[float]:
    # Horizontal ±X mate requires [0, 0, 180] so FlipX(pi) @ RotZ(pi) = RotY(pi) -> Identity!
    if abs(p_axis[0]) > 0.9 and abs(c_axis[0]) > 0.9:
        return [0.0, 0.0, 180.0]
    return [0.0, 0.0, 0.0]


def build_blueprint() -> dict[str, Any]:
    parts: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []
    step_counter = 0

    def add_part(
        pid: str,
        code: str,
        name: str,
        sub: str,
        runner: str,
        mat: str,
        conns: list[dict[str, Any]],
        rot_deg: list[float] | None = None,
        library_ref: str | None = None,
        optional_runner_only: bool = False,
    ) -> None:
        entry: dict[str, Any] = {
            "part_id": pid,
            "manual_part_code": code,
            "display_name": name,
            "sub_assembly": sub,
            "runner_id": runner,
            "material_ref": mat,
            "optional_runner_only": optional_runner_only,
            "runner_placement": {
                "position_mm": [0.0, 0.0, 0.0],
                "rotation_deg": rot_deg or [-90.0, 0.0, 0.0],
            },
            "connectors": conns,
        }
        if library_ref:
            entry["library_ref"] = library_ref
        parts.append(entry)

    def add_step(
        major: int,
        sub_step: str,
        manual_ref: str,
        title: str,
        child: str,
        parent: str,
        c_conn: str,
        p_conn: str,
        dist: float = 10.0,
        exp_off: list[float] | None = None,
        joint_type: str = "fixed",
        joint_name: str | None = None,
        limits: dict[str, float] | None = None,
        cam: list[float] | None = None,
        is_mate: bool = False,
        align_rot: list[float] | None = None,
    ) -> None:
        nonlocal step_counter
        step_counter += 1
        # Auto-infer horizontal ±X alignment if not specified
        if align_rot is None:
            p_part = next(p for p in parts if p["part_id"] == parent)
            c_part = next(p for p in parts if p["part_id"] == child)
            pa = next((c["axis"] for c in p_part["connectors"] if c["id"] == p_conn), [0.0, 0.0, 1.0])
            ca = next((c["axis"] for c in c_part["connectors"] if c["id"] == c_conn), [0.0, 0.0, -1.0])
            align_rot = _align_for(pa, ca)
        st: dict[str, Any] = {
            "step_index": step_counter,
            "major_step": major,
            "sub_step": sub_step,
            "manual_ref": manual_ref,
            "title": title,
            "child_part_id": child,
            "parent_part_id": parent,
            "child_connector_id": c_conn,
            "parent_connector_id": p_conn,
            "insertion_distance_mm": dist,
            "align_rotation_deg": align_rot,
            "joint_type": joint_type,
            "is_subassembly_mate": is_mate,
        }
        if exp_off is not None:
            st["exploded_offset_mm"] = exp_off
        if joint_name:
            st["joint_name"] = joint_name
        if limits:
            st["joint_limits_deg"] = limits
        if cam:
            st["camera_angle_deg"] = cam
        steps.append(st)

    # =========================================================================
    # DEFINE ALL 121 REAL 1:1 BANDAI PARTS (A:18, B:49, C:37, PC-002:17)
    # =========================================================================

    # --- STEP 8: WAIST (16 parts, root = C-31 at world Z = 75.5 mm) ---
    add_part("C-31", "C-31", "Waist Internal Pelvis Core Pillar", "waist", "C", "ps_dark_grey", [
        _c("waist_top", [0.0, 0.0, 8.2], [0.0, 0.0, 1.0]),
        _c("hip_block", [0.0, 0.2, -3.8], [0.0, 0.0, -1.0]),
        _c("rear_mount", [0.0, 5.2, 0.0], [0.0, 1.0, 0.0]),
        _c("front_a7", [0.0, -7.95, 1.8], [0.0, -1.0, 0.0]),
        _c("front_b1", [0.0, -5.0, 0.0], [0.0, -1.0, 0.0]),
        _c("skirt_f_r", [-6.8, -7.2, 5.2], [0.0, -1.0, 0.0]),
        _c("skirt_f_l", [6.8, -7.2, 5.2], [0.0, -1.0, 0.0]),
        _c("skirt_s_r", [-12.4, 0.2, 4.6], [-1.0, 0.0, 0.0]),
        _c("skirt_s_l", [12.4, 0.2, 4.6], [1.0, 0.0, 0.0]),
        _gate([-8.2, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ])
    add_part("PC-4_WAIST", "PC-4", "PC-4 Waist Ball Joint Polycap", "waist", "PC-002", "pe_polycap_grey", [
        _c("bottom", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
        _c("torso_ball", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0], kind="polycap_ball"),
        _gate([2.0, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    add_part("C-32", "C-32", "C-32 Hip Swing-Axle Joint Block", "waist", "C", "ps_dark_grey", [
        _c("top", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
        _c("hip_r", [-8.4, 0.0, 0.0], [0.0, 0.0, -1.0], kind="polycap_ball"),
        _c("hip_l", [8.4, 0.0, 0.0], [0.0, 0.0, -1.0], kind="polycap_ball"),
        _gate([-9.8, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ])
    add_part("B-6", "B-6", "B-6 Rear Waist Skirt Outer Armor Plate", "waist", "B", "ps_white", [
        _c("pelvis_m", [0.0, 5.2, 0.0], [0.0, -1.0, 0.0]),
        _c("a13_m", [0.0, 7.2, -0.2], [0.0, 1.0, 0.0]),
        _c("b2_m", [0.0, 7.8, 0.0], [0.0, 1.0, 0.0]),
        _gate([-12.4, 7.2, 0.0], [-1.0, 0.0, 0.0]),
    ])
    add_part("A-13", "A-13", "A-13 Rear Skirt Twin Yellow Helium Blocks", "waist", "A", "ps_yellow", [
        _c("frame_m", [0.0, 7.2, -0.2], [0.0, -1.0, 0.0]),
        _gate([-8.5, 7.6, -0.2], [-1.0, 0.0, 0.0]),
    ])
    add_part("B-2", "B-2", "B-2 Rear Waist Center Latch Cover Plate", "waist", "B", "ps_white", [
        _c("frame_m", [0.0, 7.8, 0.0], [0.0, -1.0, 0.0]),
        _gate([-2.1, 8.7, -1.0], [-1.0, 0.0, 0.0]),
    ])
    for side, tag, code_y in ((-1.0, "R", "A-10"), (1.0, "L", "A-11")):
        add_part(f"B-5_{tag}", "B-5", f"B-5 Front Waist Skirt ({tag})", "waist", "B", "ps_white", [
            _c("hinge", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _c("yellow_bay", [side * 0.25, -1.55, -4.6], [0.0, -1.0, 0.0]),
            _gate([side * 4.4, 0.0, -5.0], [side, 0.0, 0.0]),
        ])
        add_part(code_y, code_y, f"{code_y} Front Skirt Yellow Helium Block ({tag})", "waist", "A", "ps_yellow", [
            _c("skirt_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 2.2, 0.0, 0.0], [side, 0.0, 0.0]),
        ])
    add_part("A-7", "A-7", "A-7 Center Crotch Red Armor Panel", "waist", "A", "ps_red", [
        _c("pelvis_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
        _gate([1.8, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    add_part("B-1", "B-1", "B-1 Front Center Crotch V-Block Armor", "waist", "B", "ps_white", [
        _c("pelvis_m", [0.0, -5.0, 0.0], [0.0, 1.0, 0.0]),
        _gate([3.4, -4.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        add_part(f"PC-5_{tag}", "PC-5", f"PC-5 Side Skirt Polycap Socket ({tag})", "waist", "PC-002", "pe_polycap_grey", [
            _c("in_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _c("out_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _gate([0.0, 1.8, 0.0], [0.0, 1.0, 0.0]),
        ])
        add_part(f"B-4_{tag}", "B-4", f"B-4 Side Waist Skirt Armor ({tag})", "waist", "B", "ps_white", [
            _c("hinge", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _gate([side * 0.5, 4.8, -5.0], [0.0, 1.0, 0.0]),
        ], rot_deg=[0.0, side * 90.0, 0.0])

    # --- STEP 1: BODY (18 parts, sub-assembly root = A-6 at Torso origin = World Z 83.7) ---
    saber_r_axis = _euler_xyz_z_axis(-11.0, -15.0, 0.0)
    saber_l_axis = _euler_xyz_z_axis(-11.0, 15.0, 0.0)
    add_part("A-6", "A-6", "A-6 Blue Front Chest Armor & Cockpit Hatch", "body", "A", "ps_blue", [
        _c("waist_socket", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0], kind="polycap_socket"),
        _c("a12_m", [0.0, -7.2, 13.0], [0.0, -1.0, 0.0]),
        _c("pc2_r", [-14.8, 0.0, 19.0], [-1.0, 0.0, 0.0]),
        _c("pc2_l", [14.8, 0.0, 19.0], [1.0, 0.0, 0.0]),
        _c("c35_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
        _c("a8_m", [0.0, 0.0, 8.4], [0.0, 0.0, -1.0]),
        _c("a5_m", [0.0, 0.2, 16.0], [0.0, 1.0, 0.0]),
        _c("a9_m", [0.0, 0.0, 3.6], [0.0, 0.0, -1.0]),
        _c("a14_m", [0.0, 0.0, 21.8], [0.0, 0.0, 1.0]),
        _c("pc1_m", [0.0, 0.0, 17.6], [0.0, 0.0, 1.0]),
        _c("bp_m", [0.0, 8.2, 16.2], [0.0, 1.0, 0.0]),
        _gate([13.6, -4.0, 14.0], [1.0, 0.0, 0.0]),
    ])
    add_part("A-12", "A-12", "A-12 Yellow Twin 3-Fin Chest Intake Vents", "body", "A", "ps_yellow", [
        _c("chest_m", [0.0, -7.2, 13.0], [0.0, 1.0, 0.0]),
        _gate([11.8, -8.2, 13.0], [1.0, 0.0, 0.0]),
    ])
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        add_part(f"PC-2_{tag}", "PC-2", f"PC-2 Shoulder Swing Polycap Socket ({tag})", "body", "PC-002", "pe_polycap_grey", [
            _c("torso_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _c("arm_sock", [side * 2.0, 0.0, 0.0], [side, 0.0, 0.0], kind="polycap_socket"),
            _gate([0.0, 2.5, 0.0], [0.0, 1.0, 0.0]),
        ])
    add_part("C-35", "C-35", "C-35 Internal Torso Waist-Ball Socket Housing", "body", "C", "ps_dark_grey", [
        _c("chest_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
        _c("pc4_m", [0.0, 0.0, 2.0], [0.0, 0.0, -1.0]),
        _gate([5.6, 0.0, 4.6], [1.0, 0.0, 0.0]),
    ])
    add_part("PC-4_TORSO", "PC-4", "PC-4 Torso Internal Waist Polycap", "body", "PC-002", "pe_polycap_grey", [
        _c("sock_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
        _gate([2.0, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    add_part("A-8", "A-8", "A-8 Red Upper Core-Block Abdomen", "body", "A", "ps_red", [
        _c("chest_m", [0.0, 0.0, 8.4], [0.0, 0.0, 1.0]),
        _gate([10.0, 0.0, 6.4], [1.0, 0.0, 0.0]),
    ])
    add_part("A-5", "A-5", "A-5 Blue Rear Chest Armor Shell", "body", "A", "ps_blue", [
        _c("chest_m", [0.0, 0.2, 16.0], [0.0, -1.0, 0.0]),
        _gate([13.6, 4.0, 16.0], [1.0, 0.0, 0.0]),
    ])
    add_part("A-9", "A-9", "A-9 Red Lower Hourglass Abdomen Core", "body", "A", "ps_red", [
        _c("chest_m", [0.0, 0.0, 3.6], [0.0, 0.0, 1.0]),
        _gate([8.6, 0.0, 1.2], [1.0, 0.0, 0.0]),
    ])
    add_part("A-14", "A-14", "A-14 Yellow Stepped Ribbed Neck Collar", "body", "A", "ps_yellow", [
        _c("chest_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
        _gate([6.8, -2.0, 1.8], [1.0, 0.0, 0.0]),
    ])
    add_part("PC-1", "PC-1", "PC-1 Neck Double-Ball Polycap", "body", "PC-002", "pe_polycap_grey", [], rot_deg=[90.0, 0.0, 0.0], library_ref="polycaps/pc_002:PC-1")
    add_part("C-24", "C-24", "C-24 Dark-Grey Backpack Housing", "body", "C", "ps_dark_grey", [
        _c("torso_peg", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
        _c("noz_r", [-5.0, 4.8, -5.8], [0.0, 0.0, -1.0]),
        _c("noz_l", [5.0, 4.8, -5.8], [0.0, 0.0, -1.0]),
        _c("saber_r", [-9.8, 3.8, 6.4], saber_r_axis),
        _c("saber_l", [9.8, 3.8, 6.4], saber_l_axis),
        _gate([12.0, 3.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    for side, tag in ((-1.0, "R"), (1.0, "L")):
        add_part(f"C-36_{tag}", "C-36", f"C-36 Vernier Thruster Nozzle ({tag})", "body", "C", "ps_dark_grey", [
            _c("bp_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _gate([side * 2.8, 0.0, -2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"B-8_{tag}", "B-8", f"B-8 Beam Saber Hilt Main Grip ({tag})", "body", "B", "ps_white", [
            _c("bp_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _c("top_m", [0.0, 0.0, 14.5], [0.0, 0.0, 1.0]),
            _gate([1.3, 0.0, 7.25], [1.0, 0.0, 0.0]),
        ])
        add_part(f"B-9_{tag}", "B-9", f"B-9 Beam Saber Hilt Pommel Cap ({tag})", "body", "B", "ps_white", [
            _c("bot_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([1.3, 0.0, 1.8], [1.0, 0.0, 0.0]),
        ])

    # --- STEP 2: HEAD (7 parts mounted onto PC-1 in Step 5-1!) ---
    add_part("A-3", "A-3", "A-3 Red Internal Head Core & Chin", "head", "A", "ps_red", [
        _c("neck_socket", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0], kind="polycap_socket", preset="polycap_socket_4mm", gen=True, wall_mm=0.65, length_mm=2.4),
        _c("visor_peg", [0.0, -2.5, 4.3], [0.0, -1.0, 0.0], kind="peg", preset="snap_peg_1_5mm", gen=True, length_mm=2.0),
        _c("face_peg", [0.0, -2.5, 1.85], [0.0, -1.0, 0.0], kind="peg", preset="snap_peg_1_5mm", gen=True, length_mm=2.1),
        _c("rear_helmet_peg", [0.0, 3.3, 4.6], [0.0, 1.0, 0.0], kind="peg", preset="snap_peg_2mm", gen=True, length_mm=2.5),
        _c("front_helmet_peg", [0.0, -2.5, 6.8], [0.0, -1.0, 0.0], kind="peg", preset="snap_peg_2mm", gen=True, length_mm=2.3),
        _gate([2.2, 0.0, 4.0], [1.0, 0.0, 0.0]),
    ])
    add_part("A-1", "A-1", "A-1 Clear Yellow Dual-Eye Visor", "head", "A", "clear_yellow", [
        _c("visor_socket", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], kind="socket", preset="snap_socket_1_5mm"),
        _gate([-3.2, -0.5, 0.2], [-1.0, 0.0, 0.0]),
    ])
    add_part("B-25", "B-25", "B-25 White Faceplate Mask", "head", "B", "ps_white", [
        _c("face_socket", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], kind="socket", preset="snap_socket_1_5mm"),
        _gate([-2.3, -0.8, 0.0], [-1.0, 0.0, 0.0]),
    ])
    add_part("B-20", "B-20", "B-20 White Rear Helmet Shell", "head", "B", "ps_white", [
        _c("core_socket", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0], kind="socket", preset="snap_socket_2mm", gen=True, length_mm=2.5),
        _gate([5.8, -1.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    add_part("B-19", "B-19", "B-19 White Front Helmet Shell", "head", "B", "ps_white", [
        _c("core_socket", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], kind="socket", preset="snap_socket_2mm"),
        _c("vfin_slot", [0.0, -3.72, 0.05], [0.0, -1.0, 0.0], kind="slot", preset="slot_receiver_small"),
        _gate([-5.8, 1.0, 0.0], [-1.0, 0.0, 0.0]),
    ])
    add_part("B-21", "B-21", "B-21 White Sharp V-Fin Antenna", "head", "B", "ps_white", [
        _c("vfin_tab", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], kind="tab", preset="slot_tab_small", gen=True, length_mm=1.5),
        _c("crest_peg", [0.0, -1.20, 0.35], [0.0, -1.0, 0.0], kind="peg", preset="snap_peg_1_5mm", gen=True, diameter_mm=1.1, length_mm=1.1),
        _gate([6.2, 0.55, 4.20], [0.6, 0.0, 0.8]),
    ])
    add_part("A-2", "A-2", "A-2 Red Forehead Crest Jewel", "head", "A", "ps_red", [
        _c("crest_socket", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0], kind="socket", preset="snap_socket_1_5mm"),
        _gate([0.0, -0.5, 2.0], [0.0, 0.0, 1.0]),
    ])

    # --- STEPS 3 & 4: RIGHT ARM (15 parts) & LEFT ARM (15 parts) ---
    for side, tag, sub, elbow_pid, fa_rear, fa_front, palm_pid, back_pid in (
        (-1.0, "R", "arm_r", "C-2", "B-18", "B-15", "C-9", "C-8"),
        (1.0, "L", "arm_l", "C-1", "B-17", "B-16", "C-11", "C-5_L"),
    ):
        add_part(f"C-3_{tag}", "C-3", f"C-3 Upper Arm Core Frame ({tag})", sub, "C", "ps_dark_grey", [
            _c("shoulder_ball", [0.0, 0.0, 0.0], [-side, 0.0, 0.0], kind="polycap_ball"),
            _c("sh_mount", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("b10_m", [side * 2.4, 0.0, -6.4], [0.0, 0.0, 1.0]),
            _c("b11_m", [side * 2.4, 0.0, -12.0], [0.0, 0.0, -1.0]),
            _c("elbow_hinge", [side * 2.4, 0.0, -17.5], [0.0, 0.0, -1.0]),
            _gate([side * 4.8, 0.0, -8.8], [side, 0.0, 0.0]),
        ])
        add_part(f"B-13_{tag}", "B-13", f"B-13 Shoulder Armor Rear Shell ({tag})", sub, "B", "ps_white", [
            _c("arm_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _c("pc3_m", [side * 1.4, 0.0, 0.0], [-side, 0.0, 0.0]),
            _c("b14_m", [side * 4.0, -3.0, 0.0], [0.0, -1.0, 0.0]),
            _gate([side * 9.8, 2.0, 0.0], [side, 0.0, 0.0]),
        ])
        add_part(f"PC-3_{tag}", "PC-3", f"PC-3 Shoulder Polycap Socket ({tag})", sub, "PC-002", "pe_polycap_grey", [
            _c("sh_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _gate([0.0, 2.0, 0.0], [0.0, 1.0, 0.0]),
        ])
        add_part(f"B-14_{tag}", "B-14", f"B-14 Shoulder Armor Front Cap ({tag})", sub, "B", "ps_white", [
            _c("b13_m", [side * 4.0, -3.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 9.8, -5.0, 0.0], [side, 0.0, 0.0]),
        ])
        add_part(elbow_pid, elbow_pid, f"{elbow_pid} Lower Elbow & Forearm Core ({tag})", sub, "C", "ps_dark_grey", [
            _c("elbow_top", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("c6_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _c("c7_m", [0.0, 0.0, -15.2], [0.0, 0.0, -1.0]),
            _c("fa_rear_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _c("fa_front_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _c("b12_out", [side * 3.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _c("b12_in", [-side * 3.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _c("wrist_m", [0.0, 0.0, -16.0], [0.0, 0.0, -1.0]),
            _gate([side * 2.2, 0.0, -7.8], [side, 0.0, 0.0]),
        ])
        add_part(f"C-6_{tag}", "C-6", f"C-6 Elbow Double-Hinge Link ({tag})", sub, "C", "ps_dark_grey", [
            _c("el_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 2.6, 0.0, 0.0], [side, 0.0, 0.0]),
        ])
        add_part(f"C-7_{tag}", "C-7", f"C-7 Forearm Wrist & Rear Seam Lock ({tag})", sub, "C", "ps_dark_grey", [
            _c("el_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _gate([0.0, 4.4, 7.8], [0.0, 1.0, 0.0]),
        ])
        add_part(fa_rear, fa_rear, f"{fa_rear} Forearm Rear/Inner Armor ({tag})", sub, "B", "ps_white", [
            _c("core_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _gate([side * 4.0, 2.0, -7.0], [side, 0.0, 0.0]),
        ])
        fa_front_conns = [
            _c("core_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 4.0, -2.0, -7.0], [side, 0.0, 0.0]),
        ]
        if tag == "L":
            fa_front_conns.append(_c("shield_mount", [4.2, 0.0, -6.2], [1.0, 0.0, 0.0], kind="socket"))
        add_part(fa_front, fa_front, f"{fa_front} Forearm Front/Outer Armor ({tag})", sub, "B", "ps_white", fa_front_conns)
        for cap_side, cap_lbl in ((side, "OUT"), (-side, "IN")):
            add_part(f"B-12_{tag}_{cap_lbl}", "B-12", f"B-12 Circular Slotted Elbow Cap ({tag} {cap_lbl})", sub, "B", "ps_white", [
                _c("el_m", [0.0, 0.0, 0.0], [-cap_side, 0.0, 0.0]),
                _gate([0.0, 2.4, 0.0], [0.0, 1.0, 0.0]),
            ])
        add_part(f"B-10_{tag}", "B-10", f"B-10 Upper Bicep Sleeve ({tag})", sub, "B", "ps_white", [
            _c("arm_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([side * 3.4, 0.0, 0.0], [side, 0.0, 0.0]),
        ])
        add_part(f"B-11_{tag}", "B-11", f"B-11 Lower Bicep Sleeve ({tag})", sub, "B", "ps_white", [
            _c("arm_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _gate([side * 3.4, 0.0, 0.0], [side, 0.0, 0.0]),
        ])
        palm_conns = [
            _c("wrist_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("back_m", [side * 1.4, -0.1, -3.0], [side, 0.0, 0.0]),
            _gate([0.0, 2.4, -3.5], [0.0, 1.0, 0.0]),
        ]
        if tag == "R":
            palm_conns.append(_c("hand_grip", [0.0, -1.0, -3.2], [0.0, -0.707107, -0.707107]))
        add_part(palm_pid, palm_pid, f"{palm_pid} Manipulator Hand Palm ({tag})", sub, "C", "ps_dark_grey", palm_conns)
        back_code = "C-5" if back_pid.startswith("C-5") else back_pid
        add_part(back_pid, back_code, f"{back_code} Hand Backplate ({tag})", sub, "C", "ps_dark_grey", [
            _c("palm_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _gate([0.0, 2.5, 0.0], [0.0, 1.0, 0.0]),
        ])

    # --- STEPS 6 & 7: RIGHT LEG (22 parts) & LEFT LEG (22 parts) ---
    for side, tag, sub, hip_pid in ((-1.0, "R", "leg_r", "C-19"), (1.0, "L", "leg_l", "C-18")):
        add_part(hip_pid, hip_pid, f"{hip_pid} Hip-to-Thigh Swivel Core ({tag})", sub, "C", "ps_dark_grey", [
            _c("hip_socket", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0], kind="polycap_socket"),
            _c("pc6_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _c("b23_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("b22_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _c("knee_hinge", [0.0, 0.0, -21.5], [0.0, 0.0, -1.0]),
            _gate([side * 3.0, 0.0, -10.0], [side, 0.0, 0.0]),
        ])
        add_part(f"PC-6_{tag}", "PC-6", f"PC-6 Hip Ball Polycap Socket ({tag})", sub, "PC-002", "pe_polycap_grey", [
            _c("hip_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _gate([0.0, 2.2, 0.0], [0.0, 1.0, 0.0]),
        ])
        add_part(f"B-23_{tag}", "B-23", f"B-23 Upper Thigh Hip Cap ({tag})", sub, "B", "ps_white", [
            _c("hip_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([side * 5.0, 0.0, 0.0], [side, 0.0, 0.0]),
        ])
        add_part(f"B-22_{tag}", "B-22", f"B-22 Thigh Outer Armor Sleeve ({tag})", sub, "B", "ps_white", [
            _c("hip_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _gate([side * 5.2, 0.0, -10.0], [side, 0.0, 0.0]),
        ])
        add_part(f"C-14_{tag}", "C-14", f"C-14 Knee Double-Hinge Main Pillar ({tag})", sub, "C", "ps_dark_grey", [
            _c("knee_top", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("c15_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _c("c17_m", [side * 3.5, 0.0, 0.2], [side, 0.0, 0.0]),
            _c("c16_m", [-side * 3.5, 0.0, 0.2], [-side, 0.0, 0.0]),
            _c("b26_out", [side * 5.2, -0.2, 0.2], [side, 0.0, 0.0]),
            _c("b26_in", [-side * 5.2, -0.2, 0.2], [-side, 0.0, 0.0]),
            _c("b28_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _c("b27_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _c("pc8_top", [0.0, 0.0, -5.0], [0.0, 1.0, 0.0]),
            _c("pc8_bot", [0.0, 0.0, -30.0], [0.0, 1.0, 0.0]),
            _c("b24_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _c("c22_m", [0.0, 0.0, -36.0], [0.0, 0.0, -1.0]),
            _c("b30_m", [0.0, 0.0, -36.0], [0.0, -1.0, 0.0]),
            _c("b31_m", [0.0, 0.0, -36.0], [0.0, 1.0, 0.0]),
            _gate([side * 3.0, 0.6, -1.2], [side, 0.0, 0.0]),
        ])
        add_part(f"C-15_{tag}", "C-15", f"C-15 Knee Lower Hinge Block ({tag})", sub, "C", "ps_dark_grey", [
            _c("c14_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _gate([side * 3.0, 2.2, -2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"C-17_{tag}", "C-17", f"C-17 Knee Outer Drum Lock ({tag})", sub, "C", "ps_dark_grey", [
            _c("c14_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _gate([0.0, 2.8, 0.0], [0.0, 1.0, 0.0]),
        ])
        add_part(f"C-16_{tag}", "C-16", f"C-16 Knee Inner Drum Lock ({tag})", sub, "C", "ps_dark_grey", [
            _c("c14_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _gate([0.0, 2.8, 0.0], [0.0, 1.0, 0.0]),
        ])
        for cap_side, cap_lbl in ((side, "OUT"), (-side, "IN")):
            add_part(f"B-26_{tag}_{cap_lbl}", "B-26", f"B-26 Circular Slotted Knee Cap ({tag} {cap_lbl})", sub, "B", "ps_white", [
                _c("c14_m", [0.0, 0.0, 0.0], [-cap_side, 0.0, 0.0]),
                _gate([0.0, 2.6, 0.0], [0.0, 1.0, 0.0]),
            ])
        add_part(f"B-28_{tag}", "B-28", f"B-28 Lower Leg Inner Calf Shell ({tag})", sub, "B", "ps_white", [
            _c("c14_m", [0.0, 0.0, 0.0], [side, 0.0, 0.0]),
            _gate([-side * 5.0, 2.0, -16.0], [-side, 0.0, 0.0]),
        ])
        add_part(f"B-27_{tag}", "B-27", f"B-27 Lower Leg Outer Calf Shell ({tag})", sub, "B", "ps_white", [
            _c("c14_m", [0.0, 0.0, 0.0], [-side, 0.0, 0.0]),
            _gate([side * 5.0, 2.0, -16.0], [side, 0.0, 0.0]),
        ])
        for pos_lbl in ("TOP", "BOT"):
            add_part(f"PC-8_{tag}_{pos_lbl}", "PC-8", f"PC-8 Lower Leg Polycap ({tag} {pos_lbl})", sub, "PC-002", "pe_polycap_grey", [
                _c("c14_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
                _gate([2.0, 0.0, 0.0], [1.0, 0.0, 0.0]),
            ])
        add_part(f"B-24_{tag}", "B-24", f"B-24 Front Shin Armor & Kneecap ({tag})", sub, "B", "ps_white", [
            _c("c14_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 4.8, -5.0, -16.0], [side, 0.0, 0.0]),
        ])
        add_part(f"B-30_{tag}", "B-30", f"B-30 Front Bell-Bottom Ankle Guard ({tag})", sub, "B", "ps_white", [
            _c("c14_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
            _gate([side * 5.2, -3.0, -2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"B-31_{tag}", "B-31", f"B-31 Rear Bell-Bottom Ankle Guard ({tag})", sub, "B", "ps_white", [
            _c("c14_m", [0.0, 0.0, 0.0], [0.0, -1.0, 0.0]),
            _gate([side * 5.2, 3.0, -2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"C-22_{tag}", "C-22", f"C-22 Ankle Joint Upper Link ({tag})", sub, "C", "ps_dark_grey", [
            _c("c14_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("c23_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([side * 2.4, 0.0, 2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"C-23_{tag}", "C-23", f"C-23 Ankle Joint Lower Ball Stem ({tag})", sub, "C", "ps_dark_grey", [
            _c("c22_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("ankle_ball", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0], kind="polycap_ball"),
            _gate([side * 2.0, 0.0, -2.0], [side, 0.0, 0.0]),
        ])
        add_part(f"A-4_{tag}", "A-4", f"A-4 Red Gundam Foot Sole ({tag})", sub, "A", "ps_red", [
            _c("ankle_socket", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0], kind="polycap_socket"),
            _c("pc7_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _c("b29_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
            _gate([0.0, 8.6, -12.0], [0.0, 1.0, 0.0]),
        ], rot_deg=[0.0, 0.0, 90.0])
        add_part(f"PC-7_{tag}", "PC-7", f"PC-7 Foot Ankle Ball Polycap Socket ({tag})", sub, "PC-002", "pe_polycap_grey", [
            _c("sole_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([2.2, 0.0, -6.2], [1.0, 0.0, 0.0]),
        ])
        add_part(f"B-29_{tag}", "B-29", f"B-29 White Upper Foot Clog ({tag})", sub, "B", "ps_white", [
            _c("sole_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
            _gate([0.0, 7.6, -6.5], [0.0, 1.0, 0.0]),
        ], rot_deg=[0.0, 0.0, 90.0])

    # --- STEP 10: WEAPONS — BEAM RIFLE (6 parts) & SHIELD (5 parts) ---
    add_part("C-33", "C-33", "C-33 Beam Rifle Right Receiver & Barrel Core", "rifle", "C", "ps_dark_grey", [
        _c("grip_mount", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
        _c("c39_m", [0.7, -17.5, 5.8], [0.0, 0.0, 1.0]),
        _c("c37_m", [0.0, -20.2, 2.4], [0.0, 0.0, -1.0]),
        _c("c34_m", [0.0, -7.5, 4.6], [1.0, 0.0, 0.0]),
        _c("c38_m", [0.0, -45.6, 4.2], [0.0, -1.0, 0.0]),
        _gate([0.0, 6.0, 5.0], [0.0, 1.0, 0.0]),
    ], rot_deg=[0.0, 90.0, 90.0])
    add_part("C-39", "C-39", "C-39 Beam Rifle Circular Scope Frame", "rifle", "C", "ps_dark_grey", [
        _c("c33_m", [0.0, 0.0, 0.0], [0.0, 0.0, -1.0]),
        _c("a17_m", [1.3, -1.0, 3.8], [0.0, -1.0, 0.0]),
        _gate([2.2, 0.0, 3.8], [1.0, 0.0, 0.0]),
    ])
    add_part("A-17", "A-17", "A-17 Beam Rifle Yellow Targeting Scope Lens", "rifle", "A", "ps_yellow", [
        _c("c39_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
        _gate([1.7, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ])
    add_part("C-37", "C-37", "C-37 Beam Rifle Forward Foregrip", "rifle", "C", "ps_dark_grey", [
        _c("c33_m", [0.0, 0.0, 0.0], [0.0, 0.0, 1.0]),
        _gate([0.8, 0.0, -4.0], [1.0, 0.0, 0.0]),
    ])
    add_part("C-34", "C-34", "C-34 Beam Rifle Left Receiver Half", "rifle", "C", "ps_dark_grey", [
        _c("c33_m", [0.0, -7.5, 4.6], [-1.0, 0.0, 0.0]),
        _gate([2.0, -7.5, 4.6], [1.0, 0.0, 0.0]),
    ], rot_deg=[0.0, 90.0, 90.0])
    add_part("C-38", "C-38", "C-38 Beam Rifle Tapered Barrel Muzzle", "rifle", "C", "ps_dark_grey", [
        _c("c33_m", [0.0, 0.0, 0.0], [0.0, 1.0, 0.0]),
        _gate([1.8, -3.6, 0.0], [1.0, 0.0, 0.0]),
    ])

    add_part("B-7", "B-7", "B-7 Shield White Hexagonal Outer Frame", "shield", "B", "ps_white", [
        _c("arm_peg", [-3.2, 0.0, 0.0], [-1.0, 0.0, 0.0]),
        _c("a15_m", [1.6, 0.0, 0.0], [1.0, 0.0, 0.0]),
        _c("c20_m", [0.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
        _gate([1.8, 0.0, 24.0], [0.0, 0.0, 1.0]),
    ], rot_deg=[0.0, -90.0, 90.0])
    add_part("A-15", "A-15", "A-15 Shield Red Faceted Front Armor Plate", "shield", "A", "ps_red", [
        _c("b7_m", [0.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
        _c("a16_m", [2.1, 0.0, -14.0], [1.0, 0.0, 0.0]),
        _gate([2.0, 0.0, 21.6], [0.0, 0.0, 1.0]),
    ], rot_deg=[0.0, -90.0, 90.0])
    add_part("A-16", "A-16", "A-16 Shield Yellow 4-Point Federation Cross Star", "shield", "A", "ps_yellow", [
        _c("a15_m", [0.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
        _gate([0.7, 0.0, 15.0], [0.0, 0.0, 1.0]),
    ], rot_deg=[0.0, -90.0, 90.0])
    add_part("C-20", "C-20", "C-20 Shield Rear Mount Adapter & Inner Frame", "shield", "C", "ps_dark_grey", [
        _c("b7_m", [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]),
        _c("c21_m", [-1.0, 0.0, -14.0], [-1.0, 0.0, 0.0]),
        _gate([-0.5, 0.0, 14.0], [0.0, 0.0, 1.0]),
    ], rot_deg=[0.0, -90.0, 90.0])
    add_part("C-21", "C-21", "C-21 Shield Folding Grip Handle", "shield", "C", "ps_dark_grey", [
        _c("c20_m", [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]),
        _gate([-1.2, 3.2, 0.0], [0.0, 1.0, 0.0]),
    ])

    # --- OPTIONAL ARMAMENTS & EXPRESSIVE SPARE HANDS (100% Runner Completion: 15 parts) ---
    add_part("B-3", "B-3", "B-3 Rear Waist Hyper Bazooka Latch", "weapons_opt", "B", "ps_white", [
        _gate([4.3, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    for tag, side in (("R", -1.0), ("L", 1.0)):
        add_part(f"C-4_{tag}", "C-4", f"C-4 Spare Manipulator Hand Backplate ({tag})", "weapons_opt", "C", "ps_dark_grey", [
            _gate([0.0, 2.5, 0.0], [0.0, 1.0, 0.0]),
        ], optional_runner_only=True)
    add_part("C-5_R", "C-5", "C-5 Spare Manipulator Hand Backplate (R)", "weapons_opt", "C", "ps_dark_grey", [
        _gate([0.0, 2.5, 0.0], [0.0, 1.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-10", "C-10", "C-10 Spare Closed Fist Palm (R)", "weapons_opt", "C", "ps_dark_grey", [
        _gate([0.0, 2.4, -3.5], [0.0, 1.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-12", "C-12", "C-12 Expressive Splayed Open Hand (L)", "weapons_opt", "C", "ps_dark_grey", [
        _gate([6.8, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-13", "C-13", "C-13 Expressive Splayed Open Hand (R)", "weapons_opt", "C", "ps_dark_grey", [
        _gate([6.8, 0.0, 0.0], [1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-25", "C-25", "C-25 Hyper Bazooka Folding Trigger Grip", "weapons_opt", "C", "ps_dark_grey", [
        _gate([0.0, -2.0, 0.0], [0.0, -1.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-26", "C-26", "C-26 Hyper Bazooka Right Barrel & Breech Half", "weapons_opt", "C", "ps_dark_grey", [
        _gate([-39.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-27", "C-27", "C-27 Hyper Bazooka Left Barrel & Breech Half", "weapons_opt", "C", "ps_dark_grey", [
        _gate([-39.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-28", "C-28", "C-28 Hyper Bazooka Top Clip Latch", "weapons_opt", "C", "ps_dark_grey", [
        _gate([-3.8, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-29", "C-29", "C-29 Hyper Bazooka Rear Thruster Cap", "weapons_opt", "C", "ps_dark_grey", [
        _gate([-2.7, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("C-30", "C-30", "C-30 Hyper Bazooka Front Circular Muzzle", "weapons_opt", "C", "ps_dark_grey", [
        _gate([-4.2, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("SB-13_1", "SB-13-1", "SB-13 Clear Pink Beam Saber Energy Blade #1", "weapons_opt", "SB-13", "clear_pink", [
        _gate([-44.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)
    add_part("SB-13_2", "SB-13-2", "SB-13 Clear Pink Beam Saber Energy Blade #2", "weapons_opt", "SB-13", "clear_pink", [
        _gate([-44.0, 0.0, 0.0], [-1.0, 0.0, 0.0]),
    ], optional_runner_only=True)

    # =========================================================================
    # EXACT 9-STEP (+ STEP 10 WEAPONS) BANDAI MANUAL CHRONOLOGY!
    # =========================================================================

    # STEP 1: <ボディ BODY> (h191_m0006.JPG)
    add_step(1, "1-1", "1-1 Body Chest", "Snap Yellow Chest Vents (A-12) into Front Chest (A-6)", "A-12", "A-6", "chest_m", "a12_m", 12.0, [0, -12, 0], cam=[-22, 12])
    add_step(1, "1-2", "1-2 Body Polycaps", "Insert Shoulder Swing Polycaps (PC-2 x2) into Chest", "PC-2_R", "A-6", "torso_m", "pc2_r", 10.0, [-10, 0, 0], cam=[-22, 12])
    add_step(1, "1-2", "1-2 Body Polycaps", "Insert Shoulder Swing Polycaps (PC-2 x2) into Chest", "PC-2_L", "A-6", "torso_m", "pc2_l", 10.0, [10, 0, 0], cam=[-22, 12])
    add_step(1, "1-2b", "1-2 Body Core", "Assemble Internal Waist Socket (C-35 + PC-4)", "C-35", "A-6", "chest_m", "c35_m", 10.0, [0, 0, -10], cam=[-24, 10])
    add_step(1, "1-2b", "1-2 Body Core", "Assemble Internal Waist Socket (C-35 + PC-4)", "PC-4_TORSO", "C-35", "sock_m", "pc4_m", 8.0, [0, 0, -6], cam=[-24, 10])
    add_step(1, "1-3", "1-3 Body Abdomen", "Attach Red Upper Abdomen (A-8) under Chest", "A-8", "A-6", "chest_m", "a8_m", 10.0, [0, 0, -8], cam=[-20, 10])
    add_step(1, "1-4", "1-4 Body Rear", "Close Blue Rear Chest Armor Shell (A-5)", "A-5", "A-6", "chest_m", "a5_m", 12.0, [0, 12, 0], cam=[-78, 16])
    add_step(1, "1-5", "1-5 Body Core Block", "Snap Red Lower Hourglass Core Block (A-9)", "A-9", "A-6", "chest_m", "a9_m", 10.0, [0, 0, -10], cam=[-20, 10])
    add_step(1, "1-6", "1-6 Body Collar", "Lock Yellow Ribbed Collar (A-14) & Neck Polycap (PC-1)", "A-14", "A-6", "chest_m", "a14_m", 10.0, [0, 0, 10], cam=[-22, 18])
    add_step(1, "1-6", "1-6 Body Collar", "Lock Yellow Ribbed Collar (A-14) & Neck Polycap (PC-1)", "PC-1", "A-6", "torso_peg_bottom", "pc1_m", 10.0, [0, 0, 12], cam=[-22, 18])
    add_step(1, "1-7", "1-7 Body Backpack", "Mount Backpack (C-24) & Twin Verniers (C-36 x2)", "C-24", "A-6", "torso_peg", "bp_m", 14.0, [0, 16, 0], cam=[150, 16])
    add_step(1, "1-7", "1-7 Body Backpack", "Mount Backpack (C-24) & Twin Verniers (C-36 x2)", "C-36_R", "C-24", "bp_m", "noz_r", 8.0, [0, 4, -8], cam=[150, 16])
    add_step(1, "1-7", "1-7 Body Backpack", "Mount Backpack (C-24) & Twin Verniers (C-36 x2)", "C-36_L", "C-24", "bp_m", "noz_l", 8.0, [0, 4, -8], cam=[150, 16])
    add_step(1, "1-8", "1-8 Beam Sabers", "Assemble Twin White Beam Saber Hilts (B-8 + B-9 x2)", "B-8_R", "C-24", "bp_m", "saber_r", 10.0, [-4, 4, 10], cam=[150, 16])
    add_step(1, "1-8", "1-8 Beam Sabers", "Assemble Twin White Beam Saber Hilts (B-8 + B-9 x2)", "B-8_L", "C-24", "bp_m", "saber_l", 10.0, [4, 4, 10], cam=[150, 16])
    add_step(1, "1-8", "1-8 Beam Sabers", "Assemble Twin White Beam Saber Hilts (B-8 + B-9 x2)", "B-9_R", "B-8_R", "bot_m", "top_m", 8.0, [-2, 2, 8], cam=[150, 16])
    add_step(1, "1-8", "1-8 Beam Sabers", "Assemble Twin White Beam Saber Hilts (B-8 + B-9 x2)", "B-9_L", "B-8_L", "bot_m", "top_m", 8.0, [2, 2, 8], cam=[150, 16])

    # STEP 2: <頭部 HEAD> (h191_m0006.JPG — exact 1:1 sub-steps 2-1 .. 2-5!)
    add_step(2, "2-1", "2-1 Head Eyes", "Attach Clear Yellow Dual-Eye Visor (A-1) to Core (A-3)", "A-1", "A-3", "visor_socket", "visor_peg", 8.0, [0, -8, 0], cam=[-22, 10])
    add_step(2, "2-2", "2-2 Head Face", "Snap White Faceplate Mask (B-25) onto Head Core", "B-25", "A-3", "face_socket", "face_peg", 9.0, [0, -10, -1], cam=[-20, 10])
    add_step(2, "2-3", "2-3 Head Rear", "Slide White Rear Helmet Shell (B-20) over Core", "B-20", "A-3", "core_socket", "rear_helmet_peg", 10.0, [0, 10, 0], cam=[-42, 14])
    add_step(2, "2-4", "2-4 Head Front", "Lock White Front Helmet Shell (B-19)", "B-19", "A-3", "core_socket", "front_helmet_peg", 11.0, [0, -11, 2], cam=[-24, 10])
    add_step(2, "2-5", "2-5 Head V-Fin", "Insert V-Fin (B-21) & Red Forehead Crest (A-2)", "B-21", "B-19", "vfin_tab", "vfin_slot", 9.0, [0, -8, 2], cam=[-18, 12])
    add_step(2, "2-5", "2-5 Head V-Fin", "Insert V-Fin (B-21) & Red Forehead Crest (A-2)", "A-2", "B-21", "crest_socket", "crest_peg", 8.0, [0, -7, 1], cam=[-18, 12])

    # STEP 3 (RIGHT ARM) & STEP 4 (LEFT ARM) (h191_m0006/m0007.JPG)
    for mj, side, tag, elbow_pid, fa_rear, fa_front, palm_pid, back_pid, lbl in (
        (3, -1.0, "R", "C-2", "B-18", "B-15", "C-9", "C-8", "Right Arm"),
        (4, 1.0, "L", "C-1", "B-17", "B-16", "C-11", "C-5_L", "Left Arm"),
    ):
        az = -28.0 if side < 0 else 28.0
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Shoulder", f"Build {lbl} Shoulder Armor (B-13 + PC-3 + B-14)", f"B-13_{tag}", f"C-3_{tag}", "arm_m", "sh_mount", 10.0, [0, 0, 10], cam=[az, 14])
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Shoulder", f"Build {lbl} Shoulder Armor (B-13 + PC-3 + B-14)", f"PC-3_{tag}", f"B-13_{tag}", "sh_m", "pc3_m", 7.0, [-side * 6, 0, 0], cam=[az, 14])
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Shoulder", f"Build {lbl} Shoulder Armor (B-13 + PC-3 + B-14)", f"B-14_{tag}", f"B-13_{tag}", "b13_m", "b14_m", 9.0, [0, -10, 0], cam=[az, 14])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Frame", f"Assemble Double-Hinge Elbow Frame (C-3 + {elbow_pid} + C-6 + C-7)", elbow_pid, f"C-3_{tag}", "elbow_top", "elbow_hinge", 10.0, [0, 0, -12], joint_type="hinge", joint_name=f"elbow_{tag.lower()}", limits={"x_min": -145.0, "x_max": 0.0, "y_min": 0.0, "y_max": 0.0, "z_min": 0.0, "z_max": 0.0}, cam=[az, 10])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Frame", f"Assemble Double-Hinge Elbow Frame (C-3 + {elbow_pid} + C-6 + C-7)", f"C-6_{tag}", elbow_pid, "el_m", "c6_m", 8.0, [0, -8, 0], cam=[az, 10])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Frame", f"Assemble Double-Hinge Elbow Frame (C-3 + {elbow_pid} + C-6 + C-7)", f"C-7_{tag}", elbow_pid, "el_m", "c7_m", 8.0, [0, 0, -8], cam=[az, 10])
        add_step(mj, f"{mj}-3", f"{mj}-3 {lbl} Forearm Rear", f"Attach Forearm Rear Shell ({fa_rear})", fa_rear, elbow_pid, "core_m", "fa_rear_m", 10.0, [0, 10, 0], cam=[az, 10])
        add_step(mj, f"{mj}-4", f"{mj}-4 {lbl} Forearm Front", f"Close Forearm Front Shell ({fa_front})", fa_front, elbow_pid, "core_m", "fa_front_m", 10.0, [0, -10, 0], cam=[az, 10])
        add_step(mj, f"{mj}-5", f"{mj}-5 {lbl} Elbow Caps", "Snap Circular Slotted Elbow Caps (B-12 x2)", f"B-12_{tag}_OUT", elbow_pid, "el_m", "b12_out", 7.0, [side * 7, 0, 0], cam=[az, 10])
        add_step(mj, f"{mj}-5", f"{mj}-5 {lbl} Elbow Caps", "Snap Circular Slotted Elbow Caps (B-12 x2)", f"B-12_{tag}_IN", elbow_pid, "el_m", "b12_in", 7.0, [-side * 7, 0, 0], cam=[az, 10])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Bicep", "Slide Bicep Armor Sleeves (B-10 + B-11)", f"B-10_{tag}", f"C-3_{tag}", "arm_m", "b10_m", 8.0, [0, 0, 6], cam=[az, 12])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Bicep", "Slide Bicep Armor Sleeves (B-10 + B-11)", f"B-11_{tag}", f"C-3_{tag}", "arm_m", "b11_m", 8.0, [0, 0, -6], cam=[az, 12])
        add_step(mj, f"{mj}-7", f"{mj}-7 {lbl} Hand", f"Assemble & Mount {lbl} Hand ({palm_pid} + {back_pid.split('_')[0]})", palm_pid, elbow_pid, "wrist_m", "wrist_m", 9.0, [0, 0, -10], cam=[az, 8])
        add_step(mj, f"{mj}-7", f"{mj}-7 {lbl} Hand", f"Assemble & Mount {lbl} Hand ({palm_pid} + {back_pid.split('_')[0]})", back_pid, palm_pid, "palm_m", "back_m", 7.0, [side * 7, 0, 0], cam=[az, 8])

    # STEP 5: <上半身合体 UPPER BODY COMBINATION> (h191_m0007.JPG Section 5!)
    add_step(5, "5-1", "5-1 Combine Head", "Mount Completed [2] Head onto [1] Body Neck", "A-3", "PC-1", "neck_socket", "neck_ball_top", 12.0, [0, 0, 12], joint_type="ball", joint_name="neck", limits={"x_min": -22.0, "x_max": 24.0, "y_min": -55.0, "y_max": 55.0, "z_min": -16.0, "z_max": 16.0}, cam=[-22, 14], is_mate=True)
    add_step(5, "5-2", "5-2 Combine Right Arm", "Mount Completed [3] Right Arm onto [1] Body", "C-3_R", "PC-2_R", "shoulder_ball", "arm_sock", 18.0, [-18, 0, 0], joint_type="ball", joint_name="shoulder_r", limits={"x_min": -150.0, "x_max": 45.0, "y_min": -45.0, "y_max": 45.0, "z_min": -110.0, "z_max": 10.0}, cam=[-26, 12], is_mate=True)
    add_step(5, "5-3", "5-3 Combine Left Arm", "Mount Completed [4] Left Arm onto [1] Body", "C-3_L", "PC-2_L", "shoulder_ball", "arm_sock", 18.0, [18, 0, 0], joint_type="ball", joint_name="shoulder_l", limits={"x_min": -150.0, "x_max": 45.0, "y_min": -45.0, "y_max": 45.0, "z_min": -10.0, "z_max": 110.0}, cam=[26, 12], is_mate=True)

    # STEP 6 (RIGHT LEG) & STEP 7 (LEFT LEG) (h191_m0007/m0008.JPG)
    for mj, side, tag, hip_pid, lbl in ((6, -1.0, "R", "C-19", "Right Leg"), (7, 1.0, "L", "C-18", "Left Leg")):
        az = -26.0 if side < 0 else 26.0
        # 6-1/6-2: Knee & Ankle Inner Frame first on hip_pid so tree stays connected cleanly while following manual groups!
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Hip & Thigh", f"Assemble Hip Core ({hip_pid} + PC-6 + B-23 + B-22)", f"PC-6_{tag}", hip_pid, "hip_m", "pc6_m", 7.0, [side * 7, 0, 0], cam=[az, 10])
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Hip & Thigh", f"Assemble Hip Core ({hip_pid} + PC-6 + B-23 + B-22)", f"B-23_{tag}", hip_pid, "hip_m", "b23_m", 8.0, [0, 0, 8], cam=[az, 10])
        add_step(mj, f"{mj}-1", f"{mj}-1 {lbl} Hip & Thigh", f"Assemble Hip Core ({hip_pid} + PC-6 + B-23 + B-22)", f"B-22_{tag}", hip_pid, "hip_m", "b22_m", 10.0, [0, 0, -10], cam=[az, 10])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Knee Frame", "Build Double-Hinge Knee Frame (C-14 + C-15 + C-17 + C-16)", f"C-14_{tag}", hip_pid, "knee_top", "knee_hinge", 12.0, [0, 0, -14], joint_type="hinge", joint_name=f"knee_{tag.lower()}", limits={"x_min": 0.0, "x_max": 145.0, "y_min": 0.0, "y_max": 0.0, "z_min": 0.0, "z_max": 0.0}, cam=[az, 8])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Knee Frame", "Build Double-Hinge Knee Frame (C-14 + C-15 + C-17 + C-16)", f"C-15_{tag}", f"C-14_{tag}", "c14_m", "c15_m", 8.0, [0, 8, 0], cam=[az, 8])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Knee Frame", "Build Double-Hinge Knee Frame (C-14 + C-15 + C-17 + C-16)", f"C-17_{tag}", f"C-14_{tag}", "c14_m", "c17_m", 7.0, [side * 7, 0, 0], cam=[az, 8])
        add_step(mj, f"{mj}-2", f"{mj}-2 {lbl} Knee Frame", "Build Double-Hinge Knee Frame (C-14 + C-15 + C-17 + C-16)", f"C-16_{tag}", f"C-14_{tag}", "c14_m", "c16_m", 7.0, [-side * 7, 0, 0], cam=[az, 8])
        add_step(mj, f"{mj}-3", f"{mj}-3 {lbl} Knee Caps", "Snap Circular Slotted Knee Caps (B-26 x2)", f"B-26_{tag}_OUT", f"C-14_{tag}", "c14_m", "b26_out", 7.0, [side * 8, 0, 0], cam=[az, 8])
        add_step(mj, f"{mj}-3", f"{mj}-3 {lbl} Knee Caps", "Snap Circular Slotted Knee Caps (B-26 x2)", f"B-26_{tag}_IN", f"C-14_{tag}", "c14_m", "b26_in", 7.0, [-side * 8, 0, 0], cam=[az, 8])
        add_step(mj, f"{mj}-4", f"{mj}-4 {lbl} Calf Armor", "Close Lower Leg Calf Shells (B-28 + PC-8 x2 + B-27)", f"PC-8_{tag}_TOP", f"C-14_{tag}", "c14_m", "pc8_top", 6.0, [0, 6, 0], cam=[az, 6])
        add_step(mj, f"{mj}-4", f"{mj}-4 {lbl} Calf Armor", "Close Lower Leg Calf Shells (B-28 + PC-8 x2 + B-27)", f"PC-8_{tag}_BOT", f"C-14_{tag}", "c14_m", "pc8_bot", 6.0, [0, 6, 0], cam=[az, 6])
        add_step(mj, f"{mj}-4", f"{mj}-4 {lbl} Calf Armor", "Close Lower Leg Calf Shells (B-28 + PC-8 x2 + B-27)", f"B-28_{tag}", f"C-14_{tag}", "c14_m", "b28_m", 10.0, [-side * 10, 0, 0], cam=[az, 6])
        add_step(mj, f"{mj}-4", f"{mj}-4 {lbl} Calf Armor", "Close Lower Leg Calf Shells (B-28 + PC-8 x2 + B-27)", f"B-27_{tag}", f"C-14_{tag}", "c14_m", "b27_m", 10.0, [side * 10, 0, 0], cam=[az, 6])
        add_step(mj, f"{mj}-5", f"{mj}-5 {lbl} Shin & Knee", "Lock Front Shin Ridge & Kneecap (B-24)", f"B-24_{tag}", f"C-14_{tag}", "c14_m", "b24_m", 10.0, [0, -10, 0], cam=[az, 6])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Ankle Guard", "Assemble Bell-Bottom Ankle Guard (B-30 + B-31) & Ankle Joint (C-22 + C-23)", f"B-30_{tag}", f"C-14_{tag}", "c14_m", "b30_m", 9.0, [0, -9, 0], cam=[az, 4])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Ankle Guard", "Assemble Bell-Bottom Ankle Guard (B-30 + B-31) & Ankle Joint (C-22 + C-23)", f"B-31_{tag}", f"C-14_{tag}", "c14_m", "b31_m", 9.0, [0, 9, 0], cam=[az, 4])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Ankle Guard", "Assemble Bell-Bottom Ankle Guard (B-30 + B-31) & Ankle Joint (C-22 + C-23)", f"C-22_{tag}", f"C-14_{tag}", "c14_m", "c22_m", 8.0, [0, 0, -8], cam=[az, 4])
        add_step(mj, f"{mj}-6", f"{mj}-6 {lbl} Ankle Guard", "Assemble Bell-Bottom Ankle Guard (B-30 + B-31) & Ankle Joint (C-22 + C-23)", f"C-23_{tag}", f"C-22_{tag}", "c22_m", "c23_m", 7.0, [0, 0, -7], cam=[az, 4])
        add_step(mj, f"{mj}-7", f"{mj}-7 {lbl} Foot", "Assemble Gundam Foot (A-4 Red Sole + PC-7 + B-29 White Clog)", f"A-4_{tag}", f"C-23_{tag}", "ankle_socket", "ankle_ball", 12.0, [0, 0, -12], joint_type="ball", joint_name=f"ankle_{tag.lower()}", limits={"x_min": -35.0, "x_max": 35.0, "y_min": -25.0, "y_max": 25.0, "z_min": -28.0, "z_max": 28.0}, cam=[az, 4])
        add_step(mj, f"{mj}-7", f"{mj}-7 {lbl} Foot", "Assemble Gundam Foot (A-4 Red Sole + PC-7 + B-29 White Clog)", f"PC-7_{tag}", f"A-4_{tag}", "sole_m", "pc7_m", 8.0, [0, 0, 8], cam=[az, 4])
        add_step(mj, f"{mj}-7", f"{mj}-7 {lbl} Foot", "Assemble Gundam Foot (A-4 Red Sole + PC-7 + B-29 White Clog)", f"B-29_{tag}", f"A-4_{tag}", "sole_m", "b29_m", 9.0, [0, 0, 9], cam=[az, 4])

    # STEP 8: <腰部 WAIST> (h191_m0008.JPG Section 8!)
    add_step(8, "8-1", "8-1 Waist Rear Skirt", "Build Rear Skirt (B-6 + A-13 Yellow Blocks + B-2)", "B-6", "C-31", "pelvis_m", "rear_mount", 10.0, [0, 10, 0], cam=[150, 12])
    add_step(8, "8-1", "8-1 Waist Rear Skirt", "Build Rear Skirt (B-6 + A-13 Yellow Blocks + B-2)", "A-13", "B-6", "frame_m", "a13_m", 9.0, [0, 9, 0], cam=[150, 12])
    add_step(8, "8-1", "8-1 Waist Rear Skirt", "Build Rear Skirt (B-6 + A-13 Yellow Blocks + B-2)", "B-2", "B-6", "frame_m", "b2_m", 10.0, [0, 11, 0], cam=[150, 12])
    add_step(8, "8-2", "8-2 Waist Core & Hips", "Mount Waist Ball (PC-4) & Hip Swing Axle (C-32)", "PC-4_WAIST", "C-31", "bottom", "waist_top", 8.0, [0, 0, 8], cam=[-22, 12])
    add_step(8, "8-2", "8-2 Waist Core & Hips", "Mount Waist Ball (PC-4) & Hip Swing Axle (C-32)", "C-32", "C-31", "top", "hip_block", 8.0, [0, 0, -8], cam=[-22, 12])
    add_step(8, "8-3", "8-3 Front Skirts", "Attach Front Skirts (B-5 R/L) & Yellow Helium Blocks (A-10 + A-11)", "B-5_R", "C-31", "hinge", "skirt_f_r", 10.0, [0, -10, 0], joint_type="hinge", joint_name="skirt_f_r", limits={"x_min": -75.0, "x_max": 5.0, "y_min": 0.0, "y_max": 0.0, "z_min": 0.0, "z_max": 0.0}, cam=[-18, 10])
    add_step(8, "8-3", "8-3 Front Skirts", "Attach Front Skirts (B-5 R/L) & Yellow Helium Blocks (A-10 + A-11)", "B-5_L", "C-31", "hinge", "skirt_f_l", 10.0, [0, -10, 0], joint_type="hinge", joint_name="skirt_f_l", limits={"x_min": -75.0, "x_max": 5.0, "y_min": 0.0, "y_max": 0.0, "z_min": 0.0, "z_max": 0.0}, cam=[-18, 10])
    add_step(8, "8-3b", "8-3 Front Skirt Yellows", "Snap Yellow Helium Blocks (A-10, A-11) into Front Skirts", "A-10", "B-5_R", "skirt_m", "yellow_bay", 8.0, [0, -8, 0], cam=[-18, 10])
    add_step(8, "8-3b", "8-3 Front Skirt Yellows", "Snap Yellow Helium Blocks (A-10, A-11) into Front Skirts", "A-11", "B-5_L", "skirt_m", "yellow_bay", 8.0, [0, -8, 0], cam=[-18, 10])
    add_step(8, "8-4", "8-4 Center Crotch", "Mount Red Crotch Panel (A-7) & White V-Block Armor (B-1)", "A-7", "C-31", "pelvis_m", "front_a7", 9.0, [0, -9, 0], cam=[-16, 10])
    add_step(8, "8-4", "8-4 Center Crotch", "Mount Red Crotch Panel (A-7) & White V-Block Armor (B-1)", "B-1", "C-31", "pelvis_m", "front_b1", 10.0, [0, -10, 0], cam=[-16, 10])
    add_step(8, "8-5", "8-5 Side Skirts", "Attach Side Skirt Polycaps (PC-5 x2) & Armor (B-4 x2)", "PC-5_R", "C-31", "in_m", "skirt_s_r", 7.0, [-7, 0, 0], cam=[-24, 10])
    add_step(8, "8-5", "8-5 Side Skirts", "Attach Side Skirt Polycaps (PC-5 x2) & Armor (B-4 x2)", "PC-5_L", "C-31", "in_m", "skirt_s_l", 7.0, [7, 0, 0], cam=[-24, 10])
    add_step(8, "8-5", "8-5 Side Skirts", "Attach Side Skirt Polycaps (PC-5 x2) & Armor (B-4 x2)", "B-4_R", "PC-5_R", "hinge", "out_m", 10.0, [-10, 0, 0], cam=[-24, 10])
    add_step(8, "8-5", "8-5 Side Skirts", "Attach Side Skirt Polycaps (PC-5 x2) & Armor (B-4 x2)", "B-4_L", "PC-5_L", "hinge", "out_m", 10.0, [10, 0, 0], cam=[-24, 10])

    # STEP 9: <本体完成 FULL BODY COMBINATION> (h191_m0008.JPG Section 9!)
    add_step(9, "9-1", "9-1 Combine Upper Body", "Mount [5] Upper Body onto [8] Waist Ball Joint", "A-6", "PC-4_WAIST", "waist_socket", "torso_ball", 18.0, [0, 0, 18], joint_type="ball", joint_name="waist", limits={"x_min": -18.0, "x_max": 22.0, "y_min": -40.0, "y_max": 40.0, "z_min": -12.0, "z_max": 12.0}, cam=[-22, 10], is_mate=True)
    add_step(9, "9-2", "9-2 Combine Right Leg", "Attach [6] Right Leg to [8] Waist Right Hip", "C-19", "C-32", "hip_socket", "hip_r", 16.0, [-10, 0, -14], joint_type="ball", joint_name="hip_r", limits={"x_min": -95.0, "x_max": 45.0, "y_min": -35.0, "y_max": 35.0, "z_min": -75.0, "z_max": 10.0}, cam=[-20, 8], is_mate=True)
    add_step(9, "9-3", "9-3 Combine Left Leg", "Attach [7] Left Leg to [8] Waist Left Hip", "C-18", "C-32", "hip_socket", "hip_l", 16.0, [10, 0, -14], joint_type="ball", joint_name="hip_l", limits={"x_min": -95.0, "x_max": 45.0, "y_min": -35.0, "y_max": 35.0, "z_min": -10.0, "z_max": 75.0}, cam=[20, 8], is_mate=True)

    # STEP 10: <武器 WEAPONS> (h191_m0004.JPG Section 10 — Piece-by-Piece Rifle & Shield!)
    add_step(10, "10-1a", "10-1 Beam Rifle Scope", "Assemble Beam Rifle Scope (C-39 + A-17 Yellow Lens) onto C-33", "C-39", "C-33", "c33_m", "c39_m", 9.0, [0, 0, 9], cam=[-42, 12])
    add_step(10, "10-1a", "10-1 Beam Rifle Scope", "Assemble Beam Rifle Scope (C-39 + A-17 Yellow Lens) onto C-33", "A-17", "C-39", "c39_m", "a17_m", 7.0, [0, -7, 0], cam=[-42, 12])
    add_step(10, "10-1b", "10-1 Beam Rifle Body", "Attach Foregrip (C-37) & Close Left Receiver (C-34)", "C-37", "C-33", "c33_m", "c37_m", 8.0, [0, 0, -8], cam=[-42, 12])
    add_step(10, "10-1b", "10-1 Beam Rifle Body", "Attach Foregrip (C-37) & Close Left Receiver (C-34)", "C-34", "C-33", "c33_m", "c34_m", 10.0, [10, 0, 0], cam=[-42, 12])
    add_step(10, "10-1c", "10-1 Beam Rifle Muzzle", "Cap Barrel with Flash Hider Muzzle (C-38)", "C-38", "C-33", "c33_m", "c38_m", 10.0, [0, -10, 0], cam=[-42, 12])
    add_step(10, "10-1d", "10-1 Equip Beam Rifle", "Equip Completed 6-Part Beam Rifle in Right Hand (C-9)", "C-33", "C-9", "grip_mount", "hand_grip", 16.0, [-14, -14, 0], cam=[-28, 10], is_mate=True)

    add_step(10, "10-2a", "10-2 Shield Red Plate", "Snap Red Front Armor (A-15) onto White Shield Frame (B-7)", "A-15", "B-7", "b7_m", "a15_m", 12.0, [12, 0, 0], cam=[48, 12])
    add_step(10, "10-2b", "10-2 Shield Yellow Cross", "Lock Yellow 4-Point Federation Cross (A-16) onto Shield", "A-16", "A-15", "a15_m", "a16_m", 12.0, [12, 0, 0], cam=[48, 12])
    add_step(10, "10-2c", "10-2 Shield Mount & Grip", "Attach Rear Forearm Mount (C-20) & Folding Grip (C-21)", "C-20", "B-7", "b7_m", "c20_m", 10.0, [-10, 0, 0], cam=[128, 12])
    add_step(10, "10-2c", "10-2 Shield Mount & Grip", "Attach Rear Forearm Mount (C-20) & Folding Grip (C-21)", "C-21", "C-20", "c20_m", "c21_m", 9.0, [-9, 0, 0], cam=[128, 12])
    add_step(10, "10-2d", "10-2 Equip Shield", "Mount Completed 5-Part Shield onto Left Forearm (B-16)", "B-7", "B-16", "arm_peg", "shield_mount", 18.0, [18, 0, 0], cam=[28, 10], is_mate=True)

    # =========================================================================
    # EXACT 1:1 BANDAI MANUAL RUNNER TOPOLOGY & LAYOUT (ALL 5 RUNNERS: A, B, C, PC-002, SB-13!)
    # Directly traced from h191_m0005.JPG (Tier-1 CAD Parts List) + h191_r01..r03.jpg!
    # =========================================================================
    def _seg(p0: list[float], p1: list[float], dia: float = 3.0, mat: str | None = None) -> dict[str, Any]:
        d: dict[str, Any] = {"p0": p0, "p1": p1, "diameter_mm": dia}
        if mat:
            d["material_ref"] = mat
        return d

    runners_cfg = {
        "A": {
            "display_name": "Runner A (System Injection Multi-Color — 18 Parts)",
            "material_ref": "ps_red",
            "frame_size_mm": [160.0, 180.0],
            "origin_offset_mm": [-128.0, 96.0, -40.0],
            "color_zones": [
                {"material_ref": "clear_yellow", "x_min_mm": -84.0, "x_max_mm": -36.0, "y_min_mm": 58.0, "y_max_mm": 94.0},
                {"material_ref": "ps_blue", "x_min_mm": 0.0, "x_max_mm": 84.0, "y_min_mm": 18.0, "y_max_mm": 64.0},
                {"material_ref": "ps_yellow", "x_min_mm": -84.0, "x_max_mm": 84.0, "y_min_mm": -94.0, "y_max_mm": -20.0},
            ],
            "custom_rails": [
                # Top-left Clear Yellow box (A-1)
                _seg([0.03, 0.04], [0.27, 0.04], 3.2, "clear_yellow"),
                _seg([0.03, 0.04], [0.03, 0.16], 3.2, "clear_yellow"),
                _seg([0.03, 0.16], [0.27, 0.16], 3.0, "clear_yellow"),
                # Top-mid Red box (A-2, A-3) — Upper-right above v=0.18 is EMPTY!
                _seg([0.27, 0.04], [0.49, 0.04], 3.2, "ps_red"),
                _seg([0.27, 0.04], [0.27, 0.16], 2.6, "ps_red"),
                _seg([0.27, 0.16], [0.49, 0.16], 3.0, "ps_red"),
                _seg([0.49, 0.04], [0.49, 0.36], 3.4, "ps_red"),
                # Left Red main vertical & A-4 / A-7..9 dividers
                _seg([0.03, 0.16], [0.03, 0.60], 3.4, "ps_red"),
                _seg([0.03, 0.25], [0.49, 0.25], 2.8, "ps_red"),
                _seg([0.03, 0.41], [0.43, 0.41], 3.2, "ps_red"),
                _seg([0.15, 0.41], [0.15, 0.60], 2.4, "ps_red"),
                _seg([0.03, 0.60], [0.49, 0.60], 3.2, "ps_red"),
                # Upper-right Blue frame (A-5, A-6)
                _seg([0.49, 0.18], [0.96, 0.18], 3.2, "ps_blue"),
                _seg([0.96, 0.18], [0.96, 0.39], 3.2, "ps_blue"),
                _seg([0.58, 0.39], [0.96, 0.39], 3.0, "ps_blue"),
                # Mid-right Red frame (A-15 Red Shield)
                _seg([0.55, 0.41], [0.96, 0.41], 3.2, "ps_red"),
                _seg([0.96, 0.41], [0.96, 0.64], 3.2, "ps_red"),
                _seg([0.52, 0.64], [0.96, 0.64], 3.2, "ps_red"),
                _seg([0.49, 0.47], [0.49, 0.60], 3.4, "ps_red"),
                _seg([0.52, 0.60], [0.52, 0.64], 3.0, "ps_red"),
                # Bottom Yellow zones (A-10..14, A-16, A-17) with notched right step
                _seg([0.03, 0.60], [0.03, 0.87], 3.4, "ps_yellow"),
                _seg([0.49, 0.60], [0.49, 0.87], 3.4, "ps_yellow"),
                _seg([0.03, 0.72], [0.60, 0.72], 2.8, "ps_yellow"),
                _seg([0.28, 0.72], [0.28, 0.87], 2.6, "ps_yellow"),
                _seg([0.60, 0.72], [0.60, 0.765], 2.6, "ps_yellow"),
                _seg([0.81, 0.64], [0.81, 0.87], 3.2, "ps_yellow"),
                _seg([0.81, 0.74], [0.96, 0.74], 3.0, "ps_yellow"),
                _seg([0.96, 0.74], [0.96, 0.87], 3.2, "ps_yellow"),
                _seg([0.03, 0.87], [0.96, 0.87], 3.4, "ps_yellow"),
            ],
            "custom_rings": [
                {"center": [0.49, 0.41], "radius_mm": 9.8, "diameter_mm": 3.4, "material_ref": "ps_red"},
            ],
            "label_plate": {"center": [0.26, 0.22], "size_mm": [70.0, 7.2], "material_ref": "ps_red"},
        },
        "B": {
            "display_name": "Runner B (White Armor PS — 53 Parts)",
            "material_ref": "ps_white",
            "frame_size_mm": [245.0, 182.0],
            "origin_offset_mm": [108.0, 96.0, -40.0],
            "color_zones": [],
            "custom_rails": [
                # Outer perimeter
                _seg([0.05, 0.04], [0.98, 0.04], 3.4),
                _seg([0.98, 0.04], [0.98, 0.90], 3.4),
                _seg([0.02, 0.90], [0.98, 0.90], 3.4),
                _seg([0.05, 0.04], [0.05, 0.21], 3.2),
                _seg([0.02, 0.46], [0.02, 0.90], 3.4),
                # Major Horizontal Dividers
                _seg([0.05, 0.20], [0.28, 0.20], 2.8),
                _seg([0.125, 0.33], [0.28, 0.33], 2.4),
                _seg([0.40, 0.24], [0.525, 0.24], 2.4),
                _seg([0.525, 0.21], [0.98, 0.21], 3.0),
                _seg([0.02, 0.47], [0.48, 0.47], 3.4),
                _seg([0.57, 0.47], [0.98, 0.47], 3.4),
                _seg([0.02, 0.63], [0.17, 0.63], 2.6),
                _seg([0.02, 0.77], [0.17, 0.77], 2.6),
                _seg([0.17, 0.72], [0.525, 0.72], 3.0),
                _seg([0.525, 0.75], [0.89, 0.75], 3.0),
                # Major Vertical Dividers
                _seg([0.125, 0.04], [0.125, 0.47], 2.8),
                _seg([0.28, 0.04], [0.28, 0.47], 2.8),
                _seg([0.40, 0.04], [0.40, 0.47], 2.8),
                _seg([0.525, 0.04], [0.525, 0.41], 3.4),
                _seg([0.525, 0.52], [0.525, 0.90], 3.4),
                _seg([0.74, 0.04], [0.74, 0.21], 2.8),
                _seg([0.855, 0.04], [0.855, 0.21], 2.4),
                _seg([0.755, 0.21], [0.755, 0.47], 2.8),
                _seg([0.17, 0.47], [0.17, 0.90], 2.8),
                _seg([0.355, 0.72], [0.355, 0.90], 2.6),
                _seg([0.705, 0.47], [0.705, 0.75], 2.8),
                _seg([0.76, 0.75], [0.76, 0.90], 2.6),
                _seg([0.89, 0.47], [0.89, 0.90], 3.0),
            ],
            "custom_rings": [
                {"center": [0.525, 0.465], "radius_mm": 10.6, "diameter_mm": 3.4, "material_ref": "ps_white"},
            ],
            "label_plate": {"center": [0.032, 0.335], "size_mm": [8.2, 46.0], "material_ref": "ps_white"},
        },
        "C": {
            "display_name": "Runner C (Dark Grey Frame & Weapons PS — 51 Parts)",
            "material_ref": "ps_dark_grey",
            "frame_size_mm": [245.0, 162.0],
            "origin_offset_mm": [-90.0, -96.0, -40.0],
            "color_zones": [],
            "custom_rails": [
                # Outer perimeter
                _seg([0.03, 0.04], [0.98, 0.04], 3.4),
                _seg([0.98, 0.04], [0.98, 0.95], 3.4),
                _seg([0.03, 0.95], [0.98, 0.95], 3.4),
                _seg([0.03, 0.04], [0.03, 0.95], 3.4),
                # Major Horizontal Dividers
                _seg([0.03, 0.24], [0.50, 0.24], 3.0),
                _seg([0.03, 0.49], [0.455, 0.49], 3.4),
                _seg([0.545, 0.49], [0.98, 0.49], 3.4),
                _seg([0.03, 0.75], [0.57, 0.75], 3.0),
                _seg([0.57, 0.82], [0.98, 0.82], 3.0),
                # Major Vertical Dividers
                _seg([0.19, 0.04], [0.19, 0.24], 2.6),
                _seg([0.33, 0.04], [0.33, 0.24], 2.6),
                _seg([0.415, 0.04], [0.415, 0.24], 2.2),
                _seg([0.50, 0.04], [0.50, 0.43], 3.2),
                _seg([0.68, 0.04], [0.68, 0.22], 2.8),
                _seg([0.68, 0.39], [0.68, 0.49], 2.8),
                _seg([0.88, 0.04], [0.88, 0.49], 3.0),
                _seg([0.17, 0.24], [0.17, 0.49], 2.6),
                _seg([0.35, 0.24], [0.35, 0.49], 2.6),
                _seg([0.13, 0.49], [0.13, 0.95], 2.8),
                _seg([0.30, 0.49], [0.30, 0.75], 2.6),
                _seg([0.39, 0.49], [0.39, 0.75], 2.6),
                _seg([0.48, 0.55], [0.48, 0.75], 2.6),
                _seg([0.57, 0.55], [0.57, 0.95], 3.0),
                _seg([0.70, 0.49], [0.70, 0.82], 2.8),
                _seg([0.24, 0.75], [0.24, 0.95], 2.6),
                _seg([0.41, 0.75], [0.41, 0.95], 2.6),
                _seg([0.75, 0.82], [0.75, 0.95], 2.4),
                _seg([0.83, 0.82], [0.83, 0.95], 2.4),
            ],
            "custom_rings": [
                {"center": [0.50, 0.49], "radius_mm": 10.2, "diameter_mm": 3.4, "material_ref": "ps_dark_grey"},
            ],
            "label_plate": {"center": [0.78, 0.068], "size_mm": [46.0, 9.0], "material_ref": "ps_dark_grey"},
        },
        "PC-002": {
            "display_name": "Runner PC-002 (Polycap PE — 17 Parts)",
            "material_ref": "pe_polycap_grey",
            "frame_size_mm": [58.0, 82.0],
            "origin_offset_mm": [108.0, -96.0, -40.0],
            "color_zones": [],
            "custom_rails": [
                # Authentic L-stepped top-left box around PC-1!
                _seg([0.12, 0.03], [0.46, 0.03], 2.8),
                _seg([0.46, 0.03], [0.46, 0.17], 2.8),
                _seg([0.12, 0.03], [0.12, 0.94], 2.8),
                _seg([0.12, 0.17], [0.88, 0.17], 2.8),
                _seg([0.88, 0.17], [0.88, 0.94], 2.8),
                _seg([0.12, 0.94], [0.88, 0.94], 2.8),
                # Internal horizontal dividers
                _seg([0.12, 0.38], [0.88, 0.38], 2.4),
                _seg([0.12, 0.55], [0.88, 0.55], 2.4),
                _seg([0.12, 0.75], [0.88, 0.75], 2.4),
            ],
            "custom_rings": [],
            "label_plate": {"center": [0.58, 0.13], "size_mm": [13.5, 6.2], "material_ref": "pe_polycap_grey"},
        },
        "SB-13": {
            "display_name": "Runner SB-13 (Clear Pink Beam Saber Blades — 2 Parts)",
            "material_ref": "clear_pink",
            "frame_size_mm": [104.0, 32.0],
            "origin_offset_mm": [108.0, -162.0, -40.0],
            "color_zones": [],
            "custom_rails": [
                _seg([0.03, 0.34], [0.97, 0.34], 2.8, "clear_pink"),
                _seg([0.97, 0.34], [0.97, 0.90], 2.8, "clear_pink"),
                _seg([0.03, 0.90], [0.97, 0.90], 2.8, "clear_pink"),
                _seg([0.03, 0.34], [0.03, 0.90], 2.8, "clear_pink"),
                _seg([0.86, 0.34], [0.86, 0.90], 2.2, "clear_pink"),
            ],
            "custom_rings": [],
            "label_plate": {"center": [0.46, 0.17], "size_mm": [58.0, 7.6], "material_ref": "clear_pink"},
        },
    }

    # Local geometric bbox centers (cx, cy, cz) for off-center parts so every part's
    # VISUAL CENTER lands cleanly on its exact manual (u, v) coordinate and lies coplanar at Z=0!
    local_centers: dict[str, tuple[float, float, float]] = {
        "A-3": (0.0, 0.0, 3.8),
        "A-4_R": (0.0, -3.4, -11.5), "A-4_L": (0.0, -3.4, -11.5),
        "A-5": (0.0, 4.4, 16.6), "A-6": (0.0, -5.6, 12.5),
        "A-8": (0.0, 0.0, 6.6), "A-9": (0.0, 0.0, 1.2),
        "A-12": (0.0, -8.5, 13.0), "A-13": (0.0, 7.9, -0.2), "A-14": (0.0, -1.1, 2.0),
        "A-15": (1.3, 0.0, -8.1), "A-16": (0.7, 0.0, 0.0),
        "B-1": (0.0, -2.0, -1.2), "B-2": (0.0, 8.7, -1.0),
        "B-4_R": (0.0, 0.0, -5.7), "B-4_L": (0.0, 0.0, -5.7),
        "B-5_R": (0.0, 0.0, -5.9), "B-5_L": (0.0, 0.0, -5.9),
        "B-6": (0.0, 1.3, -0.5), "B-7": (0.5, 0.0, -8.0),
        "B-8_R": (0.0, 0.0, 7.25), "B-8_L": (0.0, 0.0, 7.25),
        "B-9_R": (0.0, 0.0, 1.85), "B-9_L": (0.0, 0.0, 1.85),
        "B-13_R": (-4.3, 2.0, 0.8), "B-13_L": (4.3, 2.0, 0.8),
        "B-14_R": (-4.3, -4.9, 0.8), "B-14_L": (4.3, -4.9, 0.8),
        "B-15": (0.0, -2.3, -7.0), "B-16": (0.0, -2.3, -7.0),
        "B-17": (0.0, 2.3, -7.0), "B-18": (0.0, 2.3, -7.0),
        "B-22_R": (0.0, 0.0, -11.3), "B-22_L": (0.0, 0.0, -11.3),
        "B-24_R": (0.0, -5.8, -13.7), "B-24_L": (0.0, -5.8, -13.7),
        "B-27_R": (-3.0, 2.0, -16.0), "B-28_R": (3.0, 2.0, -16.0),
        "B-27_L": (3.0, 2.0, -16.0), "B-28_L": (-3.0, 2.0, -16.0),
        "B-29_R": (0.0, -2.4, -6.3), "B-29_L": (0.0, -2.4, -6.3),
        "B-30_R": (0.0, -3.7, -1.7), "B-30_L": (0.0, -3.7, -1.7),
        "B-31_R": (0.0, 3.3, -1.7), "B-31_L": (0.0, 3.3, -1.7),
        "C-1": (0.0, 0.0, -8.0), "C-2": (0.0, 0.0, -8.0),
        "C-3_R": (-2.4, 0.0, -8.8), "C-3_L": (2.4, 0.0, -8.8),
        "C-7_R": (0.0, 2.0, 3.8), "C-7_L": (0.0, 2.0, 3.8),
        "C-9": (0.0, -0.4, -3.5), "C-10": (0.0, -0.4, -3.5), "C-11": (0.0, -0.4, -3.5),
        "C-18": (0.0, 0.2, -10.2), "C-19": (0.0, 0.2, -10.2),
        "C-22_R": (0.0, 0.0, 2.2), "C-22_L": (0.0, 0.0, 2.2),
        "C-23_R": (0.0, 0.0, -2.5), "C-23_L": (0.0, 0.0, -2.5),
        "C-26": (-0.5, 3.6, 0.0), "C-27": (-0.5, 3.6, 0.0),
        "C-33": (0.0, -19.0, 2.0), "C-34": (0.0, -19.0, 4.0),
        "C-35": (0.0, 0.0, 4.6), "C-36_R": (0.0, 0.0, -2.0), "C-36_L": (0.0, 0.0, -2.0),
        "C-37": (0.0, 0.0, -4.0), "C-38": (0.0, -3.6, 0.0), "C-39": (1.3, 0.0, 2.5),
        "PC-7_R": (0.0, 0.0, -6.2), "PC-7_L": (0.0, 0.0, -6.2),
        "SB-13_1": (-1.0, 0.0, 0.0), "SB-13_2": (-1.0, 0.0, 0.0),
    }

    # Exact normalized (u, v, rot_deg) directly measured from h191_m0005.JPG (Tier-1 CAD Parts List!)
    # u in [0..1] left->right, v in [0..1] top->bottom
    manual_layout: dict[str, tuple[float, float, list[float]]] = {
        # --- RUNNER A (18 parts) ---
        "A-1":   (0.16, 0.10, [-90.0, 0.0, 90.0]),
        "A-2":   (0.32, 0.10, [-90.0, 0.0, 0.0]),
        "A-3":   (0.41, 0.10, [-90.0, 0.0, 0.0]),
        "A-4_R": (0.15, 0.33, [0.0, 0.0, 90.0]),
        "A-4_L": (0.35, 0.33, [0.0, 0.0, -90.0]),
        "A-5":   (0.67, 0.285, [90.0, 0.0, 90.0]),   # Rear chest flat face UP, shoulders vertical!
        "A-6":   (0.84, 0.285, [-90.0, 0.0, 90.0]),  # Front chest face UP, cockpit pointing RIGHT (+X)!
        "A-7":   (0.09, 0.50, [-90.0, 0.0, 0.0]),
        "A-8":   (0.26, 0.51, [0.0, 0.0, -90.0]),    # Authentic U-shape open to RIGHT (+X)!
        "A-9":   (0.38, 0.51, [0.0, 0.0, 0.0]),
        "A-15":  (0.73, 0.525, [0.0, -90.0, 0.0]),   # Red Shield Plate HORIZONTAL, slit pointing RIGHT (+X)!
        "A-10":  (0.12, 0.66, [-90.0, 0.0, 0.0]),
        "A-11":  (0.20, 0.66, [-90.0, 0.0, 0.0]),
        "A-12":  (0.35, 0.66, [-90.0, 0.0, 0.0]),
        "A-13":  (0.15, 0.79, [-90.0, 0.0, 0.0]),
        "A-14":  (0.40, 0.795, [0.0, 0.0, -90.0]),
        "A-16":  (0.66, 0.79, [0.0, -90.0, 0.0]),    # Yellow 4-Point Cross HORIZONTAL matching manual_A #16!
        "A-17":  (0.885, 0.805, [-90.0, 0.0, 0.0]),
        # --- RUNNER B (53 parts — 100% complete including B-3!) ---
        "B-9_R":      (0.088, 0.085, [0.0, 0.0, 0.0]),
        "B-9_L":      (0.088, 0.145, [0.0, 0.0, 0.0]),
        "B-8_R":      (0.088, 0.265, [-90.0, 0.0, 0.0]),
        "B-8_L":      (0.088, 0.400, [-90.0, 0.0, 0.0]),
        "B-12_R_OUT": (0.168, 0.085, [0.0, 90.0, 0.0]),
        "B-12_R_IN":  (0.236, 0.085, [0.0, 90.0, 0.0]),
        "B-12_L_OUT": (0.168, 0.155, [0.0, 90.0, 0.0]),
        "B-12_L_IN":  (0.236, 0.155, [0.0, 90.0, 0.0]),
        "B-11_R":     (0.168, 0.270, [0.0, 0.0, 0.0]),
        "B-11_L":     (0.236, 0.270, [0.0, 0.0, 0.0]),
        "B-10_R":     (0.168, 0.405, [0.0, 0.0, 0.0]),
        "B-10_L":     (0.236, 0.405, [0.0, 0.0, 0.0]),
        "B-14_R":     (0.335, 0.100, [-90.0, 0.0, 0.0]),
        "B-13_R":     (0.335, 0.195, [-90.0, 0.0, 0.0]),
        "B-14_L":     (0.335, 0.305, [-90.0, 0.0, 0.0]),
        "B-13_L":     (0.335, 0.410, [-90.0, 0.0, 0.0]),
        "B-18":       (0.458, 0.095, [-90.0, 0.0, 90.0]),
        "B-17":       (0.458, 0.175, [-90.0, 0.0, 90.0]),
        "B-16":       (0.458, 0.295, [-90.0, 0.0, 90.0]),
        "B-15":       (0.458, 0.375, [-90.0, 0.0, 90.0]),
        "B-29_R":     (0.585, 0.125, [0.0, 0.0, 0.0]),
        "B-29_L":     (0.672, 0.125, [0.0, 0.0, 0.0]),
        "B-31_R":     (0.798, 0.090, [-90.0, 0.0, 90.0]),
        "B-30_R":     (0.915, 0.090, [-90.0, 0.0, -90.0]),
        "B-30_L":     (0.798, 0.162, [-90.0, 0.0, 90.0]),
        "B-31_L":     (0.915, 0.162, [-90.0, 0.0, -90.0]),
        # B-27 / B-28 FLAT curved calf profile facing UP, mirrored pairs matching manual_B #27/#28!
        "B-27_R":     (0.585, 0.330, [0.0, 90.0, -90.0]),
        "B-28_R":     (0.695, 0.330, [0.0, -90.0, 90.0]),
        "B-27_L":     (0.815, 0.330, [0.0, -90.0, 90.0]),
        "B-28_L":     (0.920, 0.330, [0.0, 90.0, -90.0]),
        "B-4_R":      (0.065, 0.555, [0.0, -90.0, 0.0]),
        "B-4_L":      (0.122, 0.555, [0.0, 90.0, 0.0]),
        "B-7":        (0.350, 0.600, [0.0, -90.0, 0.0]),   # White Shield Frame HORIZONTAL matching manual_B #7!
        "B-2":        (0.062, 0.700, [-90.0, 0.0, 0.0]),   # Compact vertical rear cover plate!
        "B-3":        (0.122, 0.700, [0.0, 0.0, 0.0]),     # U-shaped Bazooka waist latch!
        "B-1":        (0.095, 0.835, [-90.0, 0.0, 90.0]),
        "B-5_R":      (0.232, 0.810, [-90.0, 0.0, 0.0]),
        "B-5_L":      (0.298, 0.810, [-90.0, 0.0, 0.0]),
        "B-6":        (0.435, 0.810, [-90.0, 0.0, 0.0]),   # Wide Rear Waist Skirt with twin windows!
        "B-22_R":     (0.588, 0.555, [-90.0, 0.0, 0.0]),
        "B-22_L":     (0.588, 0.665, [-90.0, 0.0, 0.0]),
        "B-23_R":     (0.658, 0.555, [0.0, 0.0, 0.0]),
        "B-23_L":     (0.658, 0.665, [0.0, 0.0, 0.0]),
        "B-24_R":     (0.758, 0.605, [-90.0, 0.0, 0.0]),
        "B-24_L":     (0.842, 0.605, [-90.0, 0.0, 0.0]),
        "B-26_R_OUT": (0.935, 0.525, [0.0, 90.0, 0.0]),
        "B-26_R_IN":  (0.935, 0.595, [0.0, 90.0, 0.0]),
        "B-26_L_OUT": (0.935, 0.670, [0.0, 90.0, 0.0]),
        "B-26_L_IN":  (0.935, 0.745, [0.0, 90.0, 0.0]),
        "B-19":       (0.592, 0.825, [0.0, 0.0, -90.0]),   # Front helmet flat U-profile open RIGHT!
        "B-20":       (0.692, 0.825, [0.0, 0.0, -90.0]),   # Rear helmet flat dome RIGHT!
        "B-21":       (0.825, 0.830, [-90.0, 0.0, 180.0]), # V-fin chevron pointing UP (^) matching manual_B #21!
        "B-25":       (0.935, 0.835, [-90.0, 0.0, 0.0]),
        # --- RUNNER C (51 parts — 100% COMPLETE with Hyper Bazooka C-25..30 & ALL Hands C-4/5/10/12/13!) ---
        "C-1":    (0.080, 0.140, [-90.0, 0.0, 0.0]),
        "C-2":    (0.145, 0.140, [-90.0, 0.0, 0.0]),
        "C-3_R":  (0.235, 0.145, [-90.0, 0.0, 0.0]),
        "C-3_L":  (0.285, 0.145, [-90.0, 0.0, 0.0]),
        "C-4_R":  (0.370, 0.105, [0.0, 90.0, 0.0]),
        "C-5_R":  (0.455, 0.105, [0.0, 90.0, 0.0]),
        "C-4_L":  (0.370, 0.180, [0.0, 90.0, 0.0]),
        "C-5_L":  (0.455, 0.180, [0.0, 90.0, 0.0]),
        # Hyper Bazooka top-right block (C-25..C-30) — fills the entire upper-right half!
        "C-25":   (0.585, 0.145, [0.0, 0.0, 0.0]),
        "C-26":   (0.695, 0.225, [0.0, 0.0, 0.0]),         # Bazooka barrel LEFT, breech pointing UP (+Y)!
        "C-27":   (0.695, 0.365, [180.0, 0.0, 0.0]),       # Bazooka barrel LEFT, breech pointing DOWN (-Y)!
        "C-28":   (0.928, 0.135, [0.0, 0.0, 0.0]),
        "C-29":   (0.928, 0.285, [0.0, 0.0, 0.0]),
        "C-30":   (0.928, 0.420, [0.0, 0.0, 0.0]),
        # Mid-left elbows & ALL hands (C-6..C-13)
        "C-6_R":  (0.075, 0.315, [-90.0, 0.0, 0.0]),
        "C-6_L":  (0.075, 0.420, [-90.0, 0.0, 0.0]),
        "C-7_R":  (0.128, 0.315, [-90.0, 0.0, 0.0]),
        "C-7_L":  (0.128, 0.420, [-90.0, 0.0, 0.0]),
        "C-8":    (0.215, 0.315, [0.0, 90.0, 0.0]),
        "C-9":    (0.225, 0.425, [-90.0, 0.0, 90.0]),
        "C-10":   (0.295, 0.315, [-90.0, 0.0, 90.0]),
        "C-11":   (0.295, 0.425, [-90.0, 0.0, 90.0]),
        "C-12":   (0.422, 0.315, [0.0, 0.0, 0.0]),         # Expressive 5-finger splayed open hand L!
        "C-13":   (0.422, 0.420, [0.0, 0.0, 0.0]),         # Expressive 5-finger splayed open hand R!
        # Lower-left legs & shield mount (C-14..C-24)
        "C-14_R": (0.080, 0.580, [-90.0, 0.0, 0.0]),
        "C-14_L": (0.080, 0.695, [-90.0, 0.0, 0.0]),
        "C-15_R": (0.080, 0.815, [-90.0, 0.0, 0.0]),
        "C-15_L": (0.080, 0.895, [-90.0, 0.0, 0.0]),
        "C-16_R": (0.185, 0.575, [0.0, 90.0, 0.0]),
        "C-17_R": (0.185, 0.675, [0.0, 90.0, 0.0]),
        "C-17_L": (0.255, 0.575, [0.0, 90.0, 0.0]),
        "C-16_L": (0.255, 0.675, [0.0, 90.0, 0.0]),
        "C-18":   (0.345, 0.555, [-90.0, 0.0, 0.0]),
        "C-19":   (0.345, 0.692, [-90.0, 0.0, 0.0]),
        "C-20":   (0.432, 0.635, [0.0, -90.0, 90.0]),      # Authentic compact 7.5 x 22mm shield mount!
        "C-21":   (0.525, 0.660, [0.0, 90.0, 0.0]),
        "C-22_R": (0.185, 0.815, [-90.0, 0.0, 90.0]),
        "C-22_L": (0.185, 0.895, [-90.0, 0.0, 90.0]),
        "C-23_R": (0.295, 0.855, [-90.0, 0.0, 0.0]),
        "C-23_L": (0.355, 0.855, [-90.0, 0.0, 0.0]),
        "C-24":   (0.490, 0.855, [-90.0, 0.0, 0.0]),
        # Lower-right waist & Beam Rifle (C-31..C-39) — barrels pointing LEFT (-X)!
        "C-31":   (0.635, 0.605, [-90.0, 0.0, 0.0]),
        "C-32":   (0.635, 0.745, [-90.0, 0.0, 0.0]),
        "C-33":   (0.835, 0.610, [0.0, 90.0, -90.0]),      # Beam Rifle barrel LEFT (-X), grip UP (+Y)!
        "C-34":   (0.835, 0.735, [0.0, 90.0, -90.0]),      # Beam Rifle left half barrel LEFT (-X)!
        "C-35":   (0.625, 0.885, [0.0, 0.0, 0.0]),
        "C-36_R": (0.680, 0.885, [0.0, 0.0, 0.0]),
        "C-36_L": (0.720, 0.885, [0.0, 0.0, 0.0]),
        "C-37":   (0.800, 0.885, [0.0, 90.0, 90.0]),
        "C-38":   (0.868, 0.885, [0.0, 0.0, 0.0]),
        "C-39":   (0.925, 0.885, [-90.0, 0.0, 0.0]),
        # --- RUNNER PC-002 (17 parts) ---
        "PC-1":       (0.285, 0.100, [0.0, 90.0, 0.0]),
        "PC-2_R":     (0.270, 0.275, [0.0, 0.0, 0.0]),
        "PC-2_L":     (0.435, 0.275, [0.0, 0.0, 0.0]),
        "PC-3_R":     (0.610, 0.275, [0.0, 90.0, 0.0]),
        "PC-3_L":     (0.755, 0.275, [0.0, 90.0, 0.0]),
        "PC-4_TORSO": (0.250, 0.465, [0.0, 0.0, 0.0]),
        "PC-4_WAIST": (0.395, 0.465, [0.0, 0.0, 0.0]),
        "PC-5_R":     (0.575, 0.465, [0.0, 0.0, 0.0]),
        "PC-5_L":     (0.735, 0.465, [0.0, 0.0, 0.0]),
        "PC-6_R":     (0.265, 0.650, [0.0, 0.0, 0.0]),
        "PC-6_L":     (0.405, 0.650, [0.0, 0.0, 0.0]),
        "PC-7_R":     (0.575, 0.650, [0.0, 0.0, 0.0]),
        "PC-7_L":     (0.735, 0.650, [0.0, 0.0, 0.0]),
        "PC-8_R_TOP": (0.245, 0.845, [0.0, 0.0, 0.0]),
        "PC-8_R_BOT": (0.415, 0.845, [0.0, 0.0, 0.0]),
        "PC-8_L_TOP": (0.585, 0.845, [0.0, 0.0, 0.0]),
        "PC-8_L_BOT": (0.755, 0.845, [0.0, 0.0, 0.0]),
        # --- RUNNER SB-13 (2 parts — Clear Pink Beam Saber Blades, tangs on RIGHT matching manual & real photo!) ---
        "SB-13_1":    (0.495, 0.515, [0.0, 0.0, 180.0]),
        "SB-13_2":    (0.495, 0.725, [0.0, 0.0, 180.0]),
    }

    by_runner: dict[str, list[dict[str, Any]]] = {"A": [], "B": [], "C": [], "PC-002": [], "SB-13": []}
    for p in parts:
        rid = p["runner_id"]
        by_runner[rid].append(p)
        fw, fh = runners_cfg[rid]["frame_size_mm"]
        u, v, rot = manual_layout[p["part_id"]]
        tx = (u - 0.5) * fw
        ty = (0.5 - v) * fh
        lc = local_centers.get(p["part_id"], (0.0, 0.0, 0.0))
        rcx, rcy, rcz = _rotate_xyz_vec(lc, rot)
        p["runner_placement"]["position_mm"] = [round(tx - rcx, 2), round(ty - rcy, 2), round(-rcz, 2)]
        p["runner_placement"]["rotation_deg"] = rot

    runners_list = []
    for rid in ("A", "B", "C", "PC-002", "SB-13"):
        cfg = runners_cfg[rid]
        runners_list.append({
            "runner_id": rid,
            "display_name": cfg["display_name"],
            "material_ref": cfg["material_ref"],
            "frame_size_mm": cfg["frame_size_mm"],
            "origin_offset_mm": cfg["origin_offset_mm"],
            "outer_rail_diameter_mm": 3.2 if rid not in ("PC-002", "SB-13") else 2.8,
            "sub_rail_diameter_mm": 2.0 if rid not in ("PC-002", "SB-13") else 1.8,
            "color_zones": cfg["color_zones"],
            "custom_rails": cfg["custom_rails"],
            "custom_rings": cfg["custom_rings"],
            "label_plate": cfg["label_plate"],
            "part_ids": [p["part_id"] for p in by_runner[rid]],
        })

    bp = {
        "kit_meta": {
            "grade": "hg",
            "kit_id": "h191",
            "name": "HGUC #191 RX-78-2 Gundam [Revive] Full Kit (1:1 Manual BOM)",
            "scale": "1/144",
            "canonical_height_m": 18.0,
            "dalong_url": "https://www.dalong.net/reviews/hg/h191/h191_i.htm",
            "sub_assembly": "full",
            "root_part_id": "C-31",
            "root_world_offset_mm": [0.0, 0.0, 75.5],
            "timeline_frames": 600,
            "sub_assembly_stages": {
                "body":   {"build_offset_mm": [0.0, 0.0, 20.0],   "root_part_id": "A-6",   "build_major_step": 1, "final_mate_step": 9,  "camera_angle_deg": [-22.0, 12.0]},
                "head":   {"build_offset_mm": [0.0, 0.0, 44.0],   "root_part_id": "A-3",   "build_major_step": 2, "intermediate_mate_step": 5, "intermediate_offset_mm": [0.0, 0.0, 20.0], "final_mate_step": 9, "camera_angle_deg": [-22.0, 12.0]},
                "arm_r":  {"build_offset_mm": [-26.0, 0.0, 20.0], "root_part_id": "C-3_R", "build_major_step": 3, "intermediate_mate_step": 5, "intermediate_offset_mm": [0.0, 0.0, 20.0], "final_mate_step": 9, "camera_angle_deg": [-28.0, 12.0]},
                "arm_l":  {"build_offset_mm": [26.0, 0.0, 20.0],  "root_part_id": "C-3_L", "build_major_step": 4, "intermediate_mate_step": 5, "intermediate_offset_mm": [0.0, 0.0, 20.0], "final_mate_step": 9, "camera_angle_deg": [28.0, 12.0]},
                "leg_r":  {"build_offset_mm": [-16.0, 0.0, -14.0],"root_part_id": "C-19",  "build_major_step": 6, "final_mate_step": 9,  "camera_angle_deg": [-26.0, 8.0]},
                "leg_l":  {"build_offset_mm": [16.0, 0.0, -14.0], "root_part_id": "C-18",  "build_major_step": 7, "final_mate_step": 9,  "camera_angle_deg": [26.0, 8.0]},
                "waist":  {"build_offset_mm": [0.0, 0.0, 0.0],    "root_part_id": "C-31",  "build_major_step": 8, "camera_angle_deg": [-20.0, 12.0]},
                "rifle":  {"build_offset_mm": [-22.0, -16.0, 0.0],"root_part_id": "C-33",  "build_major_step": 10,"final_mate_step": 10, "camera_angle_deg": [-40.0, 12.0]},
                "shield": {"build_offset_mm": [24.0, 0.0, 0.0],   "root_part_id": "B-7",   "build_major_step": 10,"final_mate_step": 10, "camera_angle_deg": [44.0, 12.0]},
            },
            "clearance_profile": "digital",
            "expected_bbox_mm": {
                "width_mm": [45.0, 88.0],
                "depth_mm": [30.0, 88.0],
                "height_mm": [118.0, 134.0],
            },
            "fidelity_references": {
                "front_iso": {"source_rel_path": "review/h191_02.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "03_assembled_front_iso.png"},
                "rear_iso": {"source_rel_path": "review/h191_03.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "04_assembled_rear_iso.png"},
            },
        },
        "runners": runners_list,
        "parts": parts,
        "assembly_steps": steps,
    }
    return bp


def main() -> None:
    bp = build_blueprint()
    out_path = REPO_ROOT / "data" / "kits" / "hg" / "h191" / "full.json"
    out_path.write_text(json.dumps(bp, ensure_ascii=False, indent=2), encoding="utf-8")
    by_r = {r["runner_id"]: len(r["part_ids"]) for r in bp["runners"]}
    print(f"Generated {out_path}")
    print(f"Total 1:1 parts: {len(bp['parts'])} | By runner: {by_r} | Total steps: {len(bp['assembly_steps'])}")


if __name__ == "__main__":
    main()
