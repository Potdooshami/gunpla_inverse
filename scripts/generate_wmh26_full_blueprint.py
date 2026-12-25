"""Deterministic Generator for 1:1 Bandai Manual HG WfM #26 Gundam Calibarn Full Blueprint.

Strictly follows `docs/SPEC.md`:
  - Emits pure declarative JSON `data/kits/hg/wmh26/full.json` compiled by the
    kit-agnostic Layer 1 engine (`src/blender_gen/run_blender_build.py`).
  - Single-Source-of-Truth: EVERY ONE of the 149 physical parts across ALL 9
    Bandai runners (A: 28, B: 31, C: 27, D1: 26, D2: 20, E: 9, F: 2, BA-0: 4,
    SB-9: 2) is ONE single `PART_*` mesh that sits inside its cylindrical Bandai
    runner gate at Frame 1, previews in 3D on runner hover, and snaps together
    in official Bandai manual order into the completed, rigid-bone rigged
    HG WfM #26 X-EX01 Gundam Calibarn!
  - Highlights:
      * 4-Color System Injection Runner A (Crimson Red, Frame Grey, Clear Green, Yellow)
      * In-Mold Rainbow Permet Score 8 V-Fin (F-1) & Chest Shell Unit (F-2)
      * Clear Smoke Permet Shell Covers (E-1..E-8)
      * Iconic Variable Rod Rifle (Broomstick Barrel C-1/C-21 + 4x Quadra Thrusters C-7/A-12/A-13/A-14 + Sub-Arm B-28/B-31)
      * 11-Bit Escutcheon Shield (A-10 + C-12..C-20 + A-8) on Left Forearm
      * Included Clear Display Stand (BA-0) & Clear Blue Beam Sabers x2 (SB-9)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]


def _unit(v: list[float]) -> list[float]:
    arr = np.array(v, dtype=float)
    n = float(np.linalg.norm(arr))
    if n < 1e-8:
        return [0.0, 0.0, 1.0]
    arr = arr / n
    return [round(float(x), 6) for x in arr]


def _axis_rot3(axis: list[float]) -> np.ndarray:
    v = np.array(axis, dtype=float)
    v = v / max(float(np.linalg.norm(v)), 1e-9)
    z = np.array([0.0, 0.0, 1.0])
    d = float(np.dot(z, v))
    if d > 0.99999:
        return np.eye(3)
    if d < -0.99999:
        return np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])
    ax = np.cross(z, v)
    ax /= float(np.linalg.norm(ax))
    ang = math.acos(max(-1.0, min(1.0, d)))
    K = np.array([[0.0, -ax[2], ax[1]], [ax[2], 0.0, -ax[0]], [-ax[1], ax[0], 0.0]])
    return np.eye(3) + math.sin(ang) * K + (1.0 - math.cos(ang)) * (K @ K)


def _solve_roll(
    p_axis: list[float],
    c_axis: list[float],
    local_dir: list[float],
    target_dir: list[float],
    local_sec: list[float] | None = None,
    target_sec: list[float] | None = None,
) -> list[float]:
    """Solve pure Z-roll align_rotation_deg=[0, 0, roll] guaranteeing abs_axis_cos == 1.0000."""
    Rp = _axis_rot3(p_axis)
    Rc = _axis_rot3(c_axis)
    flip_x = np.array([[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]])
    ld = np.array(local_dir, dtype=float)
    ld /= max(float(np.linalg.norm(ld)), 1e-9)
    td = np.array(target_dir, dtype=float)
    td /= max(float(np.linalg.norm(td)), 1e-9)
    ls = np.array(local_sec, dtype=float) if local_sec else None
    ts = np.array(target_sec, dtype=float) if target_sec else None
    if ls is not None:
        ls /= max(float(np.linalg.norm(ls)), 1e-9)
    if ts is not None:
        ts /= max(float(np.linalg.norm(ts)), 1e-9)

    best_roll = 0.0
    best_score = -1e9
    for deg_x10 in range(0, 3600, 5):
        deg = deg_x10 * 0.1
        rad = math.radians(deg)
        c, s = math.cos(rad), math.sin(rad)
        Rz = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        R = Rp @ flip_x @ Rz @ Rc.T
        score = float(np.dot(R @ ld, td))
        if ls is not None and ts is not None:
            score += 0.35 * float(np.dot(R @ ls, ts))
        if score > best_score:
            best_score = score
            best_roll = deg
    return [0.0, 0.0, round(best_roll, 2)]


def _c(cid: str, pos: list[float], axis: list[float], kind: str = "mount") -> dict[str, Any]:
    return {
        "id": cid,
        "kind": kind,
        "position_mm": [round(float(v), 3) for v in pos],
        "axis": [round(float(v), 6) for v in axis],
        "generate_geometry": False,
    }


def _gate(pos: list[float], axis: list[float]) -> dict[str, Any]:
    return {
        "id": "gate_side",
        "kind": "gate",
        "preset": "side_gate_standard",
        "position_mm": [round(float(v), 3) for v in pos],
        "axis": [round(float(v), 6) for v in axis],
        "generate_geometry": True,
    }


def _tf(loc: list[float] | None = None, rot: list[float] | None = None, scale: list[float] | None = None) -> dict[str, Any]:
    return {
        "location_mm": loc or [0.0, 0.0, 0.0],
        "rotation_deg": rot or [0.0, 0.0, 0.0],
        "scale": scale or [1.0, 1.0, 1.0],
    }


def _box(
    sx: float, sy: float, sz: float,
    loc: list[float] | None = None, rot: list[float] | None = None,
    bevel: float = 0.25, op: str = "add", mirror_x: bool = False, mat_ov: str | None = None,
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "op": op, "type": "box",
        "size_mm": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "bevel_mm": bevel, "mirror_x": mirror_x, "transform": _tf(loc, rot),
    }
    if mat_ov:
        d["material_override"] = mat_ov
    return d


def _cyl(r: float, depth: float, loc: list[float] | None = None, rot: list[float] | None = None, seg: int = 18, op: str = "add") -> dict[str, Any]:
    return {"op": op, "type": "cylinder", "radius_mm": round(r, 3), "depth_mm": round(depth, 3), "segments": seg, "transform": _tf(loc, rot)}


def _poly(
    pts: list[list[float]], depth: float, plane: str = "XZ",
    loc: list[float] | None = None, rot: list[float] | None = None,
    bevel: float = 0.24, op: str = "add", mirror_x: bool = False, mat_ov: str | None = None,
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "op": op, "type": "extrude_polygon",
        "points_2d": [[round(float(x), 3), round(float(y), 3)] for x, y in pts],
        "plane": plane, "depth_mm": round(depth, 3), "center_extrude": True,
        "bevel_mm": bevel, "mirror_x": mirror_x, "transform": _tf(loc, rot),
    }
    if mat_ov:
        d["material_override"] = mat_ov
    return d


def _loft(profiles: list[tuple[float, list[list[float]]]], axis: str = "Z", p_sub: int = 1, a_sub: int = 1, bevel: float = 0.18) -> dict[str, Any]:
    return {
        "op": "add", "type": "loft_profiles", "loft_axis": axis,
        "profile_subdiv": p_sub, "axis_subdiv": a_sub, "bevel_mm": bevel,
        "profiles": [{"z_mm": round(z, 3), "points_2d": [[round(x, 3), round(y, 3)] for x, y in pts]} for z, pts in profiles],
        "transform": _tf(),
    }


def _blade(
    spine: list[list[float]], rw: float, tw: float, rt: float, tt: float,
    cs: str = "hex", loc: list[float] | None = None, rot: list[float] | None = None, mirror_x: bool = False,
) -> dict[str, Any]:
    return {
        "op": "add", "type": "tapered_blade",
        "blade_spine": [[round(float(v), 3) for v in pt] for pt in spine],
        "root_width_mm": rw, "tip_width_mm": tw, "root_thickness_mm": rt, "tip_thickness_mm": tt,
        "cross_section": cs, "mirror_x": mirror_x, "transform": _tf(loc, rot),
    }


def _align_for(pa: list[float], ca: list[float]) -> list[float]:
    if abs(pa[0]) > 0.9 and abs(ca[0]) > 0.9:
        return [0.0, 0.0, 180.0]
    return [0.0, 0.0, 0.0]


def build_blueprint() -> dict[str, Any]:
    parts: list[dict[str, Any]] = []
    steps: list[dict[str, Any]] = []
    step_counter = 0

    def add_part(
        pid: str, code: str, name: str, sub: str, runner: str, mat: str,
        ops: list[dict[str, Any]], conns: list[dict[str, Any]],
        rot_deg: list[float] | None = None, optional_runner_only: bool = False, smooth: float = 34.0,
    ) -> None:
        parts.append({
            "part_id": pid,
            "manual_part_code": code,
            "display_name": name,
            "sub_assembly": sub,
            "runner_id": runner,
            "material_ref": mat,
            "optional_runner_only": optional_runner_only,
            "smooth_angle_deg": smooth,
            "runner_placement": {"position_mm": [0.0, 0.0, 0.0], "rotation_deg": rot_deg or [-90.0, 0.0, 0.0]},
            "geometry_ops": ops,
            "connectors": conns,
        })

    def add_step(
        major: int, sub_step: str, manual_ref: str, title: str,
        child: str, parent: str, c_conn: str, p_conn: str,
        dist: float = 12.0, joint_type: str = "fixed", joint_name: str | None = None,
        limits: dict[str, float] | None = None, align_rot: list[float] | None = None,
    ) -> None:
        nonlocal step_counter
        step_counter += 1
        if align_rot is None:
            pp = next(p for p in parts if p["part_id"] == parent)
            cp = next(p for p in parts if p["part_id"] == child)
            pa = next((c["axis"] for c in pp["connectors"] if c["id"] == p_conn), [0.0, 0.0, 1.0])
            ca = next((c["axis"] for c in cp["connectors"] if c["id"] == c_conn), [0.0, 0.0, -1.0])
            align_rot = _align_for(pa, ca)
        st: dict[str, Any] = {
            "step_index": step_counter, "major_step": major, "sub_step": sub_step,
            "manual_ref": manual_ref, "title": title,
            "child_part_id": child, "parent_part_id": parent,
            "child_connector_id": c_conn, "parent_connector_id": p_conn,
            "insertion_distance_mm": dist, "joint_type": joint_type, "align_rotation_deg": align_rot,
        }
        if joint_name:
            st["joint_name"] = joint_name
        if limits:
            st["joint_limits_deg"] = limits
        steps.append(st)

    # =========================================================================
    # STEP 1: BODY / TORSO (`B-8` is Root at Z = 96.0mm — sleek WfM upper torso!)
    # Parts: B-8, B-4, B-5, D1-20, D1-1, D1-2, D1-11, D1-12, D1-13, D1-14, F-2, E-8 (+ optional E-5)
    # =========================================================================
    add_part(
        "B-8", "B-8", "Torso Main Inner Frame & Shoulder Block (B-8)", "body", "B", "ps_frame_grey",
        ops=[
            _box(18.5, 11.5, 12.5, [0, 0, 0], bevel=0.35),
            _cyl(2.4, 24.0, [0, 0, 2.2], [0, 90, 0]),  # Shoulder axle
        ],
        conns=[
            _c("to_neck", [0, 0, 6.2], [0, 0, 1]),
            _c("to_waist_peg", [0, 0, -6.2], [0, 0, -1]),
            _c("to_sh_r", [-11.5, 0, 2.2], [-1, 0, 0]),
            _c("to_sh_l", [11.5, 0, 2.2], [1, 0, 0]),
            _c("to_d1_1", [-6.5, -5.5, 2.5], [0, -1, 0]),
            _c("to_d1_2", [6.5, -5.5, 2.5], [0, -1, 0]),
            _c("to_chest_base", [0, -5.8, 0.5], [0, -1, 0]),
            _c("to_collar", [0, 0.5, 5.8], [0, 0, 1]),
            _c("to_flank_r", [-9.0, 0.0, -1.5], [-1, 0, 0]),
            _c("to_flank_l", [9.0, 0.0, -1.5], [1, 0, 0]),
            _c("to_backpack", [0, 6.2, 1.5], [0, 1, 0]),
            _gate([0, 0, 6.2], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B-4", "B-4", "Neck Articulated Joint Column (B-4)", "body", "B", "ps_frame_grey",
        ops=[_cyl(2.1, 6.2, [0, 0, 2.2]), _box(4.6, 4.6, 3.0, [0, 0, -0.5], bevel=0.2)],
        conns=[
            _c("to_torso", [0, 0, -1.5], [0, 0, -1]),
            _c("to_neck_armor", [0, -2.0, 1.2], [0, -1, 0]),
            _c("to_head", [0, 0, 4.4], [0, 0, 1]),
            _gate([0, -2.2, 1.0], [0, -1, 0]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-20", "D1-20", "White Neck Front Collar Plate (D1-20)", "body", "D1", "ps_calibarn_white",
        ops=[_poly([[-2.6, 2.6], [2.6, 2.6], [2.0, -2.2], [-2.0, -2.2]], 2.6, "XZ", [0, -1.0, 0], bevel=0.22)],
        conns=[_c("to_b4", [0, 1.2, 0], [0, 1, 0]), _gate([0, 0, 2.6], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B-5", "B-5", "Torso-to-Waist Ball Socket Core (B-5)", "body", "B", "ps_frame_grey",
        ops=[_loft([(-4.5, [[-5.6, -4.6], [5.6, -4.6], [5.2, 4.6], [-5.2, 4.6]]), (4.0, [[-7.2, -5.2], [7.2, -5.2], [6.6, 5.2], [-6.6, 5.2]])], "Z", 1, 0)],
        conns=[
            _c("to_torso", [0, 0, 3.8], [0, 0, 1]),
            _c("to_waist", [0, 0, -4.2], [0, 0, -1]),
            _gate([0, -4.8, 0], [0, -1, 0]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-1", "D1-1", "Right Upper Chest White Armor (D1-1)", "body", "D1", "ps_calibarn_white",
        ops=[_poly([[-5.5, 3.8], [4.2, 3.8], [3.5, -2.5], [-5.2, -3.2]], 4.2, "XZ", [0, -1.5, 0], bevel=0.3)],
        conns=[_c("to_torso", [0, 2.0, 0], [0, 1, 0]), _gate([0, 0, 3.8], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-2", "D1-2", "Left Upper Chest White Armor (D1-2)", "body", "D1", "ps_calibarn_white",
        ops=[_poly([[-4.2, 3.8], [5.5, 3.8], [5.2, -3.2], [-3.5, -2.5]], 4.2, "XZ", [0, -1.5, 0], bevel=0.3)],
        conns=[_c("to_torso", [0, 2.0, 0], [0, 1, 0]), _gate([0, 0, 3.8], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-11", "D1-11", "Chest Lower White Prow & Permet Backing (D1-11)", "body", "D1", "ps_calibarn_white",
        ops=[
            # Iconic angular Witch from Mercury W-shaped white chest frame!
            _poly([[-11.5, 3.8], [11.5, 3.8], [9.5, -4.8], [4.8, -8.5], [-4.8, -8.5], [-9.5, -4.8]], 5.0, "XZ", [0, -1.8, -1.0], bevel=0.38),
        ],
        conns=[
            _c("to_torso", [0, 2.2, 0], [0, 1, 0]),
            _c("to_f2", [0, -4.5, 1.5], [0, -1, 0]),
            _c("to_e8", [0, -4.6, -2.5], [0, -1, 0]),
            _gate([0, 0, 3.8], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-12", "D1-12", "Sculpted White Upper Collar Frame (D1-12)", "body", "D1", "ps_calibarn_white",
        ops=[
            _poly([[-7.5, 3.8], [7.5, 3.8], [6.4, -3.4], [-6.4, -3.4]], 3.6, "XY", [0, 0, 0.8], bevel=0.28),
            _box(2.8, 6.2, 3.4, [5.6, 0, 2.2], [0, -10, 0], bevel=0.22, mirror_x=True),
        ],
        conns=[_c("to_torso", [0, 0, -1.0], [0, 0, -1]), _gate([0, 3.8, 0.8], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "F-2", "F-2", "In-Mold Rainbow Permet Score 8 Chest Shell Unit (F-2)", "body", "F", "inmold_permet",
        ops=[
            # Authentic deep Bandai U/V-chevron iridescent rainbow chest shell (matches Runner F silhouette 1:1!)
            _poly([
                [-12.2,  9.2], [-5.2,  9.2], [-2.0, -2.5], [ 2.0, -2.5], [ 5.2,  9.2], [12.2,  9.2],
                [ 9.6, -5.8], [ 3.4, -12.2], [-3.4, -12.2], [-9.6, -5.8],
            ], 2.2, "XZ", [0, -0.6, 1.5], [14, 0, 0], bevel=0.22),
        ],
        conns=[_c("to_chest", [0, 1.2, 0], [0, 1, 0]), _gate([0, 0, 9.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E-8", "E-8", "Clear Smoke Lower Chest Permet Trim (E-8)", "body", "E", "clear_smoke",
        ops=[_poly([[-6.4, 1.4], [6.4, 1.4], [4.8, -1.4], [-4.8, -1.4]], 2.0, "XZ", [0, -0.4, 0], bevel=0.18)],
        conns=[_c("to_chest", [0, 1.0, 0], [0, 1, 0]), _gate([0, 0, 1.4], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E-5", "E-5", "Optional Clear Smoke Chest Shell Cover (E-5)", "body", "E", "clear_smoke",
        ops=[_poly([
            [-8.4,  5.2], [-4.2,  5.2], [-1.8, -0.8], [ 1.8, -0.8], [ 4.2,  5.2], [ 8.4,  5.2],
            [ 6.6, -2.8], [ 2.4, -5.2], [-2.4, -5.2], [-6.6, -2.8],
        ], 2.0, "XZ", [0, 0, 0], bevel=0.18)],
        conns=[_gate([0, 0, 5.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 135.0],
        optional_runner_only=True,
    )
    add_part(
        "D1-13", "D1-13", "Right Torso Side White Armor Pod (D1-13)", "body", "D1", "ps_calibarn_white",
        ops=[_poly([[-4.8, 4.5], [4.5, 4.2], [3.6, -4.8], [-3.8, -5.2]], 4.2, "YZ", [-1.6, 0, 0], bevel=0.3)],
        conns=[_c("to_torso", [1.8, 0, 0], [1, 0, 0]), _gate([0, 0, 4.5], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "D1-14", "D1-14", "Left Torso Side White Armor Pod (D1-14)", "body", "D1", "ps_calibarn_white",
        ops=[_poly([[-4.8, 4.5], [4.5, 4.2], [3.6, -4.8], [-3.8, -5.2]], 4.2, "YZ", [1.6, 0, 0], bevel=0.3)],
        conns=[_c("to_torso", [-1.8, 0, 0], [-1, 0, 0]), _gate([0, 0, 4.5], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )

    # =========================================================================
    # STEP 2: HEAD (`B-1, A-1, A-17, A-11, D1-22, D1-23, D1-19, D1-21, F-1, E-7` + optional `E-4`)
    # =========================================================================
    add_part(
        "B-1", "B-1", "Head Inner Frame & Neck Socket Core (B-1)", "head", "B", "ps_frame_grey",
        ops=[_box(7.0, 8.0, 6.4, [0, 0, 2.2], bevel=0.25)],
        conns=[
            _c("to_neck", [0, 0, -0.8], [0, 0, -1]),
            _c("to_chin", [0, -3.4, 0.2], [0, -1, 0]),
            _c("to_cheeks_y", [0, -3.2, 1.5], [0, -1, 0]),
            _c("to_eyes", [0, -3.6, 3.0], [0, -1, 0]),
            _c("to_helm_l", [3.4, 0, 2.5], [1, 0, 0]),
            _c("to_helm_r", [-3.4, 0, 2.5], [-1, 0, 0]),
            _c("to_crown", [0, 0, 5.6], [0, 0, 1]),
            _c("to_face", [0, -4.0, 2.6], [0, -1, 0]),
            _gate([0, 0, 5.4], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A-1", "A-1", "Crimson Red Chin Guard & Mouth Core (A-1)", "head", "A", "ps_calibarn_red",
        ops=[_poly([[-1.4, 1.1], [1.4, 1.1], [0.9, -1.6], [-0.9, -1.6]], 2.4, "XZ", [0, -0.8, -0.4], bevel=0.16)],
        conns=[_c("to_head", [0, 1.0, 0.2], [0, 1, 0]), _gate([0, 0, 1.1], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A-17", "A-17", "Warm Yellow Head Side Cheek Vents (A-17)", "head", "A", "ps_calibarn_yellow",
        ops=[_box(1.5, 2.4, 1.8, [3.6, 0, 0], bevel=0.15, mirror_x=True), _box(5.6, 1.4, 1.2, [0, 0.6, 0], bevel=0.12)],
        conns=[_c("to_head", [0, 1.2, 0], [0, 1, 0]), _gate([0, 0, 0.9], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A-11", "A-11", "Clear Emerald Green Dual-Eye & Top Camera Visor (A-11)", "head", "A", "clear_green",
        ops=[
            _poly([[0.6, 0.9], [3.5, 1.5], [3.3, -0.4], [0.7, -0.7]], 1.8, "XZ", [0, -0.5, 0], bevel=0.1, mirror_x=True),
            _box(2.2, 3.2, 2.8, [0, 1.8, 3.2], bevel=0.15),  # Top green camera
        ],
        conns=[_c("to_head", [0, 1.0, 0], [0, 1, 0]), _gate([0, 0, 3.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-22", "D1-22", "Calibarn Sleek White Helmet Shell Left (D1-22)", "head", "D1", "ps_calibarn_white",
        ops=[_poly([[-4.6, 3.8], [4.8, 3.5], [4.4, -2.4], [-4.2, -2.8]], 2.4, "YZ", [1.1, 0, 0], bevel=0.35)],
        conns=[_c("to_head", [-1.2, 0, 0], [-1, 0, 0]), _gate([0, 0, 3.8], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "D1-23", "D1-23", "Calibarn Sleek White Helmet Shell Right (D1-23)", "head", "D1", "ps_calibarn_white",
        ops=[_poly([[-4.6, 3.8], [4.8, 3.5], [4.4, -2.4], [-4.2, -2.8]], 2.4, "YZ", [-1.1, 0, 0], bevel=0.35)],
        conns=[_c("to_head", [1.2, 0, 0], [1, 0, 0]), _gate([0, 0, 3.8], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "D1-19", "D1-19", "Calibarn Helmet Top Sensor Crest (D1-19)", "head", "D1", "ps_calibarn_white",
        ops=[_poly([[-2.1, 2.8], [2.1, 2.8], [2.8, -0.8], [-2.8, -0.8]], 8.4, "XZ", [0, 0.2, 1.0], bevel=0.25)],
        conns=[_c("to_head", [0, 0, -0.8], [0, 0, -1]), _gate([0, 4.2, 1.0], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "D1-21", "D1-21", "Calibarn White Faceplate & Forehead V-Base (D1-21)", "head", "D1", "ps_calibarn_white",
        ops=[
            _poly([[-2.4, 1.6], [2.4, 1.6], [1.6, -2.0], [-1.6, -2.0]], 2.2, "XZ", [0, -0.6, -0.8], [8, 0, 0], bevel=0.18),
            _poly([[-3.0, 4.2], [3.0, 4.2], [2.2, 1.4], [-2.2, 1.4]], 2.6, "XZ", [0, -0.8, 0], bevel=0.2),
        ],
        conns=[
            _c("to_head", [0, 0.8, 0], [0, 1, 0]),
            _c("to_vfin", [0, -2.0, 2.4], [0, -1, 0]),
            _c("to_crystal", [0, -2.6, 3.2], [0, -1, 0]),
            _gate([0, 0, 4.2], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "F-1", "F-1", "In-Mold Rainbow Permet Score 8 V-Fin Antenna (F-1)", "head", "F", "inmold_permet",
        ops=[
            # Razor-sharp swept translucent iridescent Calibarn V-fin (matches Runner F silhouette!)
            _blade([[0.5, 0.0, -3.0], [7.2, 0.8, 2.5], [14.8, 1.8, 8.6]], 2.5, 0.20, 1.2, 0.18, "diamond", mirror_x=True),
            _box(4.8, 1.4, 4.4, [0, 0, -2.5], bevel=0.16),
        ],
        conns=[_c("to_face", [0, 0.7, -2.0], [0, 1, 0]), _gate([0, 0, -4.5], [0, 0, -1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E-7", "E-7", "Clear Smoke Forehead Crystal Cap (E-7)", "head", "E", "clear_smoke",
        ops=[_poly([[0, 2.6], [1.6, 0.4], [1.1, -1.8], [-1.1, -1.8], [-1.6, 0.4]], 2.0, "XZ", [0, 0, 0], bevel=0.18)],
        conns=[_c("to_face", [0, 1.0, 0], [0, 1, 0]), _gate([0, 0, 2.6], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E-4", "E-4", "Optional Clear Smoke V-Fin Cover (E-4)", "head", "E", "clear_smoke",
        ops=[_blade([[0.5, 0.0, -2.5], [6.8, 0.6, 2.5], [13.8, 1.2, 8.2]], 2.0, 0.22, 1.1, 0.18, "hex", mirror_x=True)],
        conns=[_gate([0, 0, -2.5], [0, 0, -1])],
        rot_deg=[-90.0, 0.0, -135.0],
        optional_runner_only=True,
    )

    # =========================================================================
    # STEPS 3 & 4: RIGHT ARM & LEFT ARM (WfM Angular White Pauldrons + Smoke Permet E-1!)
    # =========================================================================
    for side, sgn, b_sh1, b_sh2, d_sh_f, d_sh_r, b_el1, b_el2, d_bic_f, d_bic_r, d_fa_f, d_fa_r, b_hand, d_hb in [
        ("R", -1.0, "B-2", "B-6", "D1-7", "D1-8", "B-14", "B-13", "D1-4", "D1-3", "D2-39", "D2-40", "B-10", "D2-29"),
        ("L",  1.0, "B-3", "B-7", "D1-9", "D1-10", "B-12", "B-11", "D1-5", "D1-6", "D2-30", "D2-31", "B-9", "D2-28"),
    ]:
        sub_arm = "arm_r" if side == "R" else "arm_l"
        e1_id = f"E-1_{side}"
        add_part(
            b_sh1, b_sh1, f"Shoulder Ball Swing Inner Joint ({side})", sub_arm, "B", "ps_frame_grey",
            ops=[_cyl(2.2, 5.5, [0, 0, 0], [0, 90, 0]), _box(5.0, 5.0, 5.5, [sgn * 2.5, 0, 0], bevel=0.22)],
            conns=[
                _c("to_torso", [-sgn * 2.5, 0, 0], [-sgn, 0, 0]),
                _c("to_b_sh2", [sgn * 3.0, 0, -2.5], [0, 0, -1]),
                _c("to_sh_f", [sgn * 3.0, -3.6, 1.5], [0, -1, 0]),
                _c("to_sh_r", [sgn * 3.0, 3.6, 1.5], [0, 1, 0]),
                _gate([0, -2.5, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            b_sh2, b_sh2, f"Upper Arm Shoulder Swivel Peg ({side})", sub_arm, "B", "ps_frame_grey",
            ops=[_cyl(2.0, 7.5, [0, 0, -3.0]), _box(4.8, 4.8, 4.5, [0, 0, -5.5], bevel=0.2)],
            conns=[
                _c("to_sh1", [0, 0, 0.8], [0, 0, 1]),
                _c("to_el1", [0, 0, -7.8], [0, 0, -1]),
                _gate([0, -2.4, -2.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        sh_pts = [[-sgn * 4.5, 5.2], [sgn * 7.5, 5.6], [sgn * 9.8, 1.0], [sgn * 8.2, -4.5], [-sgn * 4.5, -3.5]]
        sh_conns = [
            _c("to_sh1", [0, 2.4, 0], [0, 1, 0]),
            _c("to_e1", [sgn * 4.5, -2.4, 2.2], [0, -1, 0]),
            _gate([sgn * 2.0, 0, 5.4], [0, 0, 1]),
        ]
        if side == "R":
            sh_conns.append(_c("to_a20", [sgn * 8.6, 0, -1.0], [sgn, 0, 0]))
            sh_conns.append(_c("to_d27", [sgn * 2.5, 0, 5.4], [0, 0, 1]))
        add_part(
            d_sh_f, d_sh_f, f"Calibarn Angular White Shoulder Front ({side})", sub_arm, "D1", "ps_calibarn_white",
            ops=[_poly(sh_pts, 4.8, "XZ", [0, -1.8, 0], bevel=0.35)],
            conns=sh_conns,
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_sh_r, d_sh_r, f"Calibarn Angular White Shoulder Rear ({side})", sub_arm, "D1", "ps_calibarn_white",
            ops=[_poly(sh_pts, 4.8, "XZ", [0, 1.8, 0], bevel=0.35)],
            conns=[_c("to_sh1", [0, -2.4, 0], [0, -1, 0]), _gate([sgn * 2.0, 0, 5.4], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            e1_id, "E-1", f"Clear Smoke Shoulder Permet Insert ({side})", sub_arm, "E", "clear_smoke",
            ops=[_box(4.8, 1.6, 2.6, [0, 0, 0], [18, 0, 0], bevel=0.16)],
            conns=[_c("to_sh", [0, 0.8, 0], [0, 1, 0]), _gate([0, 0, 1.3], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        if side == "R":
            add_part(
                "A-20", "A-20", "Warm Yellow Shoulder Side Thruster Vent (A-20)", sub_arm, "A", "ps_calibarn_yellow",
                ops=[_box(2.0, 4.5, 3.6, [0, 0, 0], bevel=0.18)],
                conns=[_c("to_sh", [1.0, 0, 0], [1, 0, 0]), _gate([0, 0, 1.8], [0, 0, 1])],
                rot_deg=[0.0, 90.0, 0.0],
            )
            add_part(
                "D2-27", "D2-27", "White Shoulder Top Accent Cap (D2-27)", sub_arm, "D2", "ps_calibarn_white",
                ops=[_box(7.2, 5.4, 2.0, [0, 0, 0.8], bevel=0.22)],
                conns=[_c("to_sh", [0, 0, -0.2], [0, 0, -1]), _gate([0, 2.7, 0.8], [0, 1, 0])],
                rot_deg=[0.0, 0.0, 0.0],
            )

        # Bicep + Elbow + Forearm + Hand
        add_part(
            b_el1, b_el1, f"Upper Arm & Elbow Frame Core ({side})", sub_arm, "B", "ps_frame_grey",
            ops=[_box(4.8, 4.8, 10.0, [0, 0, -4.0], bevel=0.22)],
            conns=[
                _c("to_sh2", [0, 0, 1.0], [0, 0, 1]),
                _c("to_bic_f", [0, -2.8, -3.0], [0, -1, 0]),
                _c("to_bic_r", [0, 2.8, -3.0], [0, 1, 0]),
                _c("to_el2", [0, 0, -9.2], [0, 0, -1]),
                _gate([0, -2.4, -3.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_bic_f, d_bic_f, f"White Bicep Armor Front ({side})", sub_arm, "D1", "ps_calibarn_white",
            ops=[_poly([[-3.6, 4.8], [3.6, 4.8], [3.2, -4.8], [-3.2, -4.8]], 3.2, "XZ", [0, -1.2, 0], bevel=0.28)],
            conns=[_c("to_el1", [0, 1.6, 0], [0, 1, 0]), _gate([0, 0, 4.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_bic_r, d_bic_r, f"White Bicep Armor Rear ({side})", sub_arm, "D1", "ps_calibarn_white",
            ops=[_poly([[-3.6, 4.8], [3.6, 4.8], [3.2, -4.8], [-3.2, -4.8]], 3.2, "XZ", [0, 1.2, 0], bevel=0.28)],
            conns=[_c("to_el1", [0, -1.6, 0], [0, -1, 0]), _gate([0, 0, 4.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            b_el2, b_el2, f"Lower Elbow & Forearm Frame ({side})", sub_arm, "B", "ps_frame_grey",
            ops=[_box(4.6, 4.6, 13.5, [0, 0, -6.5], bevel=0.22), _cyl(2.1, 5.0, [0, 0, 0], [0, 90, 0])],
            conns=[
                _c("to_el1", [0, 0, 1.2], [0, 0, 1]),
                _c("to_fa_f", [0, -2.8, -8.5], [0, -1, 0]),
                _c("to_fa_r", [0, 2.8, -8.5], [0, 1, 0]),
                _c("to_hand", [0, 0, -15.8], [0, 0, -1]),
                _gate([0, -2.3, -5.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_fa_f, d_fa_f, f"Calibarn Tapered White Forearm Front ({side})", sub_arm, "D2", "ps_calibarn_white",
            ops=[_poly([[-3.8, 7.6], [3.8, 7.6], [3.1, -7.6], [-3.1, -7.6]], 3.8, "XZ", [0, -1.5, 0], bevel=0.3)],
            conns=[_c("to_el2", [0, 1.8, 0], [0, 1, 0]), _gate([0, 0, 7.6], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        fa_r_conns = [_c("to_el2", [0, -1.8, 0], [0, -1, 0]), _gate([0, 0, 7.6], [0, 0, 1])]
        if side == "L":
            fa_r_conns.append(_c("to_shield", [4.2, -0.2, -1.0], _unit([0.88, -0.47, 0.0])))
        add_part(
            d_fa_r, d_fa_r, f"Calibarn Tapered White Forearm Rear ({side})", sub_arm, "D2", "ps_calibarn_white",
            ops=[_poly([[-3.8, 7.6], [3.8, 7.6], [3.1, -7.6], [-3.1, -7.6]], 3.8, "XZ", [0, 1.5, 0], bevel=0.3)],
            conns=fa_r_conns,
            rot_deg=[-90.0, 0.0, 0.0],
        )
        hand_conns = [
            _c("to_el2", [0, 0, 2.8], [0, 0, 1]),
            _c("to_back", [sgn * 2.5, 0, -1.0], [sgn, 0, 0]),
            _gate([0, 0, 2.8], [0, 0, 1]),
        ]
        if side == "R":
            # Forward-right-downward diagonal axis for the iconic Variable Rod Rifle broomstick!
            hand_conns.append(_c("to_rifle", [-1.4, -3.5, -2.5], _unit([-0.38, -0.78, -0.49])))
        add_part(
            b_hand, b_hand, f"Weapon Manipulator Hand ({side})", sub_arm, "B", "ps_frame_grey",
            ops=[_box(4.8, 5.2, 5.6, [0, 0, -1.5], bevel=0.28), _cyl(1.4, 2.8, [0, 0, 2.0])],
            conns=hand_conns,
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_hb, d_hb, f"White Hand Back Armor Plate ({side})", sub_arm, "D2", "ps_calibarn_white",
            ops=[_box(1.6, 4.4, 4.5, [0, 0, 0], bevel=0.22)],
            conns=[_c("to_hand", [-sgn * 0.8, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 2.2], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )

    # =========================================================================
    # STEP 5: WAIST (`A-2` Crimson Waist Band + `B-15/16` + `C-2..6, C-8..10, C-18, C-19` + `E-6`)
    # =========================================================================
    add_part(
        "A-2", "A-2", "Calibarn Crimson Red Waist Band Collar (A-2)", "waist", "A", "ps_calibarn_red",
        ops=[_poly([[-8.5, 4.8], [8.5, 4.8], [7.6, -4.8], [-7.6, -4.8]], 3.6, "XY", [0, 0, 0], bevel=0.28)],
        conns=[
            _c("to_torso", [0, 0, 1.8], [0, 0, 1]),
            _c("to_pelvis", [0, 0, -1.8], [0, 0, -1]),
            _c("to_side_r", [-8.2, 0, -0.5], [-1, 0, 0]),
            _gate([0, 4.8, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "B-15", "B-15", "Waist Pelvis Inner Frame Front (B-15)", "waist", "B", "ps_frame_grey",
        ops=[_box(12.8, 5.2, 8.8, [0, -2.0, -3.5], bevel=0.28), _cyl(2.2, 16.5, [0, 0, -5.0], [0, 90, 0])],
        conns=[
            _c("to_a2", [0, 0, 1.0], [0, 0, 1]),
            _c("to_b16", [0, 2.0, -3.5], [0, 1, 0]),
            _c("to_c8", [0, -5.2, -3.8], [0, -1, 0]),
            _c("to_c10", [0, -4.8, 0.2], [0, -1, 0]),
            _c("to_hip_r", [-7.0, 0, -5.0], [-1, 0, 0]),
            _c("to_hip_l", [7.0, 0, -5.0], [1, 0, 0]),
            _gate([0, -4.6, -3.5], [0, -1, 0]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B-16", "B-16", "Waist Pelvis Inner Frame Rear (B-16)", "waist", "B", "ps_frame_grey",
        ops=[_box(13.6, 5.0, 8.6, [0, 2.5, 0], bevel=0.28)],
        conns=[
            _c("to_b15", [0, -0.2, 0], [0, -1, 0]),
            _c("to_c9", [0, 4.8, 1.5], [0, 1, 0]),
            _c("to_c19", [0, 5.2, -0.5], [0, 1, 0]),
            _c("to_subarm", [-5.0, 5.2, -1.0], [0, 1, 0]),
            _gate([0, 5.0, 0], [0, 1, 0]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-8", "C-8", "Calibarn Angular White Crotch Center Armor (C-8)", "waist", "C", "ps_calibarn_white",
        ops=[_poly([[-3.6, 5.8], [3.6, 5.8], [2.4, -7.8], [-2.4, -7.8]], 5.5, "XZ", [0, -1.6, 0], bevel=0.35)],
        conns=[
            _c("to_b15", [0, 1.5, 0], [0, 1, 0]),
            _c("to_e6", [0, -4.5, 1.8], [0, -1, 0]),
            _gate([0, 0, 5.8], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E-6", "E-6", "Clear Smoke Waist Front Permet Crystal (E-6)", "waist", "E", "clear_smoke",
        ops=[_poly([[-1.8, 2.2], [1.8, 2.2], [1.2, -2.2], [-1.2, -2.2]], 1.8, "XZ", [0, 0, 0], bevel=0.16)],
        conns=[_c("to_c8", [0, 0.9, 0], [0, 1, 0]), _gate([0, 0, 2.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-10", "C-10", "White Front Waist Belt Trim (C-10)", "waist", "C", "ps_calibarn_white",
        ops=[_poly([[-9.8, 2.2], [9.8, 2.2], [8.8, -1.8], [-8.8, -1.8]], 2.8, "XZ", [0, -1.0, 0], bevel=0.22)],
        conns=[_c("to_b15", [0, 1.4, 0], [0, 1, 0]), _gate([0, 0, 2.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-9", "C-9", "White Rear Waist Collar Ring (C-9)", "waist", "C", "ps_calibarn_white",
        ops=[_box(13.0, 2.4, 3.8, [0, 0.8, 0], bevel=0.22)],
        conns=[_c("to_b16", [0, -1.2, 0], [0, -1, 0]), _gate([0, 0, 1.9], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-6", "C-6", "White Waist Side Hip Trim (C-6)", "waist", "C", "ps_calibarn_white",
        ops=[_box(2.6, 7.6, 3.8, [0, 0, 0], bevel=0.22)],
        conns=[_c("to_a2", [1.3, 0, 0], [1, 0, 0]), _gate([0, 3.8, 0], [0, 1, 0])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "C-19", "C-19", "Rear Waist Skirt Hinge Bracket (C-19)", "waist", "C", "ps_calibarn_white",
        ops=[_box(14.0, 3.0, 5.0, [0, 1.5, 0], bevel=0.25)],
        conns=[
            _c("to_b16", [0, -0.2, 0], [0, -1, 0]),
            _c("to_c18", [0, 3.2, -3.5], [0, 1, 0]),
            _c("to_skirt_r", [-6.0, 2.5, -4.5], [0, 1, 0]),
            _c("to_skirt_l", [6.0, 2.5, -4.5], [0, 1, 0]),
            _gate([0, 1.5, 2.5], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-18", "C-18", "Center Rear Tail Skirt Shield (C-18)", "waist", "C", "ps_calibarn_white",
        ops=[_poly([[-5.8, 5.2], [5.8, 5.2], [3.6, -8.5], [0, -11.5], [-3.6, -8.5]], 2.8, "XZ", [0, 1.2, -1.0], [-14, 0, 0], bevel=0.28)],
        conns=[_c("to_c19", [0, -1.2, 2.0], [0, -1, 0]), _gate([0, 0, 5.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    for side, sgn, c_out, c_in in [("R", -1.0, "C-3", "C-2"), ("L", 1.0, "C-4", "C-5")]:
        add_part(
            c_out, c_out, f"Rear Waist Wing Skirt Outer ({side})", "waist", "C", "ps_calibarn_white",
            ops=[_poly([[-4.5, 5.5], [4.5, 5.5], [5.2, -6.5], [1.5, -10.5], [-4.2, -7.5]], 2.4, "XZ", [0, 1.2, 0], [-12, sgn * 10, 0], bevel=0.28)],
            conns=[
                _c("to_c19", [0, -1.0, 2.5], [0, -1, 0]),
                _c("to_inner", [0, 1.8, 0], [0, 1, 0]),
                _gate([0, 0, 5.5], [0, 0, 1]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            c_in, c_in, f"Rear Waist Wing Skirt Inner Liner ({side})", "waist", "C", "ps_calibarn_white",
            ops=[_poly([[-3.8, 4.8], [3.8, 4.8], [4.2, -5.8], [1.0, -9.2], [-3.5, -6.5]], 1.8, "XZ", [0, 0.8, 0], bevel=0.22)],
            conns=[_c("to_outer", [0, -0.9, 0], [0, -1, 0]), _gate([0, 0, 4.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )

    # =========================================================================
    # STEPS 6 & 7: RIGHT LEG & LEFT LEG (Sleek Athletic WfM Thighs + Smoke Permet + High-Heel Red Toes!)
    # =========================================================================
    for side, sgn, sub_leg, b_hip1, b_hip2, d_th_f, d_th_r, e_th, d_cf_f, d_cf_r in [
        ("R", -1.0, "leg_r", "B-20", "B-18", "D2-41", "D2-42", "E-2", "D2-38", "D2-37"),
        ("L",  1.0, "leg_l", "B-19", "B-17", "D2-33", "D2-32", "E-3", "D2-36", "D2-35"),
    ]:
        a3_id = f"A-3_{side}"
        add_part(
            b_hip1, b_hip1, f"Hip Ball Swivel Socket ({side})", sub_leg, "B", "ps_frame_grey",
            ops=[_box(4.8, 5.0, 5.0, [sgn * 0.8, 0, 0], bevel=0.22)],
            conns=[
                _c("to_waist", [-sgn * 1.8, 0, 0], [-sgn, 0, 0]),
                _c("to_hip2", [sgn * 0.8, 0, -2.5], [0, 0, -1]),
                _gate([0, -2.5, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        b_hip2_conns = [
            _c("to_hip1", [0, 0, 1.5], [0, 0, 1]),
            _c("to_th_f", [0, -3.5, -10.0], [0, -1, 0]),
            _c("to_th_r", [0, 3.5, -10.0], [0, 1, 0]),
            _c("to_knee", [0, 0, -22.5], [0, 0, -1]),
            _gate([0, -2.4, -5.0], [0, -1, 0]),
        ]
        if side == "R":
            b_hip2_conns.append(_c("to_b25", [0, 0, -9.5], [0, 0, -1]))
        add_part(
            b_hip2, b_hip2, f"Upper Thigh Swivel Frame ({side})", sub_leg, "B", "ps_frame_grey",
            ops=[_cyl(2.2, 16.0, [0, 0, -7.5]), _box(5.6, 5.8, 14.0, [0, 0, -10.0], bevel=0.25)],
            conns=b_hip2_conns,
            rot_deg=[-90.0, 0.0, 0.0],
        )
        if side == "R":
            add_part(
                "B-25", "B-25", "Thigh Inner Frame Reinforcement Core (B-25)", sub_leg, "B", "ps_frame_grey",
                ops=[_box(5.8, 6.2, 12.0, [0, 0, 0], bevel=0.22)],
                conns=[_c("to_hip2", [0, 0, 6.0], [0, 0, 1]), _gate([0, -3.1, 0], [0, -1, 0])],
                rot_deg=[-90.0, 0.0, 0.0],
            )
        # Sleek athletic contoured WfM Thigh Shells (horizontal on Runner D2!)
        th_pts = [[-13.5, 5.4], [-3.0, 7.2], [8.5, 6.8], [13.5, 4.2], [13.5, -3.8], [4.0, -5.8], [-11.5, -4.8]]
        th_f_conns = [
            _c("to_hip2", [0, 0, 1.8], [0, 0, 1]),
            _c("to_e_th", [5.5, 0, -2.6], [0, 0, -1]),
            _gate([0, 5.5, 0], [0, 1, 0]),
        ]
        if side == "R":
            th_f_conns.append(_c("to_a19", [-5.5, 0, -2.6], [0, 0, -1]))
        add_part(
            d_th_f, d_th_f, f"Calibarn Sculpted White Thigh Front ({side})", sub_leg, "D2", "ps_calibarn_white",
            ops=[_poly(th_pts, 4.6, "XY", [0, 0, -0.5], bevel=0.35)],
            conns=th_f_conns,
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            d_th_r, d_th_r, f"Calibarn Sculpted White Thigh Rear ({side})", sub_leg, "D2", "ps_calibarn_white",
            ops=[_poly(th_pts, 4.6, "XY", [0, 0, 0.5], bevel=0.35)],
            conns=[_c("to_hip2", [0, 0, -1.8], [0, 0, -1]), _gate([0, 5.5, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            e_th, e_th, f"Clear Smoke Thigh Permet Shell Unit ({side})", sub_leg, "E", "clear_smoke",
            ops=[_poly([[-5.5, 2.8], [5.5, 2.8], [4.6, -2.8], [-4.6, -2.8]], 1.8, "XY", [0, 0, 0], bevel=0.16)],
            conns=[_c("to_th", [0, 0, 0.9], [0, 0, 1]), _gate([0, 2.8, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 90.0],
        )
        if side == "R":
            add_part(
                "A-19", "A-19", "Warm Yellow Thigh Inner Accent Vent (A-19)", sub_leg, "A", "ps_calibarn_yellow",
                ops=[_box(3.4, 3.2, 1.8, [0, 0, 0], bevel=0.16)],
                conns=[_c("to_th", [0, 0, 0.9], [0, 0, 1]), _gate([0, 1.6, 0], [0, 1, 0])],
                rot_deg=[0.0, 0.0, 0.0],
            )

        # Calf / Shin / Knee / High-Heel Foot Assembly (Complete symmetric silhouette on BOTH R & L!)
        calf_conns = [
            _c("to_th", [0, 0, 15.5], [0, 0, 1]),
            _c("to_cf_r", [0, 2.5, 0], [0, 1, 0]),
            _c("to_foot", [0, 0, -16.0], [0, 0, -1]),
            _gate([0, 0, 15.5], [0, 0, 1]),
        ]
        if side == "R":
            calf_conns.extend([
                _c("to_b21", [0, 1.5, 6.0], [0, 1, 0]),
                _c("to_b23", [0, -3.5, 11.5], [0, -1, 0]),
                _c("to_b24", [0, -4.2, 6.5], [0, -1, 0]),
                _c("to_d46", [0, -4.8, 10.5], [0, -1, 0]),
                _c("to_d45", [0, -4.2, -5.5], [0, -1, 0]),
            ])
        else:
            calf_conns.extend([
                _c("to_b26", [0, 1.5, 11.0], [0, 1, 0]),
                _c("to_b29", [0, 2.0, 4.0], [0, 1, 0]),
                _c("to_b30", [0, 3.0, 11.5], [0, 1, 0]),
            ])
        add_part(
            d_cf_f, d_cf_f, f"Calibarn Sculpted White Shin & Calf Front ({side})", sub_leg, "D2", "ps_calibarn_white",
            ops=[
                # Sleek tapered WfM calf with knee armor & slender lower ankle!
                _loft([
                    (-15.5, [[-3.4, -3.6], [3.4, -3.6], [3.2, 2.5], [-3.2, 2.5]]),
                    ( -4.0, [[-4.2, -4.4], [4.2, -4.4], [3.8, 2.8], [-3.8, 2.8]]),
                    (  7.0, [[-5.4, -5.8], [5.4, -5.8], [4.8, 3.2], [-4.8, 3.2]]),
                    ( 15.5, [[-4.4, -5.0], [4.4, -5.0], [4.0, 3.0], [-4.0, 3.0]]),
                ], "Z", 1, 1),
                # Dark grey double-knee hinge core & sleek black front shin channel!
                _box(5.6, 5.4, 7.2, [0, 0, 15.0], bevel=0.25, mat_ov="ps_frame_grey"),
                _box(2.6, 1.6, 13.5, [0, -4.6, -4.5], bevel=0.15, mat_ov="ps_frame_grey"),
            ],
            conns=calf_conns,
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d_cf_r, d_cf_r, f"Calibarn Sculpted White Calf Rear Shell ({side})", sub_leg, "D2", "ps_calibarn_white",
            ops=[
                _loft([
                    (-15.0, [[-3.0, -1.5], [3.0, -1.5], [2.8, 3.6], [-2.8, 3.6]]),
                    ( -2.0, [[-4.2, -1.5], [4.2, -1.5], [3.8, 5.4], [-3.8, 5.4]]),
                    (  9.0, [[-4.8, -1.5], [4.8, -1.5], [4.2, 5.8], [-4.2, 5.8]]),
                    ( 14.5, [[-3.8, -1.5], [3.8, -1.5], [3.4, 4.2], [-3.4, 4.2]]),
                ], "Z", 1, 1),
            ],
            conns=[_c("to_cf_f", [0, -2.0, 0], [0, -1, 0]), _gate([0, 4.5, 0], [0, 1, 0])],
            rot_deg=[-90.0, 0.0, 0.0],
        )

        # Shared single-copy knee/shin detail parts mounted cleanly on R & L calves
        if side == "R":
            add_part("B-21", "B-21", "Lower Leg Inner Frame Column (B-21)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(4.8, 4.8, 14.5, [0, 0, 0], bevel=0.22)],
                     conns=[_c("to_cf", [0, -2.4, 0], [0, -1, 0]), _gate([0, 2.4, 0], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("B-23", "B-23", "Upper Knee Hinge Cap (B-23)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(4.4, 3.2, 5.2, [0, 0, 0], bevel=0.2)],
                     conns=[_c("to_cf", [0, 1.6, 0], [0, 1, 0]), _gate([0, 0, 2.6], [0, 0, 1])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("B-24", "B-24", "Lower Knee Armor Lock Clip (B-24)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(3.8, 2.4, 3.4, [0, 0, 0], bevel=0.18)],
                     conns=[_c("to_cf", [0, 1.2, 0], [0, 1, 0]), _gate([0, 0, 1.7], [0, 0, 1])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("D2-46", "D2-46", "Angular White Knee Armor Cap (D2-46)", sub_leg, "D2", "ps_calibarn_white",
                     ops=[_poly([[-3.2, 5.2], [3.2, 5.2], [2.2, -4.2], [-2.2, -4.2]], 3.0, "XZ", [0, -0.8, 0], [12, 0, 0], bevel=0.28)],
                     conns=[_c("to_cf", [0, 1.5, 0], [0, 1, 0]), _gate([0, 0, 5.2], [0, 0, 1])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("D2-45", "D2-45", "White Mid-Shin Armor Plate (D2-45)", sub_leg, "D2", "ps_calibarn_white",
                     ops=[_poly([[-3.4, 4.2], [3.4, 4.2], [2.4, -4.5], [-2.4, -4.5]], 2.6, "XZ", [0, -0.6, 0], bevel=0.24)],
                     conns=[_c("to_cf", [0, 1.3, 0], [0, 1, 0]), _gate([0, 0, 4.2], [0, 0, 1])], rot_deg=[-90.0, 0.0, 0.0])
        else:
            add_part("B-26", "B-26", "Double-Hinge Knee Frame Core (B-26)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(5.0, 5.4, 8.2, [0, 0, 0], bevel=0.22)],
                     conns=[_c("to_cf", [0, -2.5, 0], [0, -1, 0]), _gate([0, 2.7, 0], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("B-29", "B-29", "Rear Calf Frame Rib (B-29)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(3.4, 4.2, 11.5, [0, 0, 0], bevel=0.2)],
                     conns=[_c("to_cf", [0, -2.1, 0], [0, -1, 0]), _gate([0, 2.1, 0], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("B-30", "B-30", "Knee Back Articulation C-Link (B-30)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(4.4, 4.0, 5.2, [0, 0, 0], bevel=0.2)],
                     conns=[_c("to_cf", [0, -2.0, 0], [0, -1, 0]), _gate([0, 2.0, 0], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])

        # Iconic Witch from Mercury High-Heel Crimson-Red Toe & White Ankle Foot (`A-3` x2!)
        foot_conns = [_c("to_calf", [0, 1.5, 5.5], [0, 0, 1]), _gate([0, -9.5, 0], [0, -1, 0])]
        if side == "R":
            foot_conns.extend([
                _c("to_b22", [0, 1.5, 3.2], [0, 0, 1]),
                _c("to_d34", [0, -2.5, 2.6], [0, 0, 1]),
                _c("to_d43", [0, 1.8, 3.8], [0, 0, 1]),
            ])
        else:
            foot_conns.extend([
                _c("to_b27", [0, 5.5, 2.0], [0, 1, 0]),
                _c("to_d44", [0, 3.2, 2.8], [0, 1, 0]),
            ])
        add_part(
            a3_id, "A-3", f"Calibarn Crimson Red Pointed Witch Toe ({side})", sub_leg, "A", "ps_calibarn_red",
            ops=[
                # Pointed red Witch shoe sole + dark grey high-heel spur + sloped white vamp so BOTH feet are 100% complete!
                _poly([[-3.6, 2.0], [3.6, 2.0], [2.4, -7.8], [1.2, -10.5], [-1.2, -10.5], [-2.4, -7.8]], 2.8, "XY", [0, -2.0, 1.4], bevel=0.3),
                _box(4.4, 5.8, 5.2, [0, 4.8, 2.6], bevel=0.22, mat_ov="ps_frame_grey"),
                _poly([[-3.2, 2.8], [3.2, 2.8], [2.2, -5.2], [-2.2, -5.2]], 3.6, "XY", [0, -1.2, 4.0], [22, 0, 0], bevel=0.26, mat_ov="ps_calibarn_white"),
            ],
            conns=foot_conns,
            rot_deg=[0.0, 0.0, 90.0],
        )
        if side == "R":
            add_part("B-22", "B-22", "Foot Ankle Ball Joint Core (B-22)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(4.6, 5.6, 4.4, [0, 0, 0], bevel=0.2)],
                     conns=[_c("to_foot", [0, 0, -2.2], [0, 0, -1]), _gate([0, -2.8, 0], [0, -1, 0])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("D2-34", "D2-34", "White Sloped Foot Instep Armor (D2-34)", sub_leg, "D2", "ps_calibarn_white",
                     ops=[_poly([[-3.2, 3.0], [3.2, 3.0], [2.0, -5.2], [-2.0, -5.2]], 2.2, "XY", [0, -1.5, 0.5], [18, 0, 0], bevel=0.24)],
                     conns=[_c("to_foot", [0, 0, -0.8], [0, 0, -1]), _gate([0, -5.2, 0.5], [0, -1, 0])], rot_deg=[0.0, 0.0, 0.0])
            add_part("D2-43", "D2-43", "White Ankle Wrap Guard (D2-43)", sub_leg, "D2", "ps_calibarn_white",
                     ops=[_box(6.4, 6.2, 4.2, [0, 0, 0], bevel=0.25)],
                     conns=[_c("to_foot", [0, 0, -2.1], [0, 0, -1]), _gate([0, -3.1, 0], [0, -1, 0])], rot_deg=[-90.0, 0.0, 0.0])
        else:
            add_part("B-27", "B-27", "Dark Grey High-Heel Rear Spur (B-27)", sub_leg, "B", "ps_frame_grey",
                     ops=[_box(4.6, 3.4, 7.2, [0, 1.0, 1.5], bevel=0.22)],
                     conns=[_c("to_foot", [0, -1.6, 0], [0, -1, 0]), _gate([0, 2.7, 1.5], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])
            add_part("D2-44", "D2-44", "White Rear Heel Armor Cuff (D2-44)", sub_leg, "D2", "ps_calibarn_white",
                     ops=[_box(6.2, 3.2, 4.4, [0, 0.6, 0], bevel=0.24)],
                     conns=[_c("to_foot", [0, -1.5, 0], [0, -1, 0]), _gate([0, 2.2, 0], [0, 1, 0])], rot_deg=[-90.0, 0.0, 0.0])

    # =========================================================================
    # STEP 8: BACKPACK & TWIN THRUSTER PODS + BEAM SABER HILTS
    # Parts: D1-24, A-9, D1-25, A-18, D1-15..18, D1-26, C-11 x2
    # =========================================================================
    add_part(
        "D1-24", "D1-24", "Backpack Main Housing Base (D1-24)", "backpack", "D1", "ps_calibarn_white",
        ops=[_poly([[-7.8, 6.5], [7.8, 6.5], [6.4, -5.8], [-6.4, -5.8]], 6.8, "XZ", [0, 3.2, 0], bevel=0.35)],
        conns=[
            _c("to_torso", [0, -0.4, 0], [0, -1, 0]),
            _c("to_a9", [0, 3.6, 0], [0, 1, 0]),
            _c("to_d25", [0, 6.8, 0], [0, 1, 0]),
            _c("to_a18", [0, 6.6, -4.2], [0, 1, 0]),
            _c("to_d26", [0, 5.8, -5.4], [0, 1, 0]),
            _c("to_pod_r", [-8.2, 4.2, 1.8], [-1, 0, 0]),
            _c("to_pod_l", [8.2, 4.2, 1.8], [1, 0, 0]),
            _c("to_saber_r", [-4.2, 4.2, 6.8], _unit([-0.15, 0.25, 0.96])),
            _c("to_saber_l", [4.2, 4.2, 6.8], _unit([0.15, 0.25, 0.96])),
            _gate([0, 3.2, 6.5], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A-9", "A-9", "Backpack Inner Frame & Thruster Axle (A-9)", "backpack", "A", "ps_frame_grey",
        ops=[_box(12.0, 4.0, 5.2, [0, 0, 0], bevel=0.22), _cyl(1.8, 16.0, [0, 0, 0], [0, 90, 0])],
        conns=[_c("to_bp", [0, -2.0, 0], [0, -1, 0]), _gate([0, 2.0, 0], [0, 1, 0])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D1-25", "D1-25", "Backpack Rear Sculpted Cover (D1-25)", "backpack", "D1", "ps_calibarn_white",
        ops=[_poly([[-7.2, 5.8], [7.2, 5.8], [5.8, -5.4], [-5.8, -5.4]], 3.2, "XZ", [0, 1.4, 0], bevel=0.3)],
        conns=[_c("to_bp", [0, -0.2, 0], [0, -1, 0]), _gate([0, 1.4, 5.8], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A-18", "A-18", "Warm Yellow Backpack Lower Exhaust Vent (A-18)", "backpack", "A", "ps_calibarn_yellow",
        ops=[_box(5.6, 3.2, 3.6, [0, 1.4, 0], bevel=0.18)],
        conns=[_c("to_bp", [0, -0.2, 0], [0, -1, 0]), _gate([0, 1.4, 1.8], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    for side, sgn, d_in, d_out in [("R", -1.0, "D1-18", "D1-17"), ("L", 1.0, "D1-16", "D1-15")]:
        pod_conns = [_c("to_bp", [-sgn * 1.4, 0, 0], [-sgn, 0, 0]), _c("to_out", [sgn * 1.6, 0, 0], [sgn, 0, 0]), _gate([0, 0, 6.2], [0, 0, 1])]
        add_part(
            d_in, d_in, f"Backpack Shoulder Thruster Pod Inner ({side})", "backpack", "D1", "ps_calibarn_white",
            ops=[_poly([[-4.2, 6.4], [5.4, 4.8], [6.2, -5.2], [-3.6, -5.8]], 3.4, "YZ", [0, 2.2, 1.2], bevel=0.32)],
            conns=pod_conns,
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            d_out, d_out, f"Backpack Shoulder Thruster Pod Outer ({side})", "backpack", "D1", "ps_calibarn_white",
            ops=[_poly([[-4.2, 6.4], [5.4, 4.8], [6.2, -5.2], [-3.6, -5.8]], 3.4, "YZ", [0, 2.2, 1.2], bevel=0.32)],
            conns=[_c("to_in", [-sgn * 1.4, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 6.2], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
    add_part(
        "D1-26", "D1-26", "Backpack Thruster Lower Stabilizer Fin (D1-26)", "backpack", "D1", "ps_calibarn_white",
        ops=[_box(13.0, 3.2, 2.2, [0, 1.4, 0], bevel=0.2)],
        conns=[_c("to_bp", [0, -0.3, 0], [0, -1, 0]), _gate([0, 3.0, 0], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    for side in ("R", "L"):
        add_part(
            f"C-11_{side}", "C-11", f"Beam Saber Hilt Mounted on Backpack ({side})", "backpack", "C", "ps_calibarn_white",
            ops=[_cyl(1.15, 13.0, [0, 0, 6.0])],
            conns=[_c("to_bp", [0, 0, -0.5], [0, 0, -1]), _gate([0, 1.15, 6.0], [0, 1, 0])],
            rot_deg=[0.0, 90.0, 0.0],
        )

    # =========================================================================
    # STEP 9: ICONIC VARIABLE ROD RIFLE (BROOMSTICK THRUSTER RIFLE!)
    # Long white barrel along X (`C-1` + `C-21` -> matches Runner C top & bottom 1:1!),
    # 4x Quadra Thrusters (`A-14` hub + `C-7` x4 + `A-12` x4 + `A-13` x4 + `A-4` x2),
    # Rear articulated sub-arm (`A-15` + `B-28` + `A-6` + `B-31`) + `A-5, A-7, A-16`!
    # =========================================================================
    # Sub-arm mounted from rear waist `B-16` toward right side!
    add_part(
        "A-15", "A-15", "Variable Rod Rifle Waist Sub-Arm Pivot (A-15)", "rifle", "A", "ps_frame_grey",
        ops=[_box(5.0, 5.0, 4.0, [0, 2.5, 0], bevel=0.2)],
        conns=[_c("to_waist", [0, 0, 0], [0, -1, 0]), _c("to_b28", [-2.5, 4.5, 0], [-1, 0, 0]), _gate([0, 2.5, 2.0], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B-28", "B-28", "Sub-Arm Lower Articulated Link (B-28)", "rifle", "B", "ps_frame_grey",
        ops=[_box(14.0, 3.6, 3.6, [-7.0, 0, 0], bevel=0.2)],
        conns=[_c("to_a15", [0, 0, 0], [1, 0, 0]), _c("to_a6", [-14.0, 0, 0], [-1, 0, 0]), _gate([-7.0, 1.8, 0], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "A-6", "A-6", "Sub-Arm Elbow Hinge Block (A-6)", "rifle", "A", "ps_frame_grey",
        ops=[_box(4.2, 4.2, 4.2, [0, 0, 0], bevel=0.2)],
        conns=[_c("to_b28", [2.1, 0, 0], [1, 0, 0]), _c("to_b31", [0, -2.1, 0], [0, -1, 0]), _gate([0, 0, 2.1], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B-31", "B-31", "Sub-Arm Rifle Coupling Arm (B-31)", "rifle", "B", "ps_frame_grey",
        ops=[_box(3.4, 10.5, 3.4, [0, -5.0, 0], bevel=0.2)],
        conns=[_c("to_a6", [0, 0.2, 0], [0, 1, 0]), _gate([0, -5.0, 1.7], [0, 0, 1])],
        rot_deg=[0.0, 0.0, 0.0],
    )

    # Long sleek broomstick barrel (`C-1` & `C-21`: 102mm long along X! Slender witch broomstick matching Runner C!)
    broom_pts = [
        [-58.0,  1.2], [-22.0,  1.8], [ -6.0,  3.2], [ 24.0,  3.2], [ 44.0,  2.2],
        [ 44.0, -1.8], [ 22.0, -2.5], [  4.0, -2.5], [ -8.0, -4.8], [-20.0, -2.0],
        [-58.0, -1.2],
    ]
    add_part(
        "C-1", "C-1", "Variable Rod Rifle Long White Barrel Left Half (C-1)", "rifle", "C", "ps_calibarn_white",
        ops=[
            _poly(broom_pts, 2.6, "XY", [0, 0, 1.3], bevel=0.22),
            # Emerald green muzzle energy emitter stripe!
            _box(9.5, 1.5, 2.8, [-52.0, 0, 1.3], bevel=0.1, mat_ov="clear_green"),
        ],
        conns=[
            _c("to_hand", [2.0, 3.2, 0.0], [1, 0, 0]),
            _c("to_c21", [0, 0, 0.0], [0, 0, -1]),
            _c("to_a5", [-6.0, -4.2, 0.0], [0, -1, 0]),
            _c("to_a16", [-18.0, -2.2, 0.0], [0, -1, 0]),
            _c("to_a7", [44.0, 0, 0.0], [1, 0, 0]),
            _gate([0, 3.2, 1.3], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "C-21", "C-21", "Variable Rod Rifle Long White Barrel Right Half (C-21)", "rifle", "C", "ps_calibarn_white",
        ops=[_poly(broom_pts, 2.6, "XY", [0, 0, -1.3], bevel=0.22)],
        conns=[_c("to_c1", [0, 0, 0.0], [0, 0, 1]), _gate([0, 3.2, -1.3], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "A-5", "A-5", "Variable Rod Rifle Trigger Grip (A-5)", "rifle", "A", "ps_frame_grey",
        ops=[_box(3.4, 6.2, 2.8, [0, -2.5, 0], bevel=0.18)],
        conns=[_c("to_c1", [0, 0.5, 0], [0, 1, 0]), _gate([0, -2.5, 1.4], [0, 0, 1])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "A-16", "A-16", "Variable Rod Rifle Folding Foregrip (A-16)", "rifle", "A", "ps_frame_grey",
        ops=[_box(2.8, 8.2, 2.4, [0, -3.5, 0], [0, 0, -18], bevel=0.16)],
        conns=[_c("to_c1", [0, 0.4, 0], [0, 1, 0]), _gate([0, -3.5, 1.2], [0, 0, 1])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "A-7", "A-7", "Variable Rod Rifle Rear Drive Shaft (A-7)", "rifle", "A", "ps_frame_grey",
        ops=[_cyl(2.2, 16.0, [7.5, 0, 0], [0, 90, 0])],
        conns=[_c("to_c1", [-0.5, 0, 0], [-1, 0, 0]), _c("to_a14", [14.5, 0, 0], [1, 0, 0]), _gate([7.5, 2.2, 0], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    # 4-Way Quadra Thruster Cross Hub (`A-14`) + 4x Swept-Back White Rocket Cowlings (`C-7`) + Nozzles (`A-12`) + Fins (`A-13`)!
    add_part(
        "A-14", "A-14", "Quadra Thruster 4-Way Cross Hub (A-14)", "rifle", "A", "ps_frame_grey",
        ops=[_box(9.5, 10.5, 4.5, [4.5, 0, 0], bevel=0.25), _box(9.5, 4.5, 10.5, [4.5, 0, 0], bevel=0.25)],
        conns=[
            _c("to_a7", [0, 0, 0], [-1, 0, 0]),
            _c("to_q0", [6.5,  5.0,  0.0], [0,  1,  0]),
            _c("to_q1", [6.5, -5.0,  0.0], [0, -1,  0]),
            _c("to_q2", [6.5,  0.0,  5.0], [0,  0,  1]),
            _c("to_q3", [6.5,  0.0, -5.0], [0,  0, -1]),
            _gate([4.5, 5.2, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
    )
    for qi in range(4):
        c7_id = f"C-7_{qi}"
        a12_id = f"A-12_{qi}"
        a13_id = f"A-13_{qi}"
        c7_conns = [
            _c("to_hub", [-6.5, -2.4, 0], [0, -1, 0]),
            _c("to_a12", [16.5, 1.5, 0], [1, 0, 0]),
            _c("to_a13", [4.0, -1.6, 0], [0, -1, 0]),
            _gate([3.0, 4.5, 0], [0, 1, 0]),
        ]
        if qi < 2:
            c7_conns.append(_c("to_a4", [-4.5, 2.2, 0], [0, 1, 0]))
        add_part(
            c7_id, "C-7", f"Quadra Thruster White Outer Cowling #{qi+1} (C-7)", "rifle", "C", "ps_calibarn_white",
            ops=[
                # Iconic 4-petal broom thruster rocket pod sweeping BACKWARD (+X) behind the waist!
                _poly([[-11.0, 1.4], [-3.0, 4.4], [14.5, 5.2], [18.5, 2.2], [16.0, -1.8], [-9.5, -2.4]], 6.2, "XY", [3.0, 0.8, 0], bevel=0.35),
                _box(7.5, 1.4, 3.6, [11.5, 4.8, 0], bevel=0.14, mat_ov="ps_frame_grey"),
            ],
            conns=c7_conns,
            rot_deg=[0.0, 0.0, 90.0],
        )
        add_part(
            a12_id, "A-12", f"Quadra Thruster Dark Grey Exhaust Nozzle #{qi+1} (A-12)", "rifle", "A", "ps_frame_grey",
            ops=[_box(5.6, 4.6, 4.6, [2.0, 0, 0], bevel=0.2), _box(1.5, 3.2, 3.2, [4.6, 0, 0], bevel=0.1, mat_ov="clear_green")],
            conns=[_c("to_c7", [-0.6, 0, 0], [-1, 0, 0]), _gate([2.0, 2.3, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a13_id, "A-13", f"Quadra Thruster Inner Radiator Fin #{qi+1} (A-13)", "rifle", "A", "ps_frame_grey",
            ops=[_box(16.0, 2.2, 3.8, [2.0, 0, 0], bevel=0.16)],
            conns=[_c("to_c7", [0, 1.1, 0], [0, 1, 0]), _gate([2.0, -1.1, 0], [0, -1, 0])],
            rot_deg=[0.0, 0.0, 90.0],
        )
        if qi < 2:
            add_part(
                f"A-4_{qi}", "A-4", f"Quadra Thruster Crimson Lock Latch #{qi+1} (A-4)", "rifle", "A", "ps_calibarn_red",
                ops=[_box(4.2, 2.4, 3.0, [0, 1.0, 0], bevel=0.15)],
                conns=[_c("to_c7", [0, -0.2, 0], [0, -1, 0]), _gate([0, 2.2, 0], [0, 1, 0])],
                rot_deg=[0.0, 0.0, 0.0],
            )

    # =========================================================================
    # STEP 10: 11-BIT ESCUTCHEON SHIELD (`A-10, A-8, C-12 x2, C-13..17, C-20 x2`)
    # Mounted cleanly on Left Forearm `D2-31`!
    # =========================================================================
    add_part(
        "A-10", "A-10", "Escutcheon Shield Dark Grey Central Spine Core (A-10)", "shield", "A", "ps_frame_grey",
        ops=[_poly([[-6.0, 16.0], [6.0, 16.0], [7.5, 4.0], [3.5, -18.0], [-3.5, -18.0], [-7.5, 4.0]], 2.8, "YZ", [1.4, 0, 0], bevel=0.25)],
        conns=[
            _c("to_arm", [-0.2, 0, 0], [-1, 0, 0]),
            _c("to_c17", [2.8, 0, 15.5], [1, 0, 0]),
            _c("to_c13", [2.6, -7.2, 8.0], [1, 0, 0]),
            _c("to_c14", [2.6,  7.2, 8.0], [1, 0, 0]),
            _c("to_c16", [2.8, 0, -5.0], [1, 0, 0]),
            _c("to_c15", [4.8, 0, 3.0], [1, 0, 0]),
            _c("to_c12_0", [4.4, -5.8, 2.0], [1, 0, 0]),
            _c("to_c12_1", [4.4,  5.8, 2.0], [1, 0, 0]),
            _c("to_c20_0", [2.4, -7.2, -16.0], [1, 0, 0]),
            _c("to_c20_1", [2.4,  7.2, -16.0], [1, 0, 0]),
            _c("to_a8", [2.2, 0, -20.0], [1, 0, 0]),
            _gate([1.4, 0, 16.0], [0, 0, 1]),
        ],
        rot_deg=[0.0, 90.0, 90.0],
    )
    add_part("C-17", "C-17", "Escutcheon Top Center GUND-Bit (C-17)", "shield", "C", "ps_calibarn_white",
             ops=[_poly([[-4.5, 8.5], [4.5, 8.5], [5.8, -2.5], [3.0, -7.5], [-3.0, -7.5], [-5.8, -2.5]], 2.8, "YZ", [1.4, 0, 0], bevel=0.26)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.4, 0, 8.5], [0, 0, 1])], rot_deg=[0.0, 90.0, 90.0])
    add_part("C-13", "C-13", "Escutcheon Upper Side GUND-Bit Front (C-13)", "shield", "C", "ps_calibarn_white",
             ops=[_poly([[-3.2, 11.0], [3.8, 9.0], [3.2, -10.0], [-3.6, -8.0]], 2.6, "YZ", [1.3, 0, 0], bevel=0.26)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.3, 0, 11.0], [0, 0, 1])], rot_deg=[0.0, 90.0, 0.0])
    add_part("C-14", "C-14", "Escutcheon Upper Side GUND-Bit Rear (C-14)", "shield", "C", "ps_calibarn_white",
             ops=[_poly([[-3.8, 9.0], [3.2, 11.0], [3.6, -8.0], [-3.2, -10.0]], 2.6, "YZ", [1.3, 0, 0], bevel=0.26)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.3, 0, 11.0], [0, 0, 1])], rot_deg=[0.0, 90.0, 0.0])
    add_part("C-16", "C-16", "Escutcheon Lower Center GUND-Bit (C-16)", "shield", "C", "ps_calibarn_white",
             ops=[_poly([[-5.2, 7.2], [5.2, 7.2], [3.5, -8.5], [0, -11.5], [-3.5, -8.5]], 2.8, "YZ", [1.4, 0, 0], bevel=0.26)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.4, 0, 7.2], [0, 0, 1])], rot_deg=[0.0, 90.0, 90.0])
    add_part("C-15", "C-15", "Escutcheon Center Nose GUND-Bit Cap (C-15)", "shield", "C", "ps_calibarn_white",
             ops=[_poly([[-3.2, 7.5], [3.2, 7.5], [2.4, -7.5], [0, -10.0], [-2.4, -7.5]], 2.6, "YZ", [1.3, 0, 0], bevel=0.25)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.3, 0, 7.5], [0, 0, 1])], rot_deg=[0.0, 90.0, 90.0])
    for ci in (0, 1):
        add_part(f"C-12_{ci}", "C-12", f"Escutcheon Mid-Flank GUND-Bit #{ci+1} (C-12)", "shield", "C", "ps_calibarn_white",
                 ops=[_poly([[-3.2, 6.8], [3.2, 6.8], [2.4, -6.8], [-2.4, -6.8]], 2.6, "YZ", [1.3, 0, 0], bevel=0.24)],
                 conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.3, 0, 6.8], [0, 0, 1])], rot_deg=[0.0, 90.0, 90.0])
        add_part(f"C-20_{ci}", "C-20", f"Escutcheon Long Lower Blade GUND-Bit #{ci+1} (C-20)", "shield", "C", "ps_calibarn_white",
                 ops=[_poly([[-3.2, 16.5], [3.4, 15.0], [2.2, -16.5], [-1.8, -19.5], [-3.2, -14.0]], 2.6, "YZ", [1.3, 0, 0], bevel=0.26)],
                 conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.3, 0, 16.5], [0, 0, 1])], rot_deg=[0.0, 90.0, 0.0])
    add_part("A-8", "A-8", "Escutcheon Dark Grey Lower Core Blade (A-8)", "shield", "A", "ps_frame_grey",
             ops=[_poly([[-4.2, 14.5], [4.2, 14.5], [2.6, -15.5], [0, -18.5], [-2.6, -15.5]], 2.8, "YZ", [1.4, 0, 0], bevel=0.25)],
             conns=[_c("to_core", [0, 0, 0], [-1, 0, 0]), _gate([1.4, 0, 14.5], [0, 0, 1])], rot_deg=[0.0, 90.0, 0.0])

    # =========================================================================
    # OPTIONAL RUNNER-ONLY ACCESSORIES: `BA-0` Clear Display Stand (4) + `SB-9` Clear Blue Sabers (2)
    # =========================================================================
    add_part("BA-0-1", "BA-0-1", "Clear Display Stand Base Leg A (BA-0-1)", "stand", "BA-0", "clear_stand",
             ops=[_box(84.0, 9.5, 3.6, [0, 0, 0], bevel=0.3)], conns=[_gate([0, -4.8, 0], [0, -1, 0])], rot_deg=[0.0, 0.0, 0.0], optional_runner_only=True)
    add_part("BA-0-2", "BA-0-2", "Clear Display Stand Base Leg B (BA-0-2)", "stand", "BA-0", "clear_stand",
             ops=[_box(86.0, 9.5, 3.6, [0, 0, 0], bevel=0.3)], conns=[_gate([0, 4.8, 0], [0, 1, 0])], rot_deg=[0.0, 0.0, 0.0], optional_runner_only=True)
    add_part("BA-0-3", "BA-0-3", "Clear Display Stand Main Support Arm (BA-0-3)", "stand", "BA-0", "clear_stand",
             ops=[_box(80.0, 11.5, 4.0, [0, 0, 0], bevel=0.3)], conns=[_gate([0, 5.8, 0], [0, 1, 0])], rot_deg=[0.0, 0.0, 0.0], optional_runner_only=True)
    add_part("BA-0-4", "BA-0-4", "Clear Display Stand 3mm Joint Adapter (BA-0-4)", "stand", "BA-0", "clear_stand",
             ops=[_box(7.8, 29.0, 3.6, [0, 0, 0], bevel=0.25)], conns=[_gate([3.9, 0, 0], [1, 0, 0])], rot_deg=[0.0, 0.0, 0.0], optional_runner_only=True)
    for idx_sb in (1, 2):
        add_part(
            f"SB-9_{idx_sb}", "SB-9-1", f"Clear Light-Blue Beam Saber Blade #{idx_sb} (SB-9-1)", "weapons", "SB-9", "clear_blue",
            ops=[_blade([[0, 0, -35.0], [0, 0, 4.0], [0, 0, 36.0]], 2.2, 0.22, 2.0, 0.22, "hex"), _cyl(0.75, 3.8, [0, 0, -37.0])],
            conns=[_gate([0, 0, -38.8], [0, 0, -1])], rot_deg=[0.0, 90.0, 0.0], optional_runner_only=True,
        )

    # =========================================================================
    # OFFICIAL BANDAI MANUAL ASSEMBLY GRAPH (Strictly Monotonic Steps 1..10!)
    # Root = `B-8` (Step 1 Body Inner Frame)
    # =========================================================================
    # STEP 1: BODY / TORSO
    add_step(1, "1-1", "m0004/2", "Neck Joint & Collar Plate (B-4 + D1-20 -> B-8)", "B-4", "B-8", "to_torso", "to_neck",
             joint_type="ball", joint_name="neck", limits={"x_min": -26, "x_max": 28, "y_min": -18, "y_max": 18, "z_min": -60, "z_max": 60})
    add_step(1, "1-1", "m0004/2", "Neck Joint & Collar Plate (B-4 + D1-20 -> B-8)", "D1-20", "B-4", "to_b4", "to_neck_armor")
    add_step(1, "1-2", "m0004/2", "Torso Lower Waist Core (B-5 -> B-8)", "B-5", "B-8", "to_torso", "to_waist_peg")
    add_step(1, "1-3", "m0004/2", "Upper Chest Armor & Collar (D1-1/2/11/12 -> B-8)", "D1-1", "B-8", "to_torso", "to_d1_1")
    add_step(1, "1-3", "m0004/2", "Upper Chest Armor & Collar (D1-1/2/11/12 -> B-8)", "D1-2", "B-8", "to_torso", "to_d1_2")
    add_step(1, "1-3", "m0004/2", "Upper Chest Armor & Collar (D1-1/2/11/12 -> B-8)", "D1-11", "B-8", "to_torso", "to_chest_base")
    add_step(1, "1-3", "m0004/2", "Upper Chest Armor & Collar (D1-1/2/11/12 -> B-8)", "D1-12", "B-8", "to_torso", "to_collar")
    add_step(1, "1-4", "m0004/2", "Rainbow Permet Score 8 Chest Unit (F-2 + E-8 -> D1-11)", "F-2", "D1-11", "to_chest", "to_f2")
    add_step(1, "1-4", "m0004/2", "Rainbow Permet Score 8 Chest Unit (F-2 + E-8 -> D1-11)", "E-8", "D1-11", "to_chest", "to_e8")
    add_step(1, "1-5", "m0004/2", "Side Torso White Pods (D1-13 + D1-14 -> B-8)", "D1-13", "B-8", "to_torso", "to_flank_r")
    add_step(1, "1-5", "m0004/2", "Side Torso White Pods (D1-13 + D1-14 -> B-8)", "D1-14", "B-8", "to_torso", "to_flank_l")

    # STEP 2: HEAD
    add_step(2, "2-1", "m0004/1", "Head Core, Red Chin & Green Eyes (B-1/A-1/A-17/A-11)", "B-1", "B-4", "to_neck", "to_head")
    add_step(2, "2-1", "m0004/1", "Head Core, Red Chin & Green Eyes (B-1/A-1/A-17/A-11)", "A-1", "B-1", "to_head", "to_chin")
    add_step(2, "2-1", "m0004/1", "Head Core, Red Chin & Green Eyes (B-1/A-1/A-17/A-11)", "A-17", "B-1", "to_head", "to_cheeks_y")
    add_step(2, "2-1", "m0004/1", "Head Core, Red Chin & Green Eyes (B-1/A-1/A-17/A-11)", "A-11", "B-1", "to_head", "to_eyes")
    add_step(2, "2-2", "m0004/1", "White Helmet Shells & Top Crest (D1-22/23/19/21)", "D1-22", "B-1", "to_head", "to_helm_l")
    add_step(2, "2-2", "m0004/1", "White Helmet Shells & Top Crest (D1-22/23/19/21)", "D1-23", "B-1", "to_head", "to_helm_r")
    add_step(2, "2-2", "m0004/1", "White Helmet Shells & Top Crest (D1-22/23/19/21)", "D1-19", "B-1", "to_head", "to_crown")
    add_step(2, "2-2", "m0004/1", "White Helmet Shells & Top Crest (D1-22/23/19/21)", "D1-21", "B-1", "to_head", "to_face")
    add_step(2, "2-3", "m0004/1", "In-Mold Rainbow Permet V-Fin & Crystal (F-1 + E-7)", "F-1", "D1-21", "to_face", "to_vfin")
    add_step(2, "2-3", "m0004/1", "In-Mold Rainbow Permet V-Fin & Crystal (F-1 + E-7)", "E-7", "D1-21", "to_face", "to_crystal")

    # STEPS 3 & 4: RIGHT ARM & LEFT ARM
    for side, maj, b_sh1, b_sh2, d_sh_f, d_sh_r, b_el1, b_el2, d_bic_f, d_bic_r, d_fa_f, d_fa_r, b_hand, d_hb, j_sh, j_el in [
        ("R", 3, "B-2", "B-6", "D1-7", "D1-8", "B-14", "B-13", "D1-4", "D1-3", "D2-39", "D2-40", "B-10", "D2-29", "shoulder_r", "elbow_r"),
        ("L", 4, "B-3", "B-7", "D1-9", "D1-10", "B-12", "B-11", "D1-5", "D1-6", "D2-30", "D2-31", "B-9", "D2-28", "shoulder_l", "elbow_l"),
    ]:
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Shoulder Joint & Permet Pauldron ({side})", b_sh1, "B-8", "to_torso", f"to_sh_{side.lower()}",
                 joint_type="ball", joint_name=j_sh, limits={"x_min": -120, "x_max": 120, "y_min": -95, "y_max": 95, "z_min": -60, "z_max": 60})
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Shoulder Joint & Permet Pauldron ({side})", d_sh_f, b_sh1, "to_sh1", "to_sh_f")
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Shoulder Joint & Permet Pauldron ({side})", d_sh_r, b_sh1, "to_sh1", "to_sh_r")
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Shoulder Smoke Permet Cover (E-1 {side})", f"E-1_{side}", d_sh_f, "to_sh", "to_e1")
        if side == "R":
            add_step(maj, f"{maj}-1", f"m0005/{maj}", "Shoulder Yellow Vent & Top Cap (A-20 + D2-27)", "A-20", d_sh_f, "to_sh", "to_a20")
            add_step(maj, f"{maj}-1", f"m0005/{maj}", "Shoulder Yellow Vent & Top Cap (A-20 + D2-27)", "D2-27", d_sh_f, "to_sh", "to_d27")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Bicep & Double-Hinge Elbow ({side})", b_sh2, b_sh1, "to_sh1", "to_b_sh2")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Bicep & Double-Hinge Elbow ({side})", b_el1, b_sh2, "to_sh2", "to_el1")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Bicep & Double-Hinge Elbow ({side})", d_bic_f, b_el1, "to_el1", "to_bic_f")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Bicep & Double-Hinge Elbow ({side})", d_bic_r, b_el1, "to_el1", "to_bic_r")
        add_step(maj, f"{maj}-3", f"m0005/{maj}", f"Forearm Armor & Manipulator Hand ({side})", b_el2, b_el1, "to_el1", "to_el2",
                 joint_type="double_hinge", joint_name=j_el, limits={"x_min": -140, "x_max": 5})
        add_step(maj, f"{maj}-3", f"m0005/{maj}", f"Forearm Armor & Manipulator Hand ({side})", d_fa_f, b_el2, "to_el2", "to_fa_f")
        add_step(maj, f"{maj}-3", f"m0005/{maj}", f"Forearm Armor & Manipulator Hand ({side})", d_fa_r, b_el2, "to_el2", "to_fa_r")
        add_step(maj, f"{maj}-4", f"m0005/{maj}", f"Manipulator Hand ({b_hand}/{d_hb})", b_hand, b_el2, "to_el2", "to_hand")
        add_step(maj, f"{maj}-4", f"m0005/{maj}", f"Manipulator Hand ({b_hand}/{d_hb})", d_hb, b_hand, "to_hand", "to_back")

    # STEP 5: WAIST (Crimson Band + Pelvis + Tail & Wing Skirts)
    add_step(5, "5-1", "m0007/9", "Crimson Red Waist Band (A-2 -> B-5)", "A-2", "B-5", "to_torso", "to_waist",
             joint_type="ball", joint_name="waist", limits={"x_min": -18, "x_max": 18, "y_min": -12, "y_max": 12, "z_min": -35, "z_max": 35})
    add_step(5, "5-1", "m0007/9", "Waist Pelvis Frame & Side Trim (B-15/16 + C-6)", "B-15", "A-2", "to_a2", "to_pelvis")
    add_step(5, "5-1", "m0007/9", "Waist Pelvis Frame & Side Trim (B-15/16 + C-6)", "B-16", "B-15", "to_b15", "to_b16")
    add_step(5, "5-1", "m0007/9", "Waist Pelvis Frame & Side Trim (B-15/16 + C-6)", "C-6", "A-2", "to_a2", "to_side_r")
    add_step(5, "5-2", "m0007/9", "Crotch Armor & Smoke Permet Crystal (C-8/E-6/C-10/C-9)", "C-8", "B-15", "to_b15", "to_c8")
    add_step(5, "5-2", "m0007/9", "Crotch Armor & Smoke Permet Crystal (C-8/E-6/C-10/C-9)", "E-6", "C-8", "to_c8", "to_e6")
    add_step(5, "5-2", "m0007/9", "Crotch Armor & Smoke Permet Crystal (C-8/E-6/C-10/C-9)", "C-10", "B-15", "to_b15", "to_c10")
    add_step(5, "5-2", "m0007/9", "Crotch Armor & Smoke Permet Crystal (C-8/E-6/C-10/C-9)", "C-9", "B-16", "to_b16", "to_c9")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-19", "B-16", "to_b16", "to_c19")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-18", "C-19", "to_c19", "to_c18")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-3", "C-19", "to_c19", "to_skirt_r")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-2", "C-3", "to_outer", "to_inner")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-4", "C-19", "to_c19", "to_skirt_l")
    add_step(5, "5-3", "m0007/9", "Rear Waist Wing Skirts (C-19/18 + C-2/3 + C-4/5)", "C-5", "C-4", "to_outer", "to_inner")

    # STEPS 6 & 7: RIGHT LEG & LEFT LEG (Complete Thighs + Smoke Permet + Calves + High-Heel Red Toes!)
    th_f_roll = _solve_roll([0, -1, 0], [0, 0, 1], [1, 0, 0], [0, 0, 1], [0, 1, 0], [1, 0, 0])
    th_r_roll = _solve_roll([0,  1, 0], [0, 0, -1], [1, 0, 0], [0, 0, 1], [0, 1, 0], [1, 0, 0])
    for side, maj, b_hip1, b_hip2, d_th_f, d_th_r, e_th, d_cf_f, d_cf_r, j_hip, j_kn, j_an in [
        ("R", 6, "B-20", "B-18", "D2-41", "D2-42", "E-2", "D2-38", "D2-37", "hip_r", "knee_r", "ankle_r"),
        ("L", 7, "B-19", "B-17", "D2-33", "D2-32", "E-3", "D2-36", "D2-35", "hip_l", "knee_l", "ankle_l"),
    ]:
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Contoured Thigh ({side})", b_hip1, "B-15", "to_waist", f"to_hip_{side.lower()}",
                 joint_type="ball", joint_name=j_hip, limits={"x_min": -95, "x_max": 60, "y_min": -45, "y_max": 45, "z_min": -45, "z_max": 45})
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Contoured Thigh ({side})", b_hip2, b_hip1, "to_hip1", "to_hip2")
        if side == "R":
            add_step(maj, f"{maj}-1", f"m0006/{maj+1}", "Thigh Inner Reinforcement Core (B-25)", "B-25", b_hip2, "to_hip2", "to_b25")
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"White Thigh Armor & Smoke Permet ({d_th_f}/{d_th_r}/{e_th})", d_th_f, b_hip2, "to_hip2", "to_th_f", align_rot=th_f_roll)
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"White Thigh Armor & Smoke Permet ({d_th_f}/{d_th_r}/{e_th})", d_th_r, b_hip2, "to_hip2", "to_th_r", align_rot=th_r_roll)
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"Clear Smoke Thigh Permet Shell ({e_th})", e_th, d_th_f, "to_th", "to_e_th")
        if side == "R":
            add_step(maj, f"{maj}-2", f"m0006/{maj+1}", "Yellow Thigh Inner Vent (A-19)", "A-19", d_th_f, "to_th", "to_a19")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf, Knee & Shin ({d_cf_f}/{d_cf_r})", d_cf_f, b_hip2, "to_th", "to_knee",
                 joint_type="double_hinge", joint_name=j_kn, limits={"x_min": 0, "x_max": 145})
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf, Knee & Shin ({d_cf_f}/{d_cf_r})", d_cf_r, d_cf_f, "to_cf_f", "to_cf_r")
        if side == "R":
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Right Leg Knee & Shin Details (B-21/23/24 + D2-45/46)", "B-21", d_cf_f, "to_cf", "to_b21")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Right Leg Knee & Shin Details (B-21/23/24 + D2-45/46)", "B-23", d_cf_f, "to_cf", "to_b23")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Right Leg Knee & Shin Details (B-21/23/24 + D2-45/46)", "B-24", d_cf_f, "to_cf", "to_b24")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Right Leg Knee & Shin Details (B-21/23/24 + D2-45/46)", "D2-46", d_cf_f, "to_cf", "to_d46")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Right Leg Knee & Shin Details (B-21/23/24 + D2-45/46)", "D2-45", d_cf_f, "to_cf", "to_d45")
        else:
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Left Leg Knee Frame Links (B-26/29/30)", "B-26", d_cf_f, "to_cf", "to_b26")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Left Leg Knee Frame Links (B-26/29/30)", "B-29", d_cf_f, "to_cf", "to_b29")
            add_step(maj, f"{maj}-3", f"m0006/{maj+1}", "Left Leg Knee Frame Links (B-26/29/30)", "B-30", d_cf_f, "to_cf", "to_b30")
        add_step(maj, f"{maj}-4", "m0005/6", f"High-Heel Crimson Red Witch Foot ({side})", f"A-3_{side}", d_cf_f, "to_calf", "to_foot",
                 joint_type="ball", joint_name=j_an, limits={"x_min": -38, "x_max": 38, "y_min": -25, "y_max": 25})
        if side == "R":
            add_step(maj, f"{maj}-4", "m0005/6", "Right Foot Ankle Core & Guards (B-22 + D2-34/43)", "B-22", "A-3_R", "to_foot", "to_b22")
            add_step(maj, f"{maj}-4", "m0005/6", "Right Foot Ankle Core & Guards (B-22 + D2-34/43)", "D2-34", "A-3_R", "to_foot", "to_d34")
            add_step(maj, f"{maj}-4", "m0005/6", "Right Foot Ankle Core & Guards (B-22 + D2-34/43)", "D2-43", "A-3_R", "to_foot", "to_d43")
        else:
            add_step(maj, f"{maj}-4", "m0005/6", "Left Foot High-Heel Spur & Cuff (B-27 + D2-44)", "B-27", "A-3_L", "to_foot", "to_b27")
            add_step(maj, f"{maj}-4", "m0005/6", "Left Foot High-Heel Spur & Cuff (B-27 + D2-44)", "D2-44", "A-3_L", "to_foot", "to_d44")

    # STEP 8: BACKPACK & TWIN THRUSTER PODS + BEAM SABER HILTS
    add_step(8, "8-1", "m0007/11", "Backpack Core & Yellow Vent (D1-24/A-9/D1-25/A-18)", "D1-24", "B-8", "to_torso", "to_backpack")
    add_step(8, "8-1", "m0007/11", "Backpack Core & Yellow Vent (D1-24/A-9/D1-25/A-18)", "A-9", "D1-24", "to_bp", "to_a9")
    add_step(8, "8-1", "m0007/11", "Backpack Core & Yellow Vent (D1-24/A-9/D1-25/A-18)", "D1-25", "D1-24", "to_bp", "to_d25")
    add_step(8, "8-1", "m0007/11", "Backpack Core & Yellow Vent (D1-24/A-9/D1-25/A-18)", "A-18", "D1-24", "to_bp", "to_a18")
    add_step(8, "8-2", "m0008/11", "Twin Backpack Thruster Pods (D1-15..18 + D1-26)", "D1-18", "D1-24", "to_bp", "to_pod_r")
    add_step(8, "8-2", "m0008/11", "Twin Backpack Thruster Pods (D1-15..18 + D1-26)", "D1-17", "D1-18", "to_in", "to_out")
    add_step(8, "8-2", "m0008/11", "Twin Backpack Thruster Pods (D1-15..18 + D1-26)", "D1-26", "D1-24", "to_bp", "to_d26")
    add_step(8, "8-2", "m0008/11", "Twin Backpack Thruster Pods (D1-15..18 + D1-26)", "D1-16", "D1-24", "to_bp", "to_pod_l")
    add_step(8, "8-2", "m0008/11", "Twin Backpack Thruster Pods (D1-15..18 + D1-26)", "D1-15", "D1-16", "to_in", "to_out")
    add_step(8, "8-3", "m0008/11", "Twin Beam Saber Hilts (C-11 x2 -> D1-24)", "C-11_R", "D1-24", "to_bp", "to_saber_r")
    add_step(8, "8-3", "m0008/11", "Twin Beam Saber Hilts (C-11 x2 -> D1-24)", "C-11_L", "D1-24", "to_bp", "to_saber_l")

    # STEP 9: ICONIC VARIABLE ROD RIFLE (BROOMSTICK + 4 QUADRA THRUSTERS + SUB-ARM!)
    add_step(9, "9-1", "m0009/13", "Rear Articulated Sub-Arm (A-15 + B-28 + A-6 + B-31)", "A-15", "B-16", "to_waist", "to_subarm")
    add_step(9, "9-1", "m0009/13", "Rear Articulated Sub-Arm (A-15 + B-28 + A-6 + B-31)", "B-28", "A-15", "to_a15", "to_b28")
    add_step(9, "9-1", "m0009/13", "Rear Articulated Sub-Arm (A-15 + B-28 + A-6 + B-31)", "A-6", "B-28", "to_b28", "to_a6")
    add_step(9, "9-1", "m0009/13", "Rear Articulated Sub-Arm (A-15 + B-28 + A-6 + B-31)", "B-31", "A-6", "to_a6", "to_b31")

    rifle_p_axis = _unit([-0.38, -0.78, -0.49])
    # Broomstick muzzle (-local X) points forward-right-downward along rifle_p_axis; top (+local Y) points UP!
    broom_roll = _solve_roll(rifle_p_axis, [1, 0, 0], [0, 1, 0], [0.0, -0.48, 0.88])
    add_step(9, "9-2", "m0008/13", "Variable Rod Rifle Long Broomstick Barrel (C-1 + C-21 + A-5/7/16)", "C-1", "B-10", "to_hand", "to_rifle", align_rot=broom_roll)
    add_step(9, "9-2", "m0008/13", "Variable Rod Rifle Long Broomstick Barrel (C-1 + C-21 + A-5/7/16)", "C-21", "C-1", "to_c1", "to_c21")
    add_step(9, "9-2", "m0008/13", "Variable Rod Rifle Long Broomstick Barrel (C-1 + C-21 + A-5/7/16)", "A-5", "C-1", "to_c1", "to_a5")
    add_step(9, "9-2", "m0008/13", "Variable Rod Rifle Long Broomstick Barrel (C-1 + C-21 + A-5/7/16)", "A-16", "C-1", "to_c1", "to_a16")
    add_step(9, "9-2", "m0008/13", "Variable Rod Rifle Long Broomstick Barrel (C-1 + C-21 + A-5/7/16)", "A-7", "C-1", "to_c1", "to_a7")
    add_step(9, "9-3", "m0009/13", "Quadra Thruster 4-Blade Broom Tail (A-14 + C-7/A-12/A-13 x4 + A-4 x2)", "A-14", "A-7", "to_a7", "to_a14")
    # Mount all 4 Quadra Thruster cowlings cleanly around A-14 (+Y, -Y, +Z, -Z) with local +X pointing REARWARD (+X of A-14)!
    q_axes = [[0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]
    for qi, qax in enumerate(q_axes):
        q_roll = _solve_roll(qax, [0, -1, 0], [1, 0, 0], [1, 0, 0])
        c7 = f"C-7_{qi}"
        add_step(9, "9-3", "m0009/13", f"Quadra Thruster Unit #{qi+1} ({c7}/A-12/A-13)", c7, "A-14", "to_hub", f"to_q{qi}", align_rot=q_roll)
        add_step(9, "9-3", "m0009/13", f"Quadra Thruster Unit #{qi+1} ({c7}/A-12/A-13)", f"A-12_{qi}", c7, "to_c7", "to_a12")
        add_step(9, "9-3", "m0009/13", f"Quadra Thruster Unit #{qi+1} ({c7}/A-12/A-13)", f"A-13_{qi}", c7, "to_c7", "to_a13")
        if qi < 2:
            add_step(9, "9-3", "m0009/13", f"Quadra Thruster Red Lock #{qi+1} (A-4)", f"A-4_{qi}", c7, "to_c7", "to_a4")

    # STEP 10: 11-BIT ESCUTCHEON SHIELD ON LEFT FOREARM (`D2-31`)
    shield_roll = _solve_roll(_unit([0.88, -0.47, 0.0]), [-1, 0, 0], [0, 0, 1], [0, 0, 1])
    add_step(10, "10-1", "m0010/14", "Escutcheon Shield Core & Upper GUND-Bits (A-10 + C-17/13/14)", "A-10", "D2-31", "to_arm", "to_shield", align_rot=shield_roll)
    add_step(10, "10-1", "m0010/14", "Escutcheon Shield Core & Upper GUND-Bits (A-10 + C-17/13/14)", "C-17", "A-10", "to_core", "to_c17")
    add_step(10, "10-1", "m0010/14", "Escutcheon Shield Core & Upper GUND-Bits (A-10 + C-17/13/14)", "C-13", "A-10", "to_core", "to_c13")
    add_step(10, "10-1", "m0010/14", "Escutcheon Shield Core & Upper GUND-Bits (A-10 + C-17/13/14)", "C-14", "A-10", "to_core", "to_c14")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-16", "A-10", "to_core", "to_c16")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-15", "A-10", "to_core", "to_c15")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-12_0", "A-10", "to_core", "to_c12_0")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-12_1", "A-10", "to_core", "to_c12_1")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-20_0", "A-10", "to_core", "to_c20_0")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "C-20_1", "A-10", "to_core", "to_c20_1")
    add_step(10, "10-2", "m0010/14", "Escutcheon Center & Lower Blade GUND-Bits (C-16/15/12/20 + A-8)", "A-8", "A-10", "to_core", "to_a8")

    # =========================================================================
    # 9 AUTHENTIC BANDAI RUNNERS (Cylindrical rails + System Injection 4-Color Runner A!)
    # Every single one of the 149 PART_* meshes placed at its exact verified
    # `data/kits/hg/wmh26/runner_part_boxes.json` coordinate!
    # =========================================================================
    pboxes = json.loads((REPO_ROOT / "data/kits/hg/wmh26/runner_part_boxes.json").read_text(encoding="utf-8"))["runners"]

    def _seg(p0: list[float], p1: list[float], d: float = 2.0) -> dict[str, Any]:
        return {"p0": p0, "p1": p1, "diameter_mm": d}

    runner_defs: dict[str, dict[str, Any]] = {
        "A": {
            "name": "Runner A (System Injection 4-Color — Red, Grey, Clear Green, Yellow)",
            "mat": "ps_frame_grey",
            "fw": 122.0, "fh": 164.0,
            "rails": [
                # Exact Bandai manual CAD peak coordinates for L-notched Runner A!
                _seg([0.03, 0.03], [0.97, 0.03], 2.9), _seg([0.03, 0.03], [0.03, 0.97], 2.9),
                _seg([0.97, 0.03], [0.97, 0.89], 2.9), _seg([0.03, 0.97], [0.54, 0.97], 2.9),
                _seg([0.54, 0.97], [0.54, 0.89], 2.5), _seg([0.54, 0.89], [0.97, 0.89], 2.5),
                _seg([0.03, 0.11], [0.97, 0.11], 2.2), _seg([0.03, 0.19], [0.97, 0.19], 2.6),
                _seg([0.03, 0.31], [0.97, 0.31], 2.2), _seg([0.03, 0.50], [0.97, 0.50], 2.6),
                _seg([0.03, 0.70], [0.97, 0.70], 2.2), _seg([0.03, 0.78], [0.97, 0.78], 2.2),
                _seg([0.49, 0.03], [0.49, 0.97], 2.6), _seg([0.74, 0.19], [0.74, 0.89], 2.2),
                _seg([0.21, 0.50], [0.21, 0.97], 2.2), _seg([0.41, 0.50], [0.41, 0.97], 2.0),
            ],
            "rings": [{"center": [0.49, 0.50], "radius_mm": 7.5, "diameter_mm": 2.8}],
            "label": {"center": [0.28, 0.03], "size_mm": [30.0, 4.8]},
            "color_zones": [
                {"material_ref": "ps_calibarn_red", "x_min_mm": -65.0, "x_max_mm": 65.0, "y_min_mm": 54.0, "y_max_mm": 85.0},
                {"material_ref": "clear_green", "x_min_mm": -65.0, "x_max_mm": -25.0, "y_min_mm": -22.0, "y_max_mm": 10.0},
                {"material_ref": "ps_calibarn_yellow", "x_min_mm": 22.0, "x_max_mm": 65.0, "y_min_mm": -85.0, "y_max_mm": -2.0},
            ],
        },
        "B": {
            "name": "Runner B (Frame Grey — WfM Articulated Inner Frame)",
            "mat": "ps_frame_grey",
            "fw": 120.0, "fh": 162.0,
            "rails": [
                _seg([0.03, 0.03], [0.97, 0.03], 2.9), _seg([0.03, 0.03], [0.03, 0.97], 2.9),
                _seg([0.97, 0.03], [0.97, 0.97], 2.9), _seg([0.03, 0.97], [0.97, 0.97], 2.9),
                _seg([0.495, 0.03], [0.495, 0.97], 2.6), _seg([0.03, 0.45], [0.97, 0.45], 2.6),
                _seg([0.03, 0.26], [0.97, 0.26], 2.3), _seg([0.03, 0.66], [0.97, 0.66], 2.3),
                _seg([0.03, 0.74], [0.97, 0.74], 2.1), _seg([0.03, 0.83], [0.97, 0.83], 2.2),
                _seg([0.27, 0.03], [0.27, 0.97], 2.2), _seg([0.73, 0.03], [0.73, 0.97], 2.2),
            ],
            "rings": [{"center": [0.495, 0.45], "radius_mm": 7.5, "diameter_mm": 2.8}],
            "label": {"center": [0.35, 0.03], "size_mm": [32.0, 4.8]},
        },
        "C": {
            "name": "Runner C (Calibarn White — Variable Rod Rifle & Escutcheon Shield)",
            "mat": "ps_calibarn_white",
            "fw": 122.0, "fh": 166.0,
            "rails": [
                # Exact Bandai manual CAD peaks: H=[0.112, 0.226, 0.522, 0.734, 0.890], V=[0.20, 0.49, 0.74]!
                _seg([0.03, 0.03], [0.97, 0.03], 2.6), _seg([0.03, 0.03], [0.03, 0.97], 2.6),
                _seg([0.97, 0.03], [0.97, 0.97], 2.6), _seg([0.03, 0.97], [0.97, 0.97], 2.6),
                _seg([0.03, 0.112], [0.97, 0.112], 2.2), _seg([0.03, 0.226], [0.97, 0.226], 2.2),
                _seg([0.03, 0.522], [0.97, 0.522], 2.2), _seg([0.03, 0.734], [0.97, 0.734], 2.0),
                _seg([0.03, 0.890], [0.97, 0.890], 2.2),
                _seg([0.49, 0.112], [0.49, 0.890], 2.2), _seg([0.20, 0.112], [0.20, 0.890], 2.0),
                _seg([0.74, 0.112], [0.74, 0.890], 1.9),
            ],
            "rings": [{"center": [0.49, 0.522], "radius_mm": 7.2, "diameter_mm": 2.4}],
            "label": {"center": [0.50, 0.03], "size_mm": [28.0, 4.2]},
        },
        "D1": {
            "name": "Runner D1 (Calibarn White — Head, Chest, Shoulders, Backpack)",
            "mat": "ps_calibarn_white",
            "fw": 114.0, "fh": 160.0,
            "rails": [
                # Exact Bandai manual CAD peaks: H=[0.274, 0.500, 0.715, 0.915], V=[0.285, 0.52, 0.75]!
                _seg([0.04, 0.03], [0.95, 0.03], 2.5), _seg([0.04, 0.03], [0.04, 0.97], 2.5),
                _seg([0.95, 0.03], [0.95, 0.97], 2.5), _seg([0.04, 0.97], [0.95, 0.97], 2.5),
                _seg([0.04, 0.274], [0.95, 0.274], 2.1), _seg([0.04, 0.500], [0.95, 0.500], 2.1),
                _seg([0.04, 0.715], [0.95, 0.715], 2.1), _seg([0.04, 0.915], [0.95, 0.915], 1.8),
                _seg([0.52, 0.03], [0.52, 0.97], 2.1), _seg([0.285, 0.03], [0.285, 0.97], 1.9),
                _seg([0.75, 0.03], [0.75, 0.97], 1.8),
            ],
            "rings": [{"center": [0.52, 0.500], "radius_mm": 7.2, "diameter_mm": 2.3}],
            "label": {"center": [0.28, 0.03], "size_mm": [26.0, 3.8]},
        },
        "D2": {
            "name": "Runner D2 (Calibarn White — Forearms, Thighs, Calves, Feet)",
            "mat": "ps_calibarn_white",
            "fw": 117.0, "fh": 160.0,
            "rails": [
                # Exact Bandai D2 peaks: V=[0.381, 0.76], H=[0.03, 0.490, 0.74, 0.844, 0.97], left ring!
                _seg([0.05, 0.03], [0.96, 0.03], 2.5), _seg([0.05, 0.03], [0.05, 0.97], 2.5),
                _seg([0.96, 0.03], [0.96, 0.74], 2.5), _seg([0.05, 0.97], [0.76, 0.97], 2.5),
                _seg([0.76, 0.74], [0.76, 0.97], 2.3), _seg([0.76, 0.74], [0.96, 0.74], 2.3),
                _seg([0.381, 0.03], [0.381, 0.97], 2.3), _seg([0.05, 0.490], [0.96, 0.490], 2.3),
                _seg([0.05, 0.147], [0.76, 0.147], 1.9), _seg([0.05, 0.74], [0.76, 0.74], 2.0),
                _seg([0.05, 0.844], [0.76, 0.844], 2.0), _seg([0.76, 0.03], [0.76, 0.74], 2.1),
            ],
            "rings": [{"center": [0.06, 0.490], "radius_mm": 6.5, "diameter_mm": 2.3}],
            "label": {"center": [0.55, 0.03], "size_mm": [26.0, 3.8]},
        },
        "E": {
            "name": "Runner E (Clear Smoke — Permet Shell Unit Covers)",
            "mat": "clear_smoke",
            "fw": 106.0, "fh": 78.0,
            "rails": [
                # Exact Bandai E peaks: V=[0.079, 0.246, 0.490, 0.753, 0.841, 0.939], H=[0.04, 0.49, 0.72, 0.96]!
                _seg([0.075, 0.04], [0.945, 0.04], 2.9), _seg([0.075, 0.04], [0.075, 0.96], 2.9),
                _seg([0.945, 0.04], [0.945, 0.96], 2.9), _seg([0.075, 0.96], [0.945, 0.96], 2.9),
                _seg([0.490, 0.04], [0.490, 0.96], 2.6), _seg([0.075, 0.49], [0.945, 0.49], 2.6),
                _seg([0.246, 0.04], [0.246, 0.96], 2.4), _seg([0.753, 0.04], [0.753, 0.96], 2.4),
                _seg([0.841, 0.04], [0.841, 0.96], 2.3),
                _seg([0.075, 0.26], [0.246, 0.26], 2.1), _seg([0.075, 0.72], [0.246, 0.72], 2.2),
                _seg([0.753, 0.26], [0.945, 0.26], 2.1), _seg([0.753, 0.72], [0.945, 0.72], 2.2),
                _seg([0.490, 0.49], [0.753, 0.72], 2.0), _seg([0.246, 0.49], [0.490, 0.26], 2.0),
            ],
            "rings": [{"center": [0.490, 0.49], "radius_mm": 7.5, "diameter_mm": 2.8}],
            "label": {"center": [0.04, 0.49], "size_mm": [5.8, 24.0]},
        },
        "F": {
            "name": "Runner F (In-Mold Rainbow Permet Score 8 — V-Fin & Chest Shell)",
            "mat": "inmold_permet",
            "fw": 46.0, "fh": 78.0,
            "rails": [
                # Exact Bandai F peaks: outer frame + top sprues + lower crossbar at v=0.92!
                _seg([0.05, 0.04], [0.95, 0.04], 2.7), _seg([0.05, 0.04], [0.05, 0.96], 2.7),
                _seg([0.95, 0.04], [0.95, 0.96], 2.7), _seg([0.05, 0.96], [0.95, 0.96], 2.7),
                _seg([0.32, 0.14], [0.32, 0.35], 2.0), _seg([0.68, 0.14], [0.68, 0.35], 2.0),
                _seg([0.05, 0.918], [0.95, 0.918], 2.0), _seg([0.50, 0.78], [0.50, 0.96], 2.2),
            ],
            "rings": [],
            "label": {"center": [0.50, 0.09], "size_mm": [39.0, 9.2]},
        },
        "BA-0": {
            "name": "Runner BA-0 (Clear Display Stand — Witch from Mercury Base)",
            "mat": "clear_stand",
            "fw": 108.0, "fh": 44.0,
            "rails": [
                # Authentic frameless Bandai BA-0 clear stand runner — tiny internal sprues ONLY!
                _seg([0.34, 0.24], [0.34, 0.78], 1.6),
                _seg([0.66, 0.24], [0.66, 0.78], 1.6),
                _seg([0.12, 0.34], [0.22, 0.34], 1.6),
            ],
            "rings": [],
            # Tucked cleanly inside BA-0-3 so no floating corner text widens the orthographic bbox!
            "label": {"center": [0.52, 0.50], "size_mm": [2.0, 2.0]},
        },
        "SB-9": {
            "name": "Runner SB-9 (Clear Light Blue — Twin Beam Saber Blades)",
            "mat": "clear_blue",
            "fw": 116.0, "fh": 21.0,
            "rails": [
                # Exact Bandai SB-9 aspect 5.52 & H=[0.18, 0.80] matching both blades inside verified boxes!
                _seg([0.03, 0.18], [0.97, 0.18], 2.0), _seg([0.03, 0.80], [0.97, 0.80], 2.0),
                _seg([0.03, 0.18], [0.03, 0.80], 2.0),
                _seg([0.03, 0.49], [0.15, 0.49], 1.5), _seg([0.78, 0.49], [0.92, 0.49], 1.5),
                _seg([0.80, 0.34], [0.80, 0.64], 1.5),
            ],
            "rings": [],
            "label": {"center": [0.46, 0.11], "size_mm": [48.0, 3.0]},
        },
    }

    # Assign exact verified runner_placement coordinates from runner_part_boxes.json!
    by_runner: dict[str, list[dict[str, Any]]] = {rid: [] for rid in runner_defs}
    code_use: dict[tuple[str, str], int] = {}
    x_nudge_mm = {"BA-0-4": -9.0, "BA-0-1": 3.5, "BA-0-2": 3.5, "BA-0-3": 3.5}
    y_nudge_mm = {"F-2": 2.0, "F-1": -3.5, "SB-9_1": 1.4, "SB-9_2": -0.2}
    for p in parts:
        rid = p["runner_id"]
        code = p["manual_part_code"]
        by_runner[rid].append(p)
        use_i = code_use.get((rid, code), 0)
        code_use[(rid, code)] = use_i + 1
        box = pboxes[rid][code][use_i]["box"]
        u = (box[0] + box[2] * 0.5) / 100.0
        v = (box[1] + box[3] * 0.5) / 100.0
        fw, fh = runner_defs[rid]["fw"], runner_defs[rid]["fh"]
        nx = x_nudge_mm.get(p["part_id"], 0.0)
        ny = y_nudge_mm.get(p["part_id"], 0.0)
        p["runner_placement"]["position_mm"] = [round((u - 0.5) * fw + nx, 2), round((0.5 - v) * fh + ny, 2), 0.0]

    runners_list = []
    for idx, rid in enumerate(runner_defs.keys()):
        cfg = runner_defs[rid]
        row, col = divmod(idx, 3)
        ox = (col - 1.0) * 240.0
        oy = -220.0 - row * 220.0
        oz = -25.0
        runners_list.append({
            "runner_id": rid,
            "display_name": cfg["name"],
            "material_ref": cfg["mat"],
            "frame_size_mm": [cfg["fw"], cfg["fh"]],
            "origin_offset_mm": [ox, oy, oz],
            "outer_rail_diameter_mm": 2.0 if rid not in ("BA-0",) else 1.5,
            "sub_rail_diameter_mm": 1.5,
            "color_zones": cfg.get("color_zones", []),
            "custom_rails": cfg["rails"],
            "custom_rings": cfg["rings"],
            "label_plate": cfg["label"],
            "part_ids": [p["part_id"] for p in by_runner[rid]],
        })

    bp: dict[str, Any] = {
        "kit_meta": {
            "grade": "hg",
            "kit_id": "wmh26",
            "name": "HG WfM #26 X-EX01 Gundam Calibarn Full Kit (1:1 Manual BOM)",
            "scale": "1/144",
            "canonical_height_m": 18.2,
            "dalong_url": "https://www.dalong.net/reviews/hg/wmh26/wmh26_p.htm",
            "sub_assembly": "full",
            "root_part_id": "B-8",
            "root_world_offset_mm": [0.0, 0.0, 87.5],
            "timeline_frames": 600,
            "clearance_profile": "digital",
            "expected_bbox_mm": {
                "width_mm": [55.0, 195.0],
                "depth_mm": [40.0, 230.0],
                "height_mm": [110.0, 175.0],
            },
            "fidelity_references": {
                "front_iso": {"source_rel_path": "review/wmh26_02.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "03_assembled_front_iso.png"},
                "rear_iso": {"source_rel_path": "review/wmh26_03.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "04_assembled_rear_iso.png"},
            },
        },
        "materials": {
            "ps_calibarn_white":  {"label": "Bandai PS Calibarn Cool White", "plastic_type": "PS", "hex": "#F1EFF6", "roughness": 0.26, "metallic": 0.0, "subsurface": 0.05},
            "ps_calibarn_red":    {"label": "Bandai PS Calibarn Vermilion",  "plastic_type": "PS", "hex": "#C8322B", "roughness": 0.28, "metallic": 0.0, "subsurface": 0.05},
            "ps_calibarn_yellow": {"label": "Bandai PS Warm Yellow",         "plastic_type": "PS", "hex": "#E3B228", "roughness": 0.30, "metallic": 0.0, "subsurface": 0.04},
            "clear_smoke":        {"label": "Bandai Clear Smoke Permet",     "plastic_type": "PS", "hex": "#2A2E38", "roughness": 0.12, "metallic": 0.08, "subsurface": 0.02, "alpha": 0.78},
            "inmold_permet":      {"label": "Bandai In-Mold Rainbow Permet", "plastic_type": "ABS", "hex": "#2E9696", "roughness": 0.14, "metallic": 0.42, "subsurface": 0.05, "emission_strength": 0.28},
            "clear_blue":         {"label": "Bandai Clear Blue Beam",        "plastic_type": "PS", "hex": "#58C8FF", "roughness": 0.10, "metallic": 0.0, "subsurface": 0.0, "alpha": 0.65, "emission_strength": 0.55},
            "clear_stand":        {"label": "Bandai Clear Display Stand",    "plastic_type": "PS", "hex": "#DCE6F2", "roughness": 0.08, "metallic": 0.0, "subsurface": 0.0, "alpha": 0.45},
        },
        "runners": runners_list,
        "parts": parts,
        "assembly_steps": steps,
    }
    return bp


def main() -> None:
    bp = build_blueprint()
    out_path = REPO_ROOT / "data" / "kits" / "hg" / "wmh26" / "full.json"
    out_path.write_text(json.dumps(bp, ensure_ascii=False, indent=2), encoding="utf-8")
    by_r = {r["runner_id"]: len(r["part_ids"]) for r in bp["runners"]}
    print(f"Generated {out_path}")
    print(f"Total 1:1 parts: {len(bp['parts'])} | By runner: {by_r} | Total steps: {len(bp['assembly_steps'])}")


if __name__ == "__main__":
    main()
