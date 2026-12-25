"""Deterministic Generator for 1:1 Bandai Manual HGCE #192 Freedom Gundam Full Blueprint.

Strictly follows `docs/SPEC.md`:
  - Emits pure declarative JSON `data/kits/hg/h192/full.json` compiled by the
    kit-agnostic Layer 1 engine (`src/blender_gen/run_blender_build.py`).
  - Single-Source-of-Truth: EVERY ONE of the 178 physical parts across ALL 12
    Bandai runners (A1: 17, A2: 7, B1: 38, B2: 18, C: 15, D: 18, E1: 32, E2: 12,
    F1: 1, F2: 1, SB-13: 2, PC-002: 17) is ONE single `PART_*` mesh that sits
    inside its cylindrical Bandai runner gate at Frame 1, previews in 3D on
    runner hover, and snaps together in official Bandai manual order (Steps 1..18)
    into the completed, 14+-joint rigged HGCE #192 Freedom Gundam!
  - Reuses Layer 2 Bandai Standard Library (`polycaps/pc_002:PC-*`).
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
    """Solve pure Z-roll align_rotation_deg=[0, 0, roll] so abs_axis_cos == 1.0000
    and child's `local_dir` best aligns with world `target_dir` (assuming identity parent)."""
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


def _rotate_xyz_vec(vec: tuple[float, float, float], rot_deg: list[float]) -> tuple[float, float, float]:
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    x, y, z = vec
    y1 = y * math.cos(rx) - z * math.sin(rx)
    z1 = y * math.sin(rx) + z * math.cos(rx)
    x1 = x
    x2 = x1 * math.cos(ry) + z1 * math.sin(ry)
    y2 = y1
    z2 = -x1 * math.sin(ry) + z1 * math.cos(ry)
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
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": cid,
        "kind": kind,
        "position_mm": [round(float(v), 3) for v in pos],
        "axis": [round(float(v), 6) for v in axis],
        "generate_geometry": gen,
    }
    if preset:
        d["preset"] = preset
    return d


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
    sx: float,
    sy: float,
    sz: float,
    loc: list[float] | None = None,
    rot: list[float] | None = None,
    bevel: float = 0.28,
    op: str = "add",
    mirror_x: bool = False,
    mat_ov: str | None = None,
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "op": op,
        "type": "box",
        "size_mm": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "bevel_mm": bevel,
        "mirror_x": mirror_x,
        "transform": _tf(loc, rot),
    }
    if mat_ov:
        d["material_override"] = mat_ov
    return d


def _cyl(
    r: float,
    depth: float,
    loc: list[float] | None = None,
    rot: list[float] | None = None,
    seg: int = 18,
    op: str = "add",
) -> dict[str, Any]:
    return {
        "op": op,
        "type": "cylinder",
        "radius_mm": round(r, 3),
        "depth_mm": round(depth, 3),
        "segments": seg,
        "transform": _tf(loc, rot),
    }


def _poly(
    pts: list[list[float]],
    depth: float,
    plane: str = "XZ",
    loc: list[float] | None = None,
    rot: list[float] | None = None,
    bevel: float = 0.25,
    op: str = "add",
    mirror_x: bool = False,
    mat_ov: str | None = None,
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "op": op,
        "type": "extrude_polygon",
        "points_2d": [[round(float(x), 3), round(float(y), 3)] for x, y in pts],
        "plane": plane,
        "depth_mm": round(depth, 3),
        "center_extrude": True,
        "bevel_mm": bevel,
        "mirror_x": mirror_x,
        "transform": _tf(loc, rot),
    }
    if mat_ov:
        d["material_override"] = mat_ov
    return d


def _loft(
    profiles: list[tuple[float, list[list[float]]]],
    axis: str = "Z",
    p_sub: int = 1,
    a_sub: int = 1,
    loc: list[float] | None = None,
    rot: list[float] | None = None,
    bevel: float = 0.18,
) -> dict[str, Any]:
    return {
        "op": "add",
        "type": "loft_profiles",
        "loft_axis": axis,
        "profile_subdiv": p_sub,
        "axis_subdiv": a_sub,
        "bevel_mm": bevel,
        "profiles": [{"z_mm": round(z, 3), "points_2d": [[round(x, 3), round(y, 3)] for x, y in pts]} for z, pts in profiles],
        "transform": _tf(loc, rot),
    }


def _blade(
    spine: list[list[float]],
    rw: float,
    tw: float,
    rt: float,
    tt: float,
    cs: str = "hex",
    loc: list[float] | None = None,
    rot: list[float] | None = None,
    mirror_x: bool = False,
) -> dict[str, Any]:
    return {
        "op": "add",
        "type": "tapered_blade",
        "blade_spine": [[round(float(v), 3) for v in pt] for pt in spine],
        "root_width_mm": rw,
        "tip_width_mm": tw,
        "root_thickness_mm": rt,
        "tip_thickness_mm": tt,
        "cross_section": cs,
        "mirror_x": mirror_x,
        "transform": _tf(loc, rot),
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
        pid: str,
        code: str,
        name: str,
        sub: str,
        runner: str,
        mat: str,
        ops: list[dict[str, Any]],
        conns: list[dict[str, Any]],
        rot_deg: list[float] | None = None,
        library_ref: str | None = None,
        optional_runner_only: bool = False,
        smooth: float = 34.0,
    ) -> None:
        entry: dict[str, Any] = {
            "part_id": pid,
            "manual_part_code": code,
            "display_name": name,
            "sub_assembly": sub,
            "runner_id": runner,
            "material_ref": mat,
            "optional_runner_only": optional_runner_only,
            "smooth_angle_deg": smooth,
            "runner_placement": {
                "position_mm": [0.0, 0.0, 0.0],
                "rotation_deg": rot_deg or [-90.0, 0.0, 0.0],
            },
            "geometry_ops": ops,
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
        dist: float = 12.0,
        exp_off: list[float] | None = None,
        joint_type: str = "fixed",
        joint_name: str | None = None,
        limits: dict[str, float] | None = None,
        cam: list[float] | None = None,
        align_rot: list[float] | None = None,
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
            "joint_type": joint_type,
            "align_rotation_deg": align_rot,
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
    # STEP 6: WAIST (`E1-11, E1-12, B1-20, A2-21, B1-29, B1-28`)
    # =========================================================================
    add_part(
        "E1-11", "E1-11", "Waist Inner Pelvis Frame Core", "waist", "E1", "ps_frame_grey",
        ops=[
            _box(15.0, 10.0, 8.2, [0, 0, 0], bevel=0.3),
            _cyl(2.2, 22.0, [0, 0, -2.2], [0, 90, 0]),  # Hip axle bar
            _cyl(2.1, 4.5, [0, 0, 4.0]),                # Waist peg to torso
        ],
        conns=[
            _c("to_torso", [0, 0, 2.6], [0, 0, 1]),
            _c("to_e1_12", [0, 0, -4.0], [0, 0, -1]),
            _c("to_crotch", [0, -5.2, -1.0], [0, -1, 0]),
            _c("to_skirt_f", [0, -5.0, 2.5], [0, -1, 0]),
            _c("to_skirt_r", [0, 5.2, 1.8], [0, 1, 0]),
            _c("to_hip_r", [-8.2, 0, -2.2], [-1, 0, 0]),
            _c("to_hip_l", [8.2, 0, -2.2], [1, 0, 0]),
            _c("to_rail_r", [-11.5, 0.5, 0.5], [-1, 0, 0]),
            _c("to_rail_l", [11.5, 0.5, 0.5], [1, 0, 0]),
            _gate([0, -5.0, 0], [0, -1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "E1-12", "E1-12", "Waist Hip Joint Swing Bar", "waist", "E1", "ps_frame_grey",
        ops=[
            _box(11.5, 7.2, 4.2, [0, 0, 0], bevel=0.25),
            _cyl(1.8, 17.0, [0, 0, 0], [0, 90, 0]),
        ],
        conns=[_c("to_core", [0, 0, 2.0], [0, 0, 1]), _gate([0, -3.6, 0], [0, -1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "B1-20", "B1-20", "Front Crotch Center Armor (White)", "waist", "B1", "ps_freedom_white",
        ops=[
            _poly([[-3.2, 5.6], [3.2, 5.6], [2.4, -7.8], [-2.4, -7.8]], 7.0, "XZ", [0, -1.2, -0.5], bevel=0.35),
            _box(4.6, 3.0, 4.8, [0, -4.0, -4.0], [10, 0, 0], bevel=0.25),
        ],
        conns=[
            _c("to_core", [0, 2.2, 0.5], [0, 1, 0]),
            _c("to_red_v", [0, -4.5, 3.4], [0, -1, 0]),
            _gate([0, 0, 5.6], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A2-21", "A2-21", "Crimson Red Crotch Top Crest", "waist", "A2", "ps_crimson_red",
        ops=[_poly([[-2.5, 2.5], [2.5, 2.5], [2.0, -2.2], [-2.0, -2.2]], 3.4, "XZ", [0, 0, 0], bevel=0.25)],
        conns=[_c("to_crotch", [0, 1.6, 0], [0, 1, 0]), _gate([0, 0, 2.5], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-29", "B1-29", "Freedom Twin Angled Front Skirts (White)", "waist", "B1", "ps_freedom_white",
        ops=[
            # Twin bold angled SEED front skirts (covering hip joints cleanly!)
            _poly([[3.2, 4.2], [11.2, 2.2], [12.4, -12.0], [5.8, -16.0], [3.0, -10.8]], 3.2, "XZ", [0, -1.8, -1.0], [10, 0, 0], bevel=0.32, mirror_x=True),
            _cyl(1.1, 7.2, [0, -0.2, 2.0], [0, 90, 0]),
        ],
        conns=[_c("to_core", [0, 1.4, 2.0], [0, 1, 0]), _gate([0, 0, 4.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-28", "B1-28", "Freedom Tapered Rear Waist Skirt (White)", "waist", "B1", "ps_freedom_white",
        ops=[
            _poly([[-9.0, 3.2], [9.0, 3.2], [7.2, -12.0], [3.8, -17.0], [-3.8, -17.0], [-7.2, -12.0]], 3.0, "XZ", [0, 2.0, -2.0], [-11, 0, 0], bevel=0.35),
        ],
        conns=[_c("to_core", [0, -1.5, 1.0], [0, -1, 0]), _gate([0, 0, 3.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )

    # =========================================================================
    # STEP 1: BODY / TORSO (`C-4` IS ROOT AT Z = 90.0mm!)
    # =========================================================================
    add_part(
        "PC-4_WAIST", "PC-4", "Waist Ball Joint Polycap Socket (PC-4)", "body", "PC-002", "pe_polycap_grey",
        ops=[],
        conns=[
            _c("to_waist", [0, 0, -1.4], [0, 0, -1]),
            _c("to_abdomen", [0, 0, 1.4], [0, 0, 1]),
            _gate([0, 2.8, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
        library_ref="polycaps/pc_002:PC-4",
    )
    add_part(
        "B1-19", "B1-19", "Freedom Lower Abdomen Torso Block (White)", "body", "B1", "ps_freedom_white",
        ops=[
            _loft([
                (-4.8, [[-7.4, -5.4], [7.4, -5.4], [6.6, 5.4], [-6.6, 5.4]]),
                ( 4.2, [[-8.8, -6.0], [8.8, -6.0], [8.0, 5.8], [-8.0, 5.8]]),
            ], "Z", 1, 0),
        ],
        conns=[
            _c("to_pc4", [0, 0, -3.2], [0, 0, -1]),
            _c("to_c4", [0, 0, 4.0], [0, 0, 1]),
            _gate([0, -5.5, 0], [0, -1, 0]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "C-4", "C-4", "Cobalt Blue Inner Torso Core (C-4)", "body", "C", "ps_cobalt_blue",
        ops=[
            _loft([
                (-5.5, [[-9.2, -6.2], [9.2, -6.2], [8.2, 6.0], [-8.2, 6.0]]),
                ( 5.5, [[-11.8, -7.0], [11.8, -7.0], [10.4, 6.6], [-10.4, 6.6]]),
            ], "Z", 1, 0),
        ],
        conns=[
            _c("to_abdomen", [0, 0, -5.2], [0, 0, -1]),
            _c("to_d7", [0, -4.0, 4.2], [0, -1, 0]),
            _c("to_d6", [0, 4.0, 4.2], [0, 1, 0]),
            _c("to_pc2_r", [-11.2, 0, 5.2], [-1, 0, 0]),
            _c("to_pc2_l", [11.2, 0, 5.2], [1, 0, 0]),
            _c("to_pc4_top", [0, 0, 8.8], [0, 0, 1]),
            _gate([0, 0, 5.5], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "PC-4_TORSO", "PC-4", "Upper Torso Neck Polycap Socket (PC-4)", "body", "PC-002", "pe_polycap_grey",
        ops=[],
        conns=[
            _c("to_c4", [0, 0, -2.5], [0, 0, -1]),
            _c("to_pc1", [0, 0, 1.0], [0, 0, 1]),
            _gate([0, 2.8, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
        library_ref="polycaps/pc_002:PC-4",
    )
    add_part(
        "PC-2_R", "PC-2", "Right Shoulder Swing Polycap (PC-2)", "body", "PC-002", "pe_polycap_grey",
        ops=[],
        conns=[
            _c("to_c4", [2.8, 0, 0], [1, 0, 0]),
            _c("to_arm", [-3.5, 0, 0], [-1, 0, 0]),
            _gate([0, 3.0, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
        library_ref="polycaps/pc_002:PC-2",
    )
    add_part(
        "PC-2_L", "PC-2", "Left Shoulder Swing Polycap (PC-2)", "body", "PC-002", "pe_polycap_grey",
        ops=[],
        conns=[
            _c("to_c4", [-2.8, 0, 0], [-1, 0, 0]),
            _c("to_arm", [3.5, 0, 0], [1, 0, 0]),
            _gate([0, 3.0, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 0.0, 0.0],
        library_ref="polycaps/pc_002:PC-2",
    )
    add_part(
        "D-7", "D-7", "Freedom Midnight Navy Front Chest Armor", "body", "D", "ps_freedom_navy",
        ops=[
            # Sculpted V-tapered SEED chest plate with central prow & side pectoral bays!
            _poly([[-13.5, 6.2], [13.5, 6.2], [11.2, -3.5], [4.2, -10.5], [-4.2, -10.5], [-11.2, -3.5]], 7.2, "XZ", [0, -2.5, 0], bevel=0.45),
            _box(6.4, 4.2, 11.5, [0, -5.2, -3.0], [12, 0, 0], bevel=0.35),
        ],
        conns=[
            _c("to_c4", [0, 3.5, 0], [0, 1, 0]),
            _c("to_a1_12", [0, 0, 6.2], [0, 0, 1]),
            _c("to_vent_r", [-8.6, -5.8, 0.2], [0, -1, 0]),
            _c("to_vent_l", [8.6, -5.8, 0.2], [0, -1, 0]),
            _c("to_a2_22", [0, -6.5, 2.2], [0, -1, 0]),
            _c("to_d5", [0, -5.0, 4.8], [0, -1, 0]),
            _gate([0, 0, 6.2], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D-6", "D-6", "Freedom Midnight Navy Back Torso Armor", "body", "D", "ps_freedom_navy",
        ops=[
            _poly([[-12.2, 5.8], [12.2, 5.8], [10.0, -5.5], [-10.0, -5.5]], 6.2, "XZ", [0, 2.5, 0], bevel=0.4),
            _cyl(1.8, 4.0, [0, 5.5, 0.5], [90, 0, 0]),  # Backpack mount socket
        ],
        conns=[
            _c("to_c4", [0, -3.0, 0], [0, -1, 0]),
            _c("to_backpack", [0, 6.5, 0.5], [0, 1, 0]),
            _gate([0, 0, 5.8], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A1-12", "A1-12", "Freedom Steel-Blue Upper Collar & Neck Ring", "body", "A1", "ps_steel_blue",
        ops=[
            _poly([[-7.5, 3.5], [7.5, 3.5], [6.2, -3.0], [-6.2, -3.0]], 7.5, "XY", [0, 0, 1.5], bevel=0.3),
            _box(3.0, 6.8, 4.0, [5.8, 0, 2.8], [0, -12, 0], bevel=0.25, mirror_x=True),
        ],
        conns=[_c("to_d7", [0, 0, -1.0], [0, 0, -1]), _gate([0, 3.5, 1.5], [0, 1, 0])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "A1-15", "A1-15", "Right Steel-Blue Chest Intake Vent", "body", "A1", "ps_steel_blue",
        ops=[
            _box(6.2, 2.2, 3.4, [0, 0, 0], [8, 0, 0], bevel=0.2),
            _box(5.2, 0.8, 0.7, [0, -1.0, 0.6], bevel=0.1),
            _box(5.2, 0.8, 0.7, [0, -1.0, -0.6], bevel=0.1),
        ],
        conns=[_c("to_d7", [0, 1.1, 0], [0, 1, 0]), _gate([0, 0, 1.7], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A1-16", "A1-16", "Left Steel-Blue Chest Intake Vent", "body", "A1", "ps_steel_blue",
        ops=[
            _box(6.2, 2.2, 3.4, [0, 0, 0], [8, 0, 0], bevel=0.2),
            _box(5.2, 0.8, 0.7, [0, -1.0, 0.6], bevel=0.1),
            _box(5.2, 0.8, 0.7, [0, -1.0, -0.6], bevel=0.1),
        ],
        conns=[_c("to_d7", [0, 1.1, 0], [0, 1, 0]), _gate([0, 0, 1.7], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A2-22", "A2-22", "Freedom Crimson Red Cockpit Hatch", "body", "A2", "ps_crimson_red",
        ops=[_poly([[-3.6, 2.2], [3.6, 2.2], [2.8, -3.2], [-2.8, -3.2]], 3.8, "XZ", [0, 0, 0], [16, 0, 0], bevel=0.3)],
        conns=[_c("to_d7", [0, 1.8, 0], [0, 1, 0]), _gate([0, 0, 2.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D-5", "D-5", "Freedom Midnight Navy Upper Cockpit Hood", "body", "D", "ps_freedom_navy",
        ops=[_poly([[-3.4, 2.6], [3.4, 2.6], [2.8, -1.8], [-2.8, -1.8]], 4.0, "XZ", [0, 0, 0], [-18, 0, 0], bevel=0.28)],
        conns=[_c("to_d7", [0, 1.8, 0], [0, 1, 0]), _gate([0, 0, 2.6], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "PC-1", "PC-1", "Neck Double-Ball Polycap Joint (PC-1)", "body", "PC-002", "pe_polycap_grey",
        ops=[],
        conns=[
            _c("to_torso", [0, 0, -3.5], [0, 0, -1]),
            _c("to_head", [0, 0, 2.0], [0, 0, 1]),
            _gate([0, 2.2, 0], [0, 1, 0]),
        ],
        rot_deg=[0.0, 90.0, 0.0],
        library_ref="polycaps/pc_002:PC-1",
    )

    # =========================================================================
    # STEP 2: HEAD (`E1-23, F1-1, A2-18, B1-38, B1-35, B1-34, F2-2, B1-36, A2-19`)
    # =========================================================================
    add_part(
        "E1-23", "E1-23", "Head Inner Frame & Neck Socket Core", "head", "E1", "ps_frame_grey",
        ops=[_box(7.2, 8.2, 6.2, [0, 0, 2.5], bevel=0.25)],
        conns=[
            _c("to_neck", [0, 0, -0.5], [0, 0, -1]),
            _c("to_eyes", [0, -3.6, 3.0], [0, -1, 0]),
            _c("to_chin", [0, -3.5, 0.5], [0, -1, 0]),
            _c("to_face", [0, -4.0, 1.8], [0, -1, 0]),
            _c("to_rear", [0, 2.2, 3.0], [0, 1, 0]),
            _c("to_front", [0, -1.8, 3.5], [0, -1, 0]),
            _gate([0, 0, 5.6], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "F1-1", "F1-1", "Clear Neon Yellow Dual-Eye Camera Visor", "head", "F1", "clear_yellow",
        ops=[
            _poly([[0.7, 0.8], [3.5, 1.4], [3.3, -0.4], [0.8, -0.7]], 1.8, "XZ", [0, -0.5, 0], bevel=0.1, mirror_x=True),
            _box(2.0, 1.4, 1.0, [0, 0.2, 0], bevel=0.1),
        ],
        conns=[_c("to_core", [0, 1.0, 0], [0, 1, 0]), _gate([0, 0, 1.2], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A2-18", "A2-18", "Crimson Red Chin Guard & Sensor Core", "head", "A2", "ps_crimson_red",
        ops=[
            _poly([[-1.3, 1.0], [1.3, 1.0], [0.8, -1.4], [-0.8, -1.4]], 2.2, "XZ", [0, -0.8, -0.5], bevel=0.15),
        ],
        conns=[_c("to_core", [0, 1.0, 0.5], [0, 1, 0]), _gate([0, 0, 1.0], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-38", "B1-38", "Freedom White Faceplate Mask", "head", "B1", "ps_freedom_white",
        ops=[
            _poly([[-2.4, 1.4], [2.4, 1.4], [1.5, -1.8], [-1.5, -1.8]], 2.2, "XZ", [0, -0.6, 0], [8, 0, 0], bevel=0.18),
        ],
        conns=[_c("to_core", [0, 0.8, 0], [0, 1, 0]), _gate([0, 0, 1.4], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-35", "B1-35", "Freedom Rear Helmet Dome Shell (White)", "head", "B1", "ps_freedom_white",
        ops=[
            _loft([
                (-3.5, [[-5.0, -1.5], [5.0, -1.5], [4.6, 4.5], [-4.6, 4.5]]),
                ( 1.5, [[-5.6, -1.5], [5.6, -1.5], [5.2, 5.2], [-5.2, 5.2]]),
                ( 5.2, [[-3.8, -1.2], [3.8, -1.2], [3.4, 4.2], [-3.4, 4.2]]),
            ], "Z", 1, 1),
            _box(3.0, 7.2, 3.0, [0, 2.0, 5.6], bevel=0.25),  # Rear camera ridge
        ],
        conns=[_c("to_core", [0, -1.8, 0], [0, -1, 0]), _gate([0, 4.5, 0], [0, 1, 0])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-34", "B1-34", "Freedom Front Helmet Crown & Cheek Guards (White)", "head", "B1", "ps_freedom_white",
        ops=[
            # Sleek SEED helmet brow & top crest
            _poly([[-5.4, 4.8], [5.4, 4.8], [5.6, 1.2], [0.0, 0.4], [-5.6, 1.2]], 5.5, "XZ", [0, -1.5, 0], bevel=0.3),
            # Left & right tapered cheek guards framing the faceplate!
            _poly([[3.0, 1.8], [5.6, 1.8], [5.0, -3.5], [2.4, -3.0]], 5.2, "XZ", [0, -1.6, 0], bevel=0.25, mirror_x=True),
            _box(3.2, 5.8, 3.2, [0, -1.0, 5.4], bevel=0.25),  # Front main camera sensor crest
        ],
        conns=[
            _c("to_core", [0, 1.6, 0], [0, 1, 0]),
            _c("to_f2", [0, -4.4, 2.8], [0, -1, 0]),
            _c("to_vfin_w", [0, -4.8, 2.4], [0, -1, 0]),
            _c("to_crest_r", [0, -5.2, 2.4], [0, -1, 0]),
            _gate([0, 0, 6.8], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "F2-2", "F2-2", "Freedom Golden-Yellow Vertical Inner V-Fin", "head", "F2", "ps_yellow",
        ops=[
            # Twin upright golden-yellow SEED inner antennas (razor-sharp tapered_blade!)
            _blade([[0.6, 0.0, 0.0], [2.4, -0.4, 5.2], [3.8, -0.6, 10.6]], 1.4, 0.22, 1.0, 0.18, "hex", mirror_x=True),
            _box(2.2, 1.2, 1.2, [0, 0, 0.4], bevel=0.12),
        ],
        conns=[_c("to_helmet", [0, 0.6, 0.4], [0, 1, 0]), _gate([0, 0, -0.4], [0, 0, -1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "B1-36", "B1-36", "Freedom White Main Outer V-Fin Antenna", "head", "B1", "ps_freedom_white",
        ops=[
            # Razor-sharp swept wide white Freedom V-fin!
            _blade([[0.5, 0.0, 0.0], [6.5, 0.6, 3.8], [13.5, 1.4, 8.2]], 1.8, 0.18, 1.1, 0.16, "diamond", mirror_x=True),
            _box(2.4, 1.2, 1.4, [0, 0, 0.2], bevel=0.12),
        ],
        conns=[_c("to_helmet", [0, 0.6, 0.2], [0, 1, 0]), _gate([0, 0, -0.4], [0, 0, -1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "A2-19", "A2-19", "Crimson Red Forehead V-Fin Center Crest", "head", "A2", "ps_crimson_red",
        ops=[_poly([[0, 2.4], [1.4, 0.2], [0.9, -1.6], [-0.9, -1.6], [-1.4, 0.2]], 1.8, "XZ", [0, 0, 0], bevel=0.15)],
        conns=[_c("to_helmet", [0, 0.9, 0], [0, 1, 0]), _gate([0, 0, 2.4], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )

    # =========================================================================
    # STEPS 3, 4, 5: SHOULDERS + RIGHT ARM & LEFT ARM (Symmetric R & L!)
    # =========================================================================
    for side, sgn, b_rid, e_rid, sub_arm, sh_b_f, sh_b_r, bic_t, bic_b, fa_f, fa_r, hand_e, hand_b, el_link in [
        ("R", -1.0, "B1", "E1", "arm_r", "B1-10", "B1-9", "B1-12", "B1-11", "B1-23", "B1-22", "E1-27", "B1-25", "E1-25"),
        ("L",  1.0, "B2", "E2", "arm_l", "B2-10", "B2-9", "B2-12", "B2-11", "B1-24", "B1-21", "E1-26", "B1-26", "E1-24"),
    ]:
        # Shoulder assembly (Step 3 x2): iconic swept wing-tip white armor + blue thruster + red tip!
        c1_id = f"C-1_{side}"
        pc3_id = f"PC-3_{side}"
        a2_20_id = f"A2-20_{side}"
        add_part(
            pc3_id, "PC-3", f"Shoulder Polycap Socket ({side})", sub_arm, "PC-002", "pe_polycap_grey",
            ops=[],
            conns=[
                _c("to_torso", [-sgn * 2.5, 0, 0], [-sgn, 0, 0]),
                _c("to_bicep", [0, 0, -4.0], [0, 0, -1]),
                _c("to_shell_f", [0, -3.5, 1.5], [0, -1, 0]),
                _c("to_shell_r", [0, 3.5, 1.5], [0, 1, 0]),
                _c("to_c1", [sgn * 6.5, 0, -0.5], [sgn, 0, 0]),
                _gate([0, 2.6, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 90.0, 0.0],
            library_ref="polycaps/pc_002:PC-3",
        )
        # Swept angular Freedom shoulder shell (Front & Rear halves!)
        sh_pts = [
            [-sgn * 4.0, 4.8],
            [ sgn * 8.5, 5.8],
            [ sgn * 15.2, 8.2],
            [ sgn * 12.0, 1.0],
            [ sgn * 8.2, -3.5],
            [-sgn * 3.8, -3.2],
        ]
        add_part(
            sh_b_f, sh_b_f, f"Freedom Swept Shoulder Front Armor ({side})", sub_arm, b_rid, "ps_freedom_white",
            ops=[_poly(sh_pts, 4.4, "XZ", [0, -2.0, 0], bevel=0.35)],
            conns=[
                _c("to_pc3", [0, 2.2, 0], [0, 1, 0]),
                _c("to_red_tip", [sgn * 11.2, -0.5, 5.4], [0, 0, 1]),
                _gate([sgn * 4.0, 0, 5.5], [0, 0, 1]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            sh_b_r, sh_b_r, f"Freedom Swept Shoulder Rear Armor ({side})", sub_arm, b_rid, "ps_freedom_white",
            ops=[_poly(sh_pts, 4.4, "XZ", [0, 2.0, 0], bevel=0.35)],
            conns=[_c("to_pc3", [0, -2.2, 0], [0, -1, 0]), _gate([sgn * 4.0, 0, 5.5], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            c1_id, "C-1", f"Cobalt Blue Shoulder Inner Thruster ({side})", sub_arm, "C", "ps_cobalt_blue",
            ops=[_poly([[0, 2.2], [sgn * 5.8, 2.0], [sgn * 4.2, -2.6], [0, -2.2]], 4.2, "XZ", [0, 0, 0], bevel=0.22)],
            conns=[_c("to_pc3", [-sgn * 0.5, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 2.2], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            a2_20_id, "A2-20", f"Crimson Red Shoulder Wingtip Trim ({side})", sub_arm, "A2", "ps_crimson_red",
            ops=[_poly([[-sgn * 3.0, 0.8], [sgn * 3.4, 2.2], [sgn * 1.4, -0.8], [-sgn * 2.5, -0.8]], 5.8, "XZ", [0, 0, 0], bevel=0.2)],
            conns=[_c("to_shell", [0, 0, -0.8], [0, 0, -1]), _gate([0, 0, 1.5], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )

        # Arm Frame & Armor (Steps 4 & 5)
        e19 = f"{e_rid}-19"
        e20 = f"{e_rid}-20"
        e21 = f"{e_rid}-21"
        add_part(
            e19, e19, f"Upper Arm Shoulder Frame Peg ({side})", sub_arm, e_rid, "ps_frame_grey",
            ops=[_cyl(2.2, 8.5, [0, 0, -3.5]), _box(4.8, 4.8, 5.5, [0, 0, -6.5], bevel=0.2)],
            conns=[
                _c("to_pc3", [0, 0, 0.8], [0, 0, 1]),
                _c("to_bic_t", [0, 0, -2.5], [0, 0, -1]),
                _c("to_bic_b", [0, 0, -6.5], [0, 0, -1]),
                _c("to_e20", [0, 0, -10.5], [0, 0, -1]),
                _gate([0, -2.4, -4.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            bic_t, bic_t, f"Upper Arm Collar Cap ({side})", sub_arm, b_rid, "ps_freedom_white",
            ops=[_box(6.6, 6.6, 4.2, [0, 0, 0], bevel=0.3)],
            conns=[_c("to_e19", [0, 0, 2.1], [0, 0, 1]), _gate([0, -3.3, 0], [0, -1, 0])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            bic_b, bic_b, f"Freedom White Bicep Armor ({side})", sub_arm, b_rid, "ps_freedom_white",
            ops=[_loft([(-4.5, [[-3.4, -3.4], [3.4, -3.4], [3.4, 3.4], [-3.4, 3.4]]), (4.5, [[-3.7, -3.7], [3.7, -3.7], [3.7, 3.7], [-3.7, 3.7]])], "Z", 1, 0)],
            conns=[_c("to_e19", [0, 0, 4.5], [0, 0, 1]), _gate([0, -3.5, 0], [0, -1, 0])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            e20, e20, f"Upper Elbow Joint Outer ({side})", sub_arm, e_rid, "ps_frame_grey",
            ops=[_box(4.8, 5.2, 6.2, [0, 0, 0], bevel=0.25)],
            conns=[
                _c("to_e19", [0, 0, 3.1], [0, 0, 1]),
                _c("to_link", [0, 0, -3.0], [0, 0, -1]),
                _gate([0, -2.6, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            el_link, el_link, f"Double-Hinge Elbow Frame Link ({side})", sub_arm, "E1", "ps_frame_grey",
            ops=[_box(4.4, 4.6, 9.5, [0, 0, -3.0], bevel=0.22), _cyl(2.2, 5.0, [0, 0, 1.0], [0, 90, 0])],
            conns=[
                _c("to_e20", [0, 0, 2.0], [0, 0, 1]),
                _c("to_e21", [0, 0, -4.5], [0, 0, -1]),
                _c("to_fa_f", [0, -3.0, -7.5], [0, -1, 0]),
                _c("to_fa_r", [0, 3.0, -7.5], [0, 1, 0]),
                _c("to_hand", [0, 0, -15.5], [0, 0, -1]),
                _gate([0, -2.3, -2.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            e21, e21, f"Lower Elbow Joint Cap ({side})", sub_arm, e_rid, "ps_frame_grey",
            ops=[_box(5.0, 5.0, 5.5, [0, 0, 0], bevel=0.25)],
            conns=[_c("to_link", [0, 0, 2.7], [0, 0, 1]), _gate([0, -2.5, 0], [0, -1, 0])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            fa_f, fa_f, f"Freedom Tapered White Forearm Front ({side})", sub_arm, "B1", "ps_freedom_white",
            ops=[_poly([[-3.7, 7.2], [3.7, 7.2], [3.2, -7.2], [-3.2, -7.2]], 3.6, "XZ", [0, -1.6, 0], bevel=0.3)],
            conns=[_c("to_link", [0, 1.8, 0], [0, 1, 0]), _gate([0, 0, 7.2], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            fa_r, fa_r, f"Freedom Tapered White Forearm Rear ({side})", sub_arm, "B1", "ps_freedom_white",
            ops=[_poly([[-3.7, 7.2], [3.7, 7.2], [3.2, -7.2], [-3.2, -7.2]], 3.6, "XZ", [0, 1.6, 0], bevel=0.3)],
            conns=[
                _c("to_link", [0, -1.8, 0], [0, -1, 0]),
                _c("to_shield", [sgn * 3.8, 1.0, 0.0], [sgn, 0, 0]),
                _gate([0, 0, 7.2], [0, 0, 1]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            hand_e, hand_e, f"Weapon-Holding Manipulator Hand ({side})", sub_arm, "E1", "ps_frame_grey",
            ops=[
                _box(4.8, 5.4, 5.8, [0, 0, -1.5], bevel=0.28),
                _cyl(1.4, 3.0, [0, 0, 2.2]),
            ],
            conns=[
                _c("to_link", [0, 0, 3.0], [0, 0, 1]),
                _c("to_back", [sgn * 2.5, 0, -1.2], [sgn, 0, 0]),
                # Angled forward-downward rifle grip axis (-Y, -Z) matching h192_01.jpg!
                _c("to_rifle", [-1.5, -3.5, -2.5], _unit([-0.15, -0.78, -0.60])),
                _gate([0, 0, 3.2], [0, 0, 1]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            hand_b, hand_b, f"White Hand Back Armor Plate ({side})", sub_arm, "B1", "ps_freedom_white",
            ops=[_box(1.6, 4.4, 4.6, [0, 0, 0], bevel=0.22)],
            conns=[_c("to_hand", [-sgn * 0.8, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 2.3], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )

    # =========================================================================
    # STEPS 7, 8, 9: RIGHT LEG & LEFT LEG (Sleek SEED Proportions!)
    # =========================================================================
    for side, sgn, b_rid, e_rid, sub_leg, hip_e1, hip_e2 in [
        ("R", -1.0, "B1", "E1", "leg_r", "E1-1", "E1-4"),
        ("L",  1.0, "B2", "E2", "leg_l", "E1-2", "E1-3"),
    ]:
        pc6_id = f"PC-6_{side}"
        pc7_id = f"PC-7_{side}"
        pc8a_id = f"PC-8_{side}_A"
        pc8b_id = f"PC-8_{side}_B"
        c2_id = f"C-2_{side}"
        c3_id = f"C-3_{side}"
        d4_id = f"D-4_{side}"
        b5 = f"{b_rid}-5"
        b6 = f"{b_rid}-6"
        b7 = f"{b_rid}-7"
        b8 = f"{b_rid}-8"
        b1 = f"{b_rid}-1"
        b2 = f"{b_rid}-2"
        b3 = f"{b_rid}-3"
        b4 = f"{b_rid}-4"
        e5 = f"{e_rid}-5"
        e6 = f"{e_rid}-6"
        e7 = f"{e_rid}-7"
        e8 = f"{e_rid}-8"
        e9 = f"{e_rid}-9"
        e10 = f"{e_rid}-10"

        # Hip joint block (E1-1/2 + PC-6 + E1-4/3)
        add_part(
            pc6_id, "PC-6", f"Hip Roll Polycap Socket ({side})", sub_leg, "PC-002", "pe_polycap_grey",
            ops=[],
            conns=[
                _c("to_waist", [-sgn * 2.5, 0, 0], [-sgn, 0, 0]),
                _c("to_hip_peg", [0, 0, -2.5], [0, 0, -1]),
                _gate([0, 2.8, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
            library_ref="polycaps/pc_002:PC-6",
        )
        add_part(
            hip_e2, hip_e2, f"Upper Thigh Swivel Shaft ({side})", sub_leg, "E1", "ps_frame_grey",
            ops=[_cyl(2.2, 8.0, [0, 0, -2.0]), _box(5.2, 5.2, 3.8, [0, 0, 1.5], bevel=0.2)],
            conns=[
                _c("to_pc6", [0, 0, 3.2], [0, 0, 1]),
                _c("to_cap", [0, 0, -5.0], [0, 0, -1]),
                _gate([0, -2.6, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            hip_e1, hip_e1, f"Thigh Top Inner Ring ({side})", sub_leg, "E1", "ps_frame_grey",
            ops=[_box(7.2, 7.6, 5.2, [0, 0, 0], bevel=0.25)],
            conns=[
                _c("to_shaft", [0, 0, 2.6], [0, 0, 1]),
                _c("to_thigh", [0, 0, -2.6], [0, 0, -1]),
                _gate([0, -3.8, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        # Sleek athletic SEED thigh armor (`B1-5`/`B2-5`)
        add_part(
            b5, b5, f"Freedom Sculpted White Thigh Armor ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[
                _loft([
                    (-9.2, [[-4.5, -5.0], [4.5, -5.0], [4.2, 4.8], [-4.2, 4.8]]),
                    ( 0.0, [[-5.6, -6.2], [5.6, -6.2], [5.2, 5.8], [-5.2, 5.8]]),
                    ( 9.2, [[-6.0, -6.5], [6.0, -6.5], [5.5, 6.0], [-5.5, 6.0]]),
                ], "Z", 1, 1),
            ],
            conns=[
                _c("to_hip", [0, 0, 9.2], [0, 0, 1]),
                _c("to_knee_core", [0, 0, -9.2], [0, 0, -1]),
                _gate([0, -5.8, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        # Double-hinge knee frame (`E1/2-5, 6, 7, 10`)
        add_part(
            e5, e5, f"Upper Knee Inner Frame ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_box(5.8, 6.8, 7.6, [0, 0, -2.0], bevel=0.25)],
            conns=[
                _c("to_thigh", [0, 0, 1.8], [0, 0, 1]),
                _c("to_e6", [-sgn * 3.0, 0, -3.0], [-sgn, 0, 0]),
                _c("to_e7", [sgn * 3.0, 0, -3.0], [sgn, 0, 0]),
                _c("to_e10", [0, 0, -5.8], [0, 0, -1]),
                _gate([0, -3.4, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            e6, e6, f"Knee Side Plate Inner ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_box(2.0, 6.2, 6.8, [0, 0, 0], bevel=0.22)],
            conns=[_c("to_e5", [sgn * 1.0, 0, 0], [sgn, 0, 0]), _gate([0, 0, 3.4], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            e7, e7, f"Knee Side Plate Outer ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_box(2.0, 6.2, 6.8, [0, 0, 0], bevel=0.22)],
            conns=[_c("to_e5", [-sgn * 1.0, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 3.4], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            e10, e10, f"Lower Knee Joint Link ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_box(5.6, 6.4, 8.5, [0, 0, -3.8], bevel=0.25)],
            conns=[
                _c("to_e5", [0, 0, 1.0], [0, 0, 1]),
                _c("to_calf_out", [sgn * 3.0, 0, -12.0], [sgn, 0, 0]),
                _c("to_calf_in", [-sgn * 3.0, 0, -12.0], [-sgn, 0, 0]),
                _c("to_shin", [0, -5.8, -13.0], [0, -1, 0]),
                _c("to_knee_cap", [0, -5.2, -0.8], [0, -1, 0]),
                _c("to_d4", [0, 6.2, -10.0], [0, 1, 0]),
                _c("to_pc8_a", [0, 0, -8.5], [0, 0, -1]),
                _c("to_pc8_b", [0, 0, -18.5], [0, 0, -1]),
                _c("to_ankle_ball", [0, 0, -25.0], [0, 0, -1]),
                _gate([0, -3.2, -2.0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        # Sculpted athletic curved SEED calf shells (`B1/2-7` & `B1/2-8`)!
        calf_profile = [
            (-16.0, [[-2.0, -3.5], [2.4, -3.5], [2.4, 3.8], [-2.0, 3.8]]),
            ( -7.0, [[-2.2, -4.4], [3.2, -4.4], [3.0, 5.4], [-2.2, 5.4]]),
            (  4.5, [[-2.4, -5.6], [4.2, -5.6], [3.8, 7.6], [-2.4, 7.6]]),
            ( 15.0, [[-2.2, -4.8], [3.2, -4.8], [3.0, 5.5], [-2.2, 5.5]]),
        ]
        add_part(
            b8, b8, f"Freedom Sculpted White Calf Outer Shell ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[
                _loft(calf_profile, "Z", 1, 1),
                # Iconic rear calf fin!
                _poly([[0, 4.0], [3.2, -2.5], [1.0, -4.5], [0, 0.5]], 2.2, "YZ", [0, 6.2, -3.0], bevel=0.2),
            ],
            conns=[_c("to_knee", [-sgn * 2.0, 0, 0], [-sgn, 0, 0]), _gate([0, 5.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            b7, b7, f"Freedom Sculpted White Calf Inner Shell ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_loft(calf_profile, "Z", 1, 1)],
            conns=[_c("to_knee", [sgn * 2.0, 0, 0], [sgn, 0, 0]), _gate([0, 5.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            b6, b6, f"Freedom Tapered Front Shin Ridge Armor ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_poly([[-2.4, 11.8], [2.4, 11.8], [1.8, -11.8], [-1.8, -11.8]], 2.8, "XZ", [0, -0.5, 0], bevel=0.3)],
            conns=[_c("to_knee", [0, 1.4, 0], [0, 1, 0]), _gate([0, 0, 11.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 90.0] if b_rid == "B1" else [-90.0, 0.0, 0.0],
        )
        add_part(
            b1, b1, f"Freedom Angular White Knee Cap ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_poly([[-3.0, 4.8], [3.0, 4.8], [2.2, -3.8], [-2.2, -3.8]], 3.2, "XZ", [0, -1.0, 0], [14, 0, 0], bevel=0.3)],
            conns=[_c("to_knee", [0, 1.6, 0], [0, 1, 0]), _gate([0, 0, 4.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            d4_id, "D-4", f"Midnight Navy Rear Calf Thruster ({side})", sub_leg, "D", "ps_freedom_navy",
            ops=[_poly([[-2.6, 3.8], [2.6, 3.8], [2.0, -3.8], [-2.0, -3.8]], 3.6, "XZ", [0, 1.0, 0], [-18, 0, 0], bevel=0.25)],
            conns=[_c("to_knee", [0, -1.8, 0], [0, -1, 0]), _gate([0, 0, 3.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            pc8a_id, "PC-8", f"Calf Upper Polycap Spacer ({side})", sub_leg, "PC-002", "pe_polycap_grey",
            ops=[], conns=[_c("to_knee", [0, 0, 1.5], [0, 0, 1]), _gate([0, 2.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0], library_ref="polycaps/pc_002:PC-8",
        )
        add_part(
            pc8b_id, "PC-8", f"Calf Lower Polycap Spacer ({side})", sub_leg, "PC-002", "pe_polycap_grey",
            ops=[], conns=[_c("to_knee", [0, 0, 1.5], [0, 0, 1]), _gate([0, 2.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0], library_ref="polycaps/pc_002:PC-8",
        )
        # Ankle ball + flared white ankle armor (`E1/2-9`, `B1/2-2`, `B1/2-3`)
        add_part(
            e9, e9, f"Ankle Ball Joint Assembly ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_cyl(2.0, 7.5, [0, 0, 0]), _box(4.8, 4.8, 4.2, [0, 0, -2.0], bevel=0.2)],
            conns=[
                _c("to_calf", [0, 0, 3.5], [0, 0, 1]),
                _c("to_guard_f", [0, -4.5, 0.5], [0, -1, 0]),
                _c("to_guard_r", [0, 4.5, 0.5], [0, 1, 0]),
                _c("to_foot", [0, 0, -4.5], [0, 0, -1]),
                _gate([0, -2.4, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            b2, b2, f"Flared White Ankle Armor Front ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_poly([[-5.2, 2.8], [5.2, 2.8], [6.6, -2.8], [-6.6, -2.8]], 3.2, "XZ", [0, -1.0, 0], [18, 0, 0], bevel=0.28)],
            conns=[_c("to_ankle", [0, 1.5, 0], [0, 1, 0]), _gate([0, 0, 2.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            b3, b3, f"Flared White Ankle Armor Rear ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_poly([[-5.0, 2.6], [5.0, 2.6], [6.2, -2.6], [-6.2, -2.6]], 3.0, "XZ", [0, 1.0, 0], [-18, 0, 0], bevel=0.28)],
            conns=[_c("to_ankle", [0, -1.5, 0], [0, -1, 0]), _gate([0, 0, 2.6], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        # Sleek pointed SEED Cobalt Blue Foot (`E1/2-8, PC-7, C-2, C-3, B1/2-4`)!
        add_part(
            e8, e8, f"Foot Inner Ankle Frame ({side})", sub_leg, e_rid, "ps_frame_grey",
            ops=[_box(5.6, 8.2, 4.5, [0, 0, -1.5], bevel=0.22)],
            conns=[
                _c("to_ankle", [0, 0, 2.2], [0, 0, 1]),
                _c("to_pc7", [0, 0, -1.8], [0, 0, -1]),
                _c("to_heel", [0, 4.2, -3.5], [0, 1, 0]),
                _c("to_toe", [0, -5.5, -4.2], [0, -1, 0]),
                _c("to_instep", [0, -5.5, -1.2], [0, -1, 0]),
                _gate([0, -4.1, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            pc7_id, "PC-7", f"Ankle Polycap Ball Socket ({side})", sub_leg, "PC-002", "pe_polycap_grey",
            ops=[], conns=[_c("to_e8", [0, 0, 1.8], [0, 0, 1]), _gate([0, 2.5, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0], library_ref="polycaps/pc_002:PC-7",
        )
        add_part(
            c2_id, "C-2", f"Cobalt Blue High-Heel Rear Foot ({side})", sub_leg, "C", "ps_cobalt_blue",
            ops=[_poly([[-4.6, 2.8], [4.6, 2.8], [3.6, -4.2], [-3.6, -4.2]], 7.2, "XZ", [0, 2.2, 0], bevel=0.35)],
            conns=[_c("to_e8", [0, -2.5, 0], [0, -1, 0]), _gate([0, 0, 2.8], [0, 0, 1])],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            c3_id, "C-3", f"Cobalt Blue Pointed Front Toe Sole ({side})", sub_leg, "C", "ps_cobalt_blue",
            ops=[
                # Pointed SEED Gundam front shoe silhouette!
                _poly([[-5.0, 5.5], [5.0, 5.5], [3.6, -7.8], [1.8, -10.5], [-1.8, -10.5], [-3.6, -7.8]], 4.2, "XY", [0, -3.5, -1.8], bevel=0.35),
            ],
            conns=[_c("to_e8", [0, 4.5, 0], [0, 1, 0]), _gate([0, -10.5, -1.8], [0, -1, 0])],
            rot_deg=[0.0, 0.0, 90.0],
        )
        add_part(
            b4, b4, f"Freedom Sloped White Foot Instep Armor ({side})", sub_leg, b_rid, "ps_freedom_white",
            ops=[_poly([[-3.6, 3.6], [3.6, 3.6], [2.2, -5.8], [-2.2, -5.8]], 3.2, "XY", [0, -2.0, 0.6], [22, 0, 0], bevel=0.3)],
            conns=[_c("to_e8", [0, 3.5, 0], [0, 1, 0]), _gate([0, -5.8, 0.6], [0, -1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )

    # =========================================================================
    # STEPS 12 & 13: XIPHIAS HIP RAIL CANNONS (R & L) — ALL `A1-1..14` LIVE HERE!!
    # =========================================================================
    for side, sgn, sub_rg, pc5_id, b_out, b_in, e13, a_rear1, a_rear2, a_sh1, a_sh2, a_sh3, a_sh4, a5_id, d1_id, d2_id, sb_b1, sb_b2 in [
        ("R", -1.0, "railgun_r", "PC-5_R", "B1-30", "B1-31", "E1-13", "A1-13", "A1-11", "A1-2", "A1-3", "A1-1", "A1-4", "A1-5_R", "D-1_R", "D-2_R", "B1-18", "B1-17"),
        ("L",  1.0, "railgun_l", "PC-5_L", "B1-33", "B1-32", "E2-13", "A1-14", "A1-10", "A1-7", "A1-8", "A1-6", "A1-9", "A1-5_L", "D-1_L", "D-2_L", "B2-18", "B2-17"),
    ]:
        add_part(
            pc5_id, "PC-5", f"Hip Rail Cannon Polycap ({side})", sub_rg, "PC-002", "pe_polycap_grey",
            ops=[],
            conns=[
                _c("to_waist", [-sgn * 2.2, 0, 0], [-sgn, 0, 0]),
                _c("to_hip_out", [sgn * 2.8, 0, 0], [sgn, 0, 0]),
                _gate([0, 2.5, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
            library_ref="polycaps/pc_002:PC-5",
        )
        # White side hip armor & rail cannon pivot mount (`B1-30/31`, `B1-33/32`) — pure Freedom White!
        add_part(
            b_out, b_out, f"Hip Rail Cannon Side Armor Outer ({side})", sub_rg, "B1", "ps_freedom_white",
            ops=[
                _poly([[-3.2, 5.5], [3.6, 4.5], [4.2, -5.8], [-2.8, -6.5]], 2.8, "YZ", [sgn * 1.2, 0, 0], bevel=0.3),
            ],
            conns=[
                _c("to_pc5", [-sgn * 1.4, 0, 0], [-sgn, 0, 0]),
                _c("to_b_in", [-sgn * 1.0, 0, -1.5], [-sgn, 0, 0]),
                _c("to_barrel", [sgn * 2.5, 0.5, -2.5], [sgn, 0, 0]),
                _c("to_rear", [sgn * 2.5, 5.5, -4.5], [sgn, 0, 0]),
                _c("to_saber", [sgn * 1.5, -2.5, 2.5], [0, -1, 0]),
                _gate([0, 0, 5.5], [0, 0, 1]),
            ],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            b_in, b_in, f"Hip Rail Cannon Side Armor Inner ({side})", sub_rg, "B1", "ps_freedom_white",
            ops=[_poly([[-2.8, 4.8], [3.2, 4.0], [3.6, -5.2], [-2.5, -5.8]], 2.0, "YZ", [0, 0, 0], bevel=0.25)],
            conns=[_c("to_b_out", [sgn * 1.0, 0, 0], [sgn, 0, 0]), _gate([0, 0, 4.8], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        # Sleek 6:1 Steel-Blue Xiphias Rail Cannon Shells (`A1-1..4`, `A1-6..9`)!
        # Modeled along X so on Runner A1 it lies flat HORIZONTALLY matching manual_A1 1:1,
        # and hangs cleanly VERTICALLY DOWNWARD along Freedom's outer thigh when assembled!
        rc_shell_pts = [[-18.0, 2.2], [18.0, 2.2], [20.5, 0.2], [17.5, -2.2], [-16.8, -2.2], [-18.5, -0.6]]
        add_part(
            a_sh1, a_sh1, f"Xiphias Rail Cannon Inner Barrel Upper ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly(rc_shell_pts, 2.2, "XY", [0, 0, 0], bevel=0.25)],
            conns=[
                _c("to_mount", [-14.0, 0, -1.2], [0, 0, -1]),
                _c("to_sh2", [0, 0, 1.4], [0, 0, 1]),
                _c("to_sh3", [0, -2.4, 0.6], [0, -1, 0]),
                _c("to_sh4", [0, 2.4, 0.6], [0, 1, 0]),
                _c("to_e13", [-16.5, 0, 0.5], [-1, 0, 0]),
                _c("to_a5", [-10.0, 0, 1.2], [0, 0, 1]),
                _c("to_d1", [19.5, 0, 0.5], [1, 0, 0]),
                _gate([0, 2.2, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a_sh2, a_sh2, f"Xiphias Rail Cannon Inner Barrel Lower ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly(rc_shell_pts, 2.2, "XY", [0, 0, 0], bevel=0.25)],
            conns=[_c("to_sh1", [0, 0, -1.2], [0, 0, -1]), _gate([0, 2.2, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a_sh3, a_sh3, f"Xiphias Rail Cannon Outer Side Trim ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly([[-16.0, 2.0], [15.5, 2.0], [16.8, -0.4], [14.2, -2.0], [-14.8, -2.0]], 2.0, "XY", [0, 0, 0], bevel=0.25)],
            conns=[_c("to_sh1", [0, 2.0, 0], [0, 1, 0]), _gate([0, 2.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a_sh4, a_sh4, f"Xiphias Rail Cannon Outer Edge Trim ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly([[-15.5, 2.0], [15.0, 2.0], [16.4, -0.4], [13.8, -2.0], [-14.2, -2.0]], 2.0, "XY", [0, 0, 0], bevel=0.25)],
            conns=[_c("to_sh1", [0, -2.0, 0], [0, -1, 0]), _gate([0, 2.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            e13, e13, f"Xiphias Rail Cannon Folding Hinge ({side})", sub_rg, e_rid if side == "L" else "E1", "ps_frame_grey",
            ops=[_box(5.5, 3.2, 2.4, [0, 0, 0], bevel=0.18)],
            conns=[_c("to_sh1", [2.7, 0, 0], [1, 0, 0]), _gate([0, 1.6, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a5_id, "A1-5", f"Xiphias Rail Cannon Fold Grip Pin ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_cyl(1.0, 10.5, [0, 0, 0], [0, 90, 0])],
            conns=[_c("to_sh1", [0, 0, -1.0], [0, 0, -1]), _gate([0, 1.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            d1_id, "D-1", f"Xiphias Rail Cannon Muzzle Tip ({side})", sub_rg, "D", "ps_freedom_navy",
            ops=[_box(3.8, 3.2, 3.2, [0, 0, 0], bevel=0.2)],
            conns=[_c("to_sh1", [-1.9, 0, 0], [-1, 0, 0]), _gate([0, 1.6, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        # Rear folded rail cannon housing (`A1-13/11`, `A1-14/10`, `D-2`)
        add_part(
            a_rear1, a_rear1, f"Xiphias Rear Housing Outer ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly([[-8.5, 3.2], [7.5, 2.4], [8.5, -2.5], [-6.5, -3.5]], 2.4, "XY", [0, 0, 0], bevel=0.25)],
            conns=[
                _c("to_mount", [0, 0, -1.2], [0, 0, -1]),
                _c("to_rear2", [0, 0, 1.6], [0, 0, 1]),
                _c("to_d2", [8.0, 0, 0.6], [1, 0, 0]),
                _gate([0, 2.8, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            a_rear2, a_rear2, f"Xiphias Rear Housing Inner ({side})", sub_rg, "A1", "ps_steel_blue",
            ops=[_poly([[-7.2, 2.8], [6.5, 2.0], [7.2, -2.2], [-5.8, -2.8]], 2.2, "XY", [0, 0, 0], bevel=0.22)],
            conns=[_c("to_rear1", [0, 0, -1.1], [0, 0, -1]), _gate([0, 2.4, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            d2_id, "D-2", f"Xiphias Rear Muzzle Vent ({side})", sub_rg, "D", "ps_freedom_navy",
            ops=[_box(4.2, 3.8, 3.2, [0, 0, 0], bevel=0.2)],
            conns=[_c("to_rear1", [-2.1, 0, 0], [-1, 0, 0]), _gate([0, 1.9, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        # Lacerta Beam Saber Hilts mounted on hip rail cannons (`B1-18/17`, `B2-18/17`)
        add_part(
            sb_b1, sb_b1, f"Lacerta Beam Saber Hilt ({side})", sub_rg, "B1" if side == "R" else "B2", "ps_freedom_white",
            ops=[_cyl(1.15, 13.5, [0, 0, 0], [90, 0, 0])],
            conns=[
                _c("to_mount", [0, 6.0, 0], [0, 1, 0]),
                _c("to_cap", [0, -6.8, 0], [0, -1, 0]),
                _gate([0, 0, 1.15], [0, 0, 1]),
            ],
            rot_deg=[90.0, 0.0, 0.0],
        )
        add_part(
            sb_b2, sb_b2, f"Lacerta Beam Saber Pommel Cap ({side})", sub_rg, "B1" if side == "R" else "B2", "ps_freedom_white",
            ops=[_cyl(1.3, 3.0, [0, 0, 0], [90, 0, 0])],
            conns=[_c("to_hilt", [0, 1.5, 0], [0, 1, 0]), _gate([0, 0, 1.3], [0, 0, 1])],
            rot_deg=[90.0, 0.0, 0.0],
        )

    # =========================================================================
    # STEPS 14, 15, 16, 17: BACKPACK + BALAENA CANNONS + 10-BLADE FREEDOM WINGS!
    # =========================================================================
    add_part(
        "D-8", "D-8", "Wing Backpack Core Half (R)", "wings", "D", "ps_freedom_navy",
        ops=[_poly([[-6.8, 6.2], [6.8, 6.2], [5.8, -6.5], [-5.8, -6.5]], 7.2, "XZ", [0, 3.5, 0], bevel=0.35)],
        conns=[
            _c("to_torso", [0, -0.5, 0], [0, -1, 0]),
            _c("to_d9", [0, 7.0, 0], [0, 1, 0]),
            _c("to_e16", [0, 7.2, -3.5], [0, 1, 0]),
            _c("to_wing_r", [-7.0, 4.5, 2.0], [-1, 0, 0]),
            _c("to_wing_l", [7.0, 4.5, 2.0], [1, 0, 0]),
            _gate([0, 3.5, 6.2], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D-9", "D-9", "Wing Backpack Core Rear Shell (L)", "wings", "D", "ps_freedom_navy",
        ops=[_poly([[-6.4, 5.8], [6.4, 5.8], [5.2, -6.0], [-5.2, -6.0]], 4.2, "XZ", [0, 2.0, 0], bevel=0.35)],
        conns=[_c("to_d8", [0, -0.2, 0], [0, -1, 0]), _gate([0, 2.0, 5.8], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "E1-16", "E1-16", "Backpack Main Vernier Thruster Block", "wings", "E1", "ps_frame_grey",
        ops=[_box(7.5, 4.0, 4.8, [0, 2.0, 0], bevel=0.25)],
        conns=[_c("to_d8", [0, 0, 0], [0, -1, 0]), _gate([0, 2.0, 2.4], [0, 0, 1])],
        rot_deg=[-90.0, 0.0, 0.0],
    )

    # Twin Iconic Freedom Wing Assemblies (R & L)!
    # Wing blades modeled in XY plane (long along X: root at +34, sharp tip at -44, +Y = leading edge)
    # so they lie 100% flat on Runners B1/B2/C/D matching Bandai manual 1:1,
    # AND sweep majestically OUTWARD & DOWNWARD behind Freedom's back via exact collinear axes!
    wing_c_fork_pts = [
        [-42.0,  2.2], [-10.0,  5.2], [18.0,  9.8], [34.0,  7.5], [38.0,  1.5],
        [24.0, -3.4],  [-4.0, -2.5], [14.0, -8.8], [-30.0, -7.0], [-36.0, -3.5],
        [-14.0, -1.8], [-42.0,  0.2],
    ]
    wing_d_edge_pts = [
        [-44.0,  1.4], [14.0,  3.5], [28.0,  8.5], [38.0,  6.2], [36.0, -2.5],
        [18.0, -5.0],  [10.0, -1.2], [-44.0, -1.0],
    ]
    balaena_pts = [
        [-32.0,  2.4], [14.0,  3.2], [22.0,  6.2], [30.0,  5.6], [30.0, -2.2],
        [16.0, -2.6],  [-28.0, -2.4], [-32.0, -0.8],
    ]
    winglet_c6_pts = [[-24.0, 1.8], [16.0, 4.0], [22.0, -2.8], [14.0, -4.4], [-24.0, -1.2]]

    for side, sgn, b_rid, e_rid, e_hinge, c_main1, c_main2, d_main1, d_main2, c5_id, c6_id, d10_id in [
        ("R", -1.0, "B1", "E1", "E1-17", "C-7", "C-9", "D-13", "D-14", "C-5_R", "C-6_R", "D-10_R"),
        ("L",  1.0, "B2", "E2", "E1-18", "C-10", "C-8", "D-12", "D-11", "C-5_L", "C-6_L", "D-10_L"),
    ]:
        e14 = f"{e_rid}-14"
        e15 = f"{e_rid}-15"
        b15 = f"{b_rid}-15"
        b16 = f"{b_rid}-16"
        b13 = f"{b_rid}-13"
        b14 = f"{b_rid}-14"

        # Exact unit normal axes for the sweeping Freedom V-cape wings (guarantees abs_axis_cos == 1.0000!)
        w1_axis = _unit([0.22 * sgn, 0.96, 0.16])
        w2_axis = _unit([0.30 * sgn, 0.94, 0.18])
        can_axis = _unit([0.26 * sgn, 0.95, 0.16])
        c6_axis = _unit([0.18 * sgn, 0.97, 0.14])

        add_part(
            e14, e14, f"Main Wing Root Pivot Joint ({side})", "wings", e_rid, "ps_frame_grey",
            ops=[_cyl(2.2, 6.5, [0, 0, 0], [0, 90, 0]), _box(6.0, 5.2, 5.2, [sgn * 2.5, 0, 0], bevel=0.22)],
            conns=[
                _c("to_bp", [-sgn * 3.0, 0, 0], [-sgn, 0, 0]),
                _c("to_c5", [sgn * 5.0, 1.5, 1.5], [sgn, 0, 0]),
                _c("to_e15", [sgn * 6.5, 1.5, 6.0], [0, 0, 1]),
                _c("to_w1", [sgn * 10.0, 2.5, 11.0], w1_axis),
                _c("to_w2", [sgn * 12.5, 8.0, 9.5], w2_axis),
                _gate([0, 2.6, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            c5_id, "C-5", f"Wing Inner Hinge Yoke ({side})", "wings", "C", "ps_cobalt_blue",
            ops=[_box(5.2, 4.5, 6.5, [0, 0, 0], bevel=0.22)],
            conns=[
                _c("to_e14", [-sgn * 2.6, 0, 0], [-sgn, 0, 0]),
                _c("to_eh", [sgn * 2.6, 0, 0], [sgn, 0, 0]),
                _gate([0, 0, 3.2], [0, 0, 1]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            e_hinge, e_hinge, f"Winglet Pivot Bracket ({side})", "wings", "E1", "ps_frame_grey",
            ops=[_box(5.5, 3.8, 5.2, [0, 0, 0], bevel=0.2)],
            conns=[
                _c("to_c5", [-sgn * 2.7, 0, 0], [-sgn, 0, 0]),
                _c("to_c6", [sgn * 2.5, 2.5, -1.0], c6_axis),
                _gate([0, 1.9, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            c6_id, "C-6", f"Cobalt Blue Inner Winglet Blade ({side})", "wings", "C", "ps_cobalt_blue",
            ops=[_poly(winglet_c6_pts, 2.6, "XY", [0, 0, 0], bevel=0.25)],
            conns=[_c("to_eh", [18.0, 0, -1.3], [0, 0, -1]), _gate([0, 3.0, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0] if side == "R" else [0.0, 0.0, 180.0],
        )
        # Balaena Plasma Cannon Hinge + Long White Cannon Halves + Dark Navy Barrel
        add_part(
            e15, e15, f"Balaena Cannon Swing Hinge ({side})", "wings", e_rid, "ps_frame_grey",
            ops=[_box(5.5, 4.5, 8.2, [0, 0, 0], bevel=0.22)],
            conns=[
                _c("to_e14", [0, 0, -4.1], [0, 0, -1]),
                _c("to_b15", [-sgn * 2.8, 0, 0], [-sgn, 0, 0]),
                _c("to_b16", [sgn * 2.8, 0, 0], [sgn, 0, 0]),
                _c("to_cannon", [sgn * 4.0, 4.0, 3.0], can_axis),
                _gate([0, -2.2, 0], [0, -1, 0]),
            ],
            rot_deg=[-90.0, 0.0, 0.0],
        )
        add_part(
            b15, b15, f"Balaena Hinge Outer Cover ({side})", "wings", b_rid, "ps_freedom_white",
            ops=[_box(2.2, 6.2, 8.5, [0, 0, 0], bevel=0.25)],
            conns=[_c("to_e15", [sgn * 1.1, 0, 0], [sgn, 0, 0]), _gate([0, 0, 4.2], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            b16, b16, f"Balaena Hinge Inner Cover ({side})", "wings", b_rid, "ps_freedom_white",
            ops=[_box(2.2, 6.2, 8.5, [0, 0, 0], bevel=0.25)],
            conns=[_c("to_e15", [-sgn * 1.1, 0, 0], [-sgn, 0, 0]), _gate([0, 0, 4.2], [0, 0, 1])],
            rot_deg=[0.0, 90.0, 0.0],
        )
        add_part(
            b13, b13, f"Balaena Plasma Beam Cannon Outer Shell ({side})", "wings", b_rid, "ps_freedom_white",
            ops=[_poly(balaena_pts, 2.8, "XY", [0, 0, 0], bevel=0.28)],
            conns=[
                _c("to_e15", [24.0, 0, -1.4], [0, 0, -1]),
                _c("to_b14", [0, 0, 2.6], [0, 0, 1]),
                _c("to_d10", [-8.0, 3.0, 1.3], [0, 1, 0]),
                _gate([0, 3.2, 0], [0, 1, 0]),
            ],
            rot_deg=[0.0, 0.0, 0.0] if b_rid == "B1" else [0.0, 0.0, 90.0],
        )
        add_part(
            b14, b14, f"Balaena Plasma Beam Cannon Inner Shell ({side})", "wings", b_rid, "ps_freedom_white",
            ops=[_poly(balaena_pts, 2.8, "XY", [0, 0, 0], bevel=0.28)],
            conns=[_c("to_b13", [0, 0, -1.4], [0, 0, -1]), _gate([0, 3.2, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0] if b_rid == "B1" else [0.0, 0.0, 90.0],
        )
        add_part(
            d10_id, "D-10", f"Balaena Dark Navy Cannon Barrel Core ({side})", "wings", "D", "ps_freedom_navy",
            ops=[_box(26.0, 2.6, 2.8, [0, 0, 0], bevel=0.2)],
            conns=[_c("to_b13", [0, -1.3, 0], [0, -1, 0]), _gate([0, 1.3, 0], [0, 1, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        # Main Forked Cobalt Blue Wing Blades (`C-7/9`, `C-8/10`) + Midnight Navy Leading Edges (`D-13/14`, `D-12/11`)!
        # Mirror Y for Left vs Right so the Midnight Navy leading edge ALWAYS borders the OUTER edge of the V-cape!
        edge_sgn = sgn
        yc_pts = [[x, y * edge_sgn] for x, y in wing_c_fork_pts]
        yd_pts = [[x, y * edge_sgn] for x, y in wing_d_edge_pts]
        add_part(
            c_main1, c_main1, f"Cobalt Blue Main Wing Blade Front ({side})", "wings", "C", "ps_cobalt_blue",
            ops=[_poly(yc_pts, 3.2, "XY", [0, 0, 0], bevel=0.3)],
            conns=[
                _c("to_e14", [30.0, 2.0 * edge_sgn, -1.6], [0, 0, -1]),
                _c("to_d_edge", [0, 5.5 * edge_sgn, 0.0], [0, edge_sgn, 0]),
                _gate([0, 5.0 * edge_sgn, 0], [0, edge_sgn, 0]),
            ],
            rot_deg=[0.0, 0.0, 173.0 if side == "L" else -173.0],
        )
        add_part(
            d_main1, d_main1, f"Midnight Navy Wing Leading Edge Front ({side})", "wings", "D", "ps_freedom_navy",
            ops=[_poly(yd_pts, 3.6, "XY", [0, 0, 0], bevel=0.3)],
            conns=[_c("to_c_wing", [0, -2.5 * edge_sgn, 0.0], [0, -edge_sgn, 0]), _gate([0, 3.2 * edge_sgn, 0], [0, edge_sgn, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )
        add_part(
            c_main2, c_main2, f"Cobalt Blue Main Wing Blade Rear ({side})", "wings", "C", "ps_cobalt_blue",
            ops=[_poly(yc_pts, 3.2, "XY", [0, 0, 0], bevel=0.3)],
            conns=[
                _c("to_e14", [30.0, 2.0 * edge_sgn, -1.6], [0, 0, -1]),
                _c("to_d_edge", [0, 5.5 * edge_sgn, 0.0], [0, edge_sgn, 0]),
                _gate([0, 5.0 * edge_sgn, 0], [0, edge_sgn, 0]),
            ],
            rot_deg=[0.0, 0.0, -7.0 if side == "R" else 7.0],
        )
        add_part(
            d_main2, d_main2, f"Midnight Navy Wing Leading Edge Rear ({side})", "wings", "D", "ps_freedom_navy",
            ops=[_poly(yd_pts, 3.6, "XY", [0, 0, 0], bevel=0.3)],
            conns=[_c("to_c_wing", [0, -2.5 * edge_sgn, 0.0], [0, -edge_sgn, 0]), _gate([0, 3.2 * edge_sgn, 0], [0, edge_sgn, 0])],
            rot_deg=[0.0, 0.0, 0.0],
        )

    # =========================================================================
    # STEP 12: WEAPONS (Lupus Beam Rifle + Laminated Shield + SB-13 Beam Sabers!)
    # =========================================================================
    # MA-M20 Lupus Beam Rifle (`E1-30, E1-32, E1-28, B1-37, E1-29, E1-31`)
    # Muzzle points along -Y (forward!), stock along +Y, white top shroud along +Z!
    rifle_pts = [
        [ 16.0,  2.8], [-18.0,  2.8], [-24.0,  0.8], [-24.0, -1.2], [-15.0, -1.6],
        [ -4.0, -3.5], [  4.0, -3.5], [  6.5, -10.5], [ 12.5, -10.5], [ 10.0, -2.8],
        [ 16.0, -2.2],
    ]
    add_part(
        "E1-30", "E1-30", "MA-M20 Lupus Beam Rifle Receiver (L)", "rifle", "E1", "ps_frame_grey",
        ops=[
            _poly(rifle_pts, 2.6, "YZ", [-1.3, 0, 0], bevel=0.22),
            _box(3.8, 3.5, 3.8, [-1.3, 8.5, -6.2], bevel=0.0, op="subtract"),
        ],
        conns=[
            _c("to_hand", [0, 9.5, -5.8], [0, 1, 0]),
            _c("to_e32", [2.6, 0, 0], [1, 0, 0]),
            _c("to_e28", [0, -4.0, -4.5], [0, 0, -1]),
            _c("to_b37", [0, -1.5, 3.0], [0, 0, 1]),
            _c("to_e29", [0, 3.5, 5.8], [0, 0, 1]),
            _c("to_e31", [0, -24.5, 0.0], [0, -1, 0]),
            _gate([-1.3, 0, 2.8], [0, 0, 1]),
        ],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "E1-32", "E1-32", "MA-M20 Lupus Beam Rifle Receiver (R)", "rifle", "E1", "ps_frame_grey",
        ops=[_poly(rifle_pts, 2.6, "YZ", [0, 0, 0], bevel=0.22)],
        conns=[_c("to_e30", [-1.3, 0, 0], [-1, 0, 0]), _gate([0, 0, 2.8], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "E1-28", "E1-28", "Lupus Beam Rifle Folding Foregrip", "rifle", "E1", "ps_frame_grey",
        ops=[_box(2.4, 3.2, 6.8, [0, 0, -2.5], [18, 0, 0], bevel=0.18)],
        conns=[_c("to_e30", [0, 0, 0.8], [0, 0, 1]), _gate([0, 1.6, 0], [0, 1, 0])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "B1-37", "B1-37", "Lupus Beam Rifle White Top Shroud", "rifle", "B1", "ps_freedom_white",
        ops=[
            _poly([[15.5, 2.6], [-17.5, 2.0], [-20.5, -1.2], [16.5, -1.2]], 5.6, "YZ", [0, 0, 0.8], bevel=0.28),
        ],
        conns=[_c("to_e30", [0, 0, -0.4], [0, 0, -1]), _gate([0, 0, 3.4], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )
    add_part(
        "E1-29", "E1-29", "Lupus Beam Rifle Optical Sensor Scope", "rifle", "E1", "ps_frame_grey",
        ops=[_cyl(2.1, 4.5, [0, 0, 0], [90, 0, 0])],
        conns=[_c("to_e30", [0, 0, -2.1], [0, 0, -1]), _gate([0, 0, 2.1], [0, 0, 1])],
        rot_deg=[0.0, 0.0, 0.0],
    )
    add_part(
        "E1-31", "E1-31", "Lupus Beam Rifle Barrel Muzzle", "rifle", "E1", "ps_frame_grey",
        ops=[_cyl(1.6, 8.5, [0, -4.0, 0], [90, 0, 0])],
        conns=[_c("to_e30", [0, 0.2, 0], [0, 1, 0]), _gate([0, -4.0, 1.6], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )

    # Laminated Anti-Beam Shield (`E1-22, D-3, B1-27, A2-17`)
    add_part(
        "E1-22", "E1-22", "Anti-Beam Shield Forearm Mount Clip", "shield", "E1", "ps_frame_grey",
        ops=[_box(4.8, 3.6, 4.2, [0, 0, 0], bevel=0.2)],
        conns=[
            _c("to_arm", [-2.4, 0, 0], [-1, 0, 0]),
            _c("to_d3", [2.4, 0, 0], [1, 0, 0]),
            _gate([0, 0, 2.1], [0, 0, 1]),
        ],
        rot_deg=[-90.0, 0.0, 0.0],
    )
    add_part(
        "D-3", "D-3", "Anti-Beam Shield Midnight Navy Core Plate", "shield", "D", "ps_freedom_navy",
        ops=[
            _poly([[-7.2, 21.0], [7.2, 21.0], [9.8, 10.5], [6.2, -21.0], [2.4, -24.5], [-2.4, -24.5], [-6.2, -21.0], [-9.8, 10.5]], 2.8, "YZ", [1.4, 0, 0], bevel=0.3),
        ],
        conns=[
            _c("to_clip", [-0.2, 0, 0], [-1, 0, 0]),
            _c("to_b27", [2.8, 0, 0], [1, 0, 0]),
            _c("to_a17", [4.8, 0, -3.0], [1, 0, 0]),
            _gate([1.4, 0, 21.0], [0, 0, 1]),
        ],
        rot_deg=[0.0, 90.0, 90.0],
    )
    add_part(
        "B1-27", "B1-27", "Anti-Beam Shield White Outer Frame (Hollowed)", "shield", "B1", "ps_freedom_white",
        ops=[
            _poly([[-7.8, 22.0], [7.8, 22.0], [10.8, 11.2], [6.8, -22.0], [2.6, -25.8], [-2.6, -25.8], [-6.8, -22.0], [-10.8, 11.2]], 3.2, "YZ", [1.6, 0, 0], bevel=0.32),
            _poly([[-4.0, 14.0], [4.0, 14.0], [4.8, 6.0], [2.8, -15.5], [-2.8, -15.5], [-4.8, 6.0]], 5.0, "YZ", [1.6, 0, 0], bevel=0.0, op="subtract"),
        ],
        conns=[_c("to_d3", [0.0, 0, 0], [-1, 0, 0]), _gate([1.6, 0, 22.0], [0, 0, 1])],
        rot_deg=[0.0, -90.0, 0.0],
    )
    add_part(
        "A2-17", "A2-17", "Anti-Beam Shield Crimson Red Center Spine Fin", "shield", "A2", "ps_crimson_red",
        ops=[
            _poly([[-2.4, 14.0], [2.4, 14.0], [1.4, -17.0], [-1.4, -17.0]], 3.0, "YZ", [1.5, 0, 0], bevel=0.25),
        ],
        conns=[_c("to_d3", [0.0, 0, 0], [-1, 0, 0]), _gate([1.5, 0, 14.0], [0, 0, 1])],
        rot_deg=[0.0, 90.0, 0.0],
    )

    # Clear Pink Beam Saber Blades (`SB-13-1` x2 — optional_runner_only, identical to h191!)
    for idx_sb in (1, 2):
        add_part(
            f"SB-13_{idx_sb}", "SB-13-1", f"Clear Pink Beam Saber Effect Blade #{idx_sb}", "weapons", "SB-13", "clear_pink",
            ops=[
                _blade([[0, 0, 0], [0, 0, 48.0], [0, 0, 82.0]], 2.1, 0.25, 2.1, 0.25, "hex"),
                _cyl(0.8, 4.5, [0, 0, -2.0]),
            ],
            conns=[_gate([0, 0, -4.0], [0, 0, -1])],
            rot_deg=[0.0, -90.0, 0.0],
            optional_runner_only=True,
        )

    # =========================================================================
    # OFFICIAL BANDAI MANUAL ASSEMBLY GRAPH (Strictly Monotonic Steps 1..12!)
    # Root = `C-4` (Step 1 Body Core) -> 100% Connected Tree!
    # =========================================================================
    # STEP 1: BODY / TORSO (`C-4` is root!)
    add_step(1, "1-1", "m0005/1", "Torso Upper Polycap & Shoulder Sockets (PC-4 + PC-2 R/L -> C-4)", "PC-4_TORSO", "C-4", "to_c4", "to_pc4_top")
    add_step(1, "1-1", "m0005/1", "Torso Upper Polycap & Shoulder Sockets (PC-4 + PC-2 R/L -> C-4)", "PC-2_R", "C-4", "to_c4", "to_pc2_r")
    add_step(1, "1-1", "m0005/1", "Torso Upper Polycap & Shoulder Sockets (PC-4 + PC-2 R/L -> C-4)", "PC-2_L", "C-4", "to_c4", "to_pc2_l")
    add_step(1, "1-2", "m0005/1", "Lower Abdomen Block (B1-19 -> C-4)", "B1-19", "C-4", "to_c4", "to_abdomen")
    add_step(1, "1-3", "m0005/1", "Midnight Navy Chest & Back Armor (D-7 + D-6 -> C-4)", "D-7", "C-4", "to_c4", "to_d7")
    add_step(1, "1-3", "m0005/1", "Midnight Navy Chest & Back Armor (D-7 + D-6 -> C-4)", "D-6", "C-4", "to_c4", "to_d6")
    add_step(1, "1-4", "m0005/1", "Steel-Blue Collar & Chest Vents (A1-12/15/16 -> D-7)", "A1-12", "D-7", "to_d7", "to_a1_12")
    add_step(1, "1-4", "m0005/1", "Steel-Blue Collar & Chest Vents (A1-12/15/16 -> D-7)", "A1-15", "D-7", "to_d7", "to_vent_r")
    add_step(1, "1-4", "m0005/1", "Steel-Blue Collar & Chest Vents (A1-12/15/16 -> D-7)", "A1-16", "D-7", "to_d7", "to_vent_l")
    add_step(1, "1-5", "m0005/1", "Crimson Cockpit Hatch & Hood (A2-22 + D-5 -> D-7)", "A2-22", "D-7", "to_d7", "to_a2_22")
    add_step(1, "1-5", "m0005/1", "Crimson Cockpit Hatch & Hood (A2-22 + D-5 -> D-7)", "D-5", "D-7", "to_d7", "to_d5")
    add_step(1, "1-6", "m0005/1", "Neck Double-Ball Polycap (PC-1 -> PC-4)", "PC-1", "PC-4_TORSO", "to_torso", "to_pc1",
             joint_type="ball", joint_name="neck", limits={"x_min": -25, "x_max": 28, "y_min": -18, "y_max": 18, "z_min": -60, "z_max": 60})

    # STEP 2: HEAD
    add_step(2, "2-1", "m0005/2", "Head Inner Core (E1-23 -> PC-1)", "E1-23", "PC-1", "to_neck", "to_head")
    add_step(2, "2-2", "m0005/2", "Clear Yellow Eyes, Red Chin & Faceplate (F1-1/A2-18/B1-38)", "F1-1", "E1-23", "to_core", "to_eyes")
    add_step(2, "2-2", "m0005/2", "Clear Yellow Eyes, Red Chin & Faceplate (F1-1/A2-18/B1-38)", "A2-18", "E1-23", "to_core", "to_chin")
    add_step(2, "2-2", "m0005/2", "Clear Yellow Eyes, Red Chin & Faceplate (F1-1/A2-18/B1-38)", "B1-38", "E1-23", "to_core", "to_face")
    add_step(2, "2-3", "m0005/2", "Freedom Helmet Shells (B1-35 + B1-34 -> E1-23)", "B1-35", "E1-23", "to_core", "to_rear")
    add_step(2, "2-3", "m0005/2", "Freedom Helmet Shells (B1-35 + B1-34 -> E1-23)", "B1-34", "E1-23", "to_core", "to_front")
    add_step(2, "2-4", "m0005/2", "Dual V-Fin Antennas & Red Crest (F2-2 + B1-36 + A2-19)", "F2-2", "B1-34", "to_helmet", "to_f2")
    add_step(2, "2-4", "m0005/2", "Dual V-Fin Antennas & Red Crest (F2-2 + B1-36 + A2-19)", "B1-36", "B1-34", "to_helmet", "to_vfin_w")
    add_step(2, "2-4", "m0005/2", "Dual V-Fin Antennas & Red Crest (F2-2 + B1-36 + A2-19)", "A2-19", "B1-34", "to_helmet", "to_crest_r")

    # STEP 3: SHOULDERS (R & L)
    for side, sh_f, sh_r, j_sh in [
        ("R", "B1-10", "B1-9", "shoulder_r"),
        ("L", "B2-10", "B2-9", "shoulder_l"),
    ]:
        pc3 = f"PC-3_{side}"
        add_step(3, f"3-{side}1", "m0005/3", f"Shoulder Polycap Socket ({side})", pc3, f"PC-2_{side}", "to_torso", "to_arm",
                 joint_type="ball", joint_name=j_sh, limits={"x_min": -120, "x_max": 120, "y_min": -95, "y_max": 95, "z_min": -60, "z_max": 60})
        add_step(3, f"3-{side}2", "m0005/3", f"Swept White Shoulder Shells ({sh_f}/{sh_r})", sh_f, pc3, "to_pc3", "to_shell_f")
        add_step(3, f"3-{side}2", "m0005/3", f"Swept White Shoulder Shells ({sh_f}/{sh_r})", sh_r, pc3, "to_pc3", "to_shell_r")
        add_step(3, f"3-{side}3", "m0005/3", f"Cobalt Thruster & Red Wingtip (C-1 + A2-20)", f"C-1_{side}", pc3, "to_pc3", "to_c1")
        add_step(3, f"3-{side}3", "m0005/3", f"Cobalt Thruster & Red Wingtip (C-1 + A2-20)", f"A2-20_{side}", sh_f, "to_shell", "to_red_tip")

    # STEPS 4 & 5: RIGHT ARM & LEFT ARM
    for side, maj, b_rid, e_rid, bic_t, bic_b, fa_f, fa_r, hand_e, hand_b, el_link, j_el in [
        ("R", 4, "B1", "E1", "B1-12", "B1-11", "B1-23", "B1-22", "E1-27", "B1-25", "E1-25", "elbow_r"),
        ("L", 5, "B2", "E2", "B2-12", "B2-11", "B1-24", "B1-21", "E1-26", "B1-26", "E1-24", "elbow_l"),
    ]:
        pc3 = f"PC-3_{side}"
        e19, e20, e21 = f"{e_rid}-19", f"{e_rid}-20", f"{e_rid}-21"
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Bicep Frame & Armor ({e19}/{bic_t}/{bic_b})", e19, pc3, "to_pc3", "to_bicep")
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Bicep Frame & Armor ({e19}/{bic_t}/{bic_b})", bic_t, e19, "to_e19", "to_bic_t")
        add_step(maj, f"{maj}-1", f"m0005/{maj}", f"Bicep Frame & Armor ({e19}/{bic_t}/{bic_b})", bic_b, e19, "to_e19", "to_bic_b")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Double-Hinge Elbow ({e20}/{el_link}/{e21})", e20, e19, "to_e19", "to_e20")
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Double-Hinge Elbow ({e20}/{el_link}/{e21})", el_link, e20, "to_e20", "to_link",
                 joint_type="double_hinge", joint_name=j_el, limits={"x_min": -140, "x_max": 5})
        add_step(maj, f"{maj}-2", f"m0005/{maj}", f"Double-Hinge Elbow ({e20}/{el_link}/{e21})", e21, el_link, "to_link", "to_e21")
        add_step(maj, f"{maj}-3", f"m0005/{maj}", f"White Forearm Armor ({fa_f}/{fa_r})", fa_f, el_link, "to_link", "to_fa_f")
        add_step(maj, f"{maj}-3", f"m0005/{maj}", f"White Forearm Armor ({fa_f}/{fa_r})", fa_r, el_link, "to_link", "to_fa_r")
        add_step(maj, f"{maj}-4", f"m0005/{maj}", f"Manipulator Hand ({hand_e}/{hand_b})", hand_e, el_link, "to_link", "to_hand")
        add_step(maj, f"{maj}-4", f"m0005/{maj}", f"Manipulator Hand ({hand_e}/{hand_b})", hand_b, hand_e, "to_hand", "to_back")

    # STEP 6: WAIST CORE & SKIRTS
    add_step(6, "6-1", "m0006/10", "Waist Ball Polycap (PC-4 -> B1-19)", "PC-4_WAIST", "B1-19", "to_abdomen", "to_pc4",
             joint_type="ball", joint_name="waist", limits={"x_min": -18, "x_max": 18, "y_min": -12, "y_max": 12, "z_min": -35, "z_max": 35})
    add_step(6, "6-1", "m0006/10", "Waist Pelvis Frame Core (E1-11 + E1-12)", "E1-11", "PC-4_WAIST", "to_torso", "to_waist")
    add_step(6, "6-1", "m0006/10", "Waist Pelvis Frame Core (E1-11 + E1-12)", "E1-12", "E1-11", "to_core", "to_e1_12")
    add_step(6, "6-2", "m0006/10", "Waist Front & Rear Skirts (B1-28 + B1-29)", "B1-28", "E1-11", "to_core", "to_skirt_r")
    add_step(6, "6-2", "m0006/10", "Waist Front & Rear Skirts (B1-28 + B1-29)", "B1-29", "E1-11", "to_core", "to_skirt_f",
             joint_type="hinge", joint_name="skirt_f_r", limits={"x_min": -55, "x_max": 10})
    add_step(6, "6-3", "m0006/10", "Crotch Center Armor & Red Crest (B1-20 + A2-21)", "B1-20", "E1-11", "to_core", "to_crotch")
    add_step(6, "6-3", "m0006/10", "Crotch Center Armor & Red Crest (B1-20 + A2-21)", "A2-21", "B1-20", "to_crotch", "to_red_v")

    # STEPS 7 & 8: RIGHT LEG & LEFT LEG (Full Ankle & Pointed Cobalt SEED Foot!)
    for side, maj, b_rid, e_rid, hip_e1, hip_e2, j_hip, j_kn, j_an in [
        ("R", 7, "B1", "E1", "E1-1", "E1-4", "hip_r", "knee_r", "ankle_r"),
        ("L", 8, "B2", "E2", "E1-2", "E1-3", "hip_l", "knee_l", "ankle_l"),
    ]:
        pc6 = f"PC-6_{side}"
        e5, e6, e7, e8, e9, e10 = f"{e_rid}-5", f"{e_rid}-6", f"{e_rid}-7", f"{e_rid}-8", f"{e_rid}-9", f"{e_rid}-10"
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Thigh ({pc6}/{hip_e2}/{hip_e1}/{b_rid}-5)", pc6, "E1-11", "to_waist", f"to_hip_{side.lower()}",
                 joint_type="ball", joint_name=j_hip, limits={"x_min": -95, "x_max": 60, "y_min": -45, "y_max": 45, "z_min": -45, "z_max": 45})
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Thigh ({pc6}/{hip_e2}/{hip_e1}/{b_rid}-5)", hip_e2, pc6, "to_pc6", "to_hip_peg")
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Thigh ({pc6}/{hip_e2}/{hip_e1}/{b_rid}-5)", hip_e1, hip_e2, "to_shaft", "to_cap")
        add_step(maj, f"{maj}-1", f"m0006/{maj+1}", f"Hip Joint & Thigh ({pc6}/{hip_e2}/{hip_e1}/{b_rid}-5)", f"{b_rid}-5", hip_e1, "to_hip", "to_thigh")
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"Double-Hinge Knee Frame ({e5}/{e6}/{e7}/{e10})", e5, f"{b_rid}-5", "to_thigh", "to_knee_core")
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"Double-Hinge Knee Frame ({e5}/{e6}/{e7}/{e10})", e6, e5, "to_e5", "to_e6")
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"Double-Hinge Knee Frame ({e5}/{e6}/{e7}/{e10})", e7, e5, "to_e5", "to_e7")
        add_step(maj, f"{maj}-2", f"m0006/{maj+1}", f"Double-Hinge Knee Frame ({e5}/{e6}/{e7}/{e10})", e10, e5, "to_e5", "to_e10",
                 joint_type="double_hinge", joint_name=j_kn, limits={"x_min": 0, "x_max": 145})
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf & Shin Armor ({b_rid}-8/7/6/1 + D-4)", f"{b_rid}-8", e10, "to_knee", "to_calf_out")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf & Shin Armor ({b_rid}-8/7/6/1 + D-4)", f"{b_rid}-7", e10, "to_knee", "to_calf_in")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf & Shin Armor ({b_rid}-8/7/6/1 + D-4)", f"{b_rid}-6", e10, "to_knee", "to_shin")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf & Shin Armor ({b_rid}-8/7/6/1 + D-4)", f"{b_rid}-1", e10, "to_knee", "to_knee_cap")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Sculpted Calf & Shin Armor ({b_rid}-8/7/6/1 + D-4)", f"D-4_{side}", e10, "to_knee", "to_d4")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Calf Polycaps (PC-8 x2)", f"PC-8_{side}_A", e10, "to_knee", "to_pc8_a")
        add_step(maj, f"{maj}-3", f"m0006/{maj+1}", f"Calf Polycaps (PC-8 x2)", f"PC-8_{side}_B", e10, "to_knee", "to_pc8_b")
        add_step(maj, f"{maj}-4", f"m0006/{maj+1}", f"Ankle Joint & Flared Guards ({e9}/{b_rid}-2/3)", e9, e10, "to_calf", "to_ankle_ball",
                 joint_type="ball", joint_name=j_an, limits={"x_min": -38, "x_max": 38, "y_min": -25, "y_max": 25})
        add_step(maj, f"{maj}-4", f"m0006/{maj+1}", f"Ankle Joint & Flared Guards ({e9}/{b_rid}-2/3)", f"{b_rid}-2", e9, "to_ankle", "to_guard_f")
        add_step(maj, f"{maj}-4", f"m0006/{maj+1}", f"Ankle Joint & Flared Guards ({e9}/{b_rid}-2/3)", f"{b_rid}-3", e9, "to_ankle", "to_guard_r")
        add_step(maj, f"{maj}-5", "m0006/7", f"Cobalt Blue SEED Foot ({e8}/PC-7/C-2/C-3/{b_rid}-4)", e8, e9, "to_ankle", "to_foot")
        add_step(maj, f"{maj}-5", "m0006/7", f"Cobalt Blue SEED Foot ({e8}/PC-7/C-2/C-3/{b_rid}-4)", f"PC-7_{side}", e8, "to_e8", "to_pc7")
        add_step(maj, f"{maj}-5", "m0006/7", f"Cobalt Blue SEED Foot ({e8}/PC-7/C-2/C-3/{b_rid}-4)", f"C-2_{side}", e8, "to_e8", "to_heel")
        add_step(maj, f"{maj}-5", "m0006/7", f"Cobalt Blue SEED Foot ({e8}/PC-7/C-2/C-3/{b_rid}-4)", f"C-3_{side}", e8, "to_e8", "to_toe")
        add_step(maj, f"{maj}-5", "m0006/7", f"Cobalt Blue SEED Foot ({e8}/PC-7/C-2/C-3/{b_rid}-4)", f"{b_rid}-4", e8, "to_e8", "to_instep")

    # STEP 9: XIPHIAS HIP RAIL CANNONS (R & L — ALL `A1-1..14` hanging vertically along outer thighs!)
    for side, sgn, pc5, b_out, b_in, e13, a_r1, a_r2, a_s1, a_s2, a_s3, a_s4, a5, d1, d2, sb1, sb2 in [
        ("R", -1.0, "PC-5_R", "B1-30", "B1-31", "E1-13", "A1-13", "A1-11", "A1-2", "A1-3", "A1-1", "A1-4", "A1-5_R", "D-1_R", "D-2_R", "B1-18", "B1-17"),
        ("L",  1.0, "PC-5_L", "B1-33", "B1-32", "E2-13", "A1-14", "A1-10", "A1-7", "A1-8", "A1-6", "A1-9", "A1-5_L", "D-1_L", "D-2_L", "B2-18", "B2-17"),
    ]:
        rc_roll = _solve_roll([sgn, 0, 0], [0, 0, -1], [1, 0, 0], [0.0, 0.08, -0.997], [0, 1, 0], [0, 1, 0])
        rr_roll = _solve_roll([sgn, 0, 0], [0, 0, -1], [1, 0, 0], [0.0, 0.35, -0.936], [0, 1, 0], [0, 1, 0])
        add_step(9, f"9-{side}1", "m0007/12", f"Xiphias Rail Cannon Hip Mount ({pc5}/{b_out}/{b_in})", pc5, "E1-11", "to_waist", f"to_rail_{side.lower()}")
        add_step(9, f"9-{side}1", "m0007/12", f"Xiphias Rail Cannon Hip Mount ({pc5}/{b_out}/{b_in})", b_out, pc5, "to_pc5", "to_hip_out")
        add_step(9, f"9-{side}1", "m0007/12", f"Xiphias Rail Cannon Hip Mount ({pc5}/{b_out}/{b_in})", b_in, b_out, "to_b_out", "to_b_in")
        add_step(9, f"9-{side}2", "m0007/12", f"Steel-Blue Xiphias Folding Barrel ({a_s1}/{a_s2}/{a_s3}/{a_s4})", a_s1, b_out, "to_mount", "to_barrel",
                 align_rot=rc_roll)
        add_step(9, f"9-{side}2", "m0007/12", f"Steel-Blue Xiphias Folding Barrel ({a_s1}/{a_s2}/{a_s3}/{a_s4})", a_s2, a_s1, "to_sh1", "to_sh2")
        add_step(9, f"9-{side}2", "m0007/12", f"Steel-Blue Xiphias Folding Barrel ({a_s1}/{a_s2}/{a_s3}/{a_s4})", a_s3, a_s1, "to_sh1", "to_sh3")
        add_step(9, f"9-{side}2", "m0007/12", f"Steel-Blue Xiphias Folding Barrel ({a_s1}/{a_s2}/{a_s3}/{a_s4})", a_s4, a_s1, "to_sh1", "to_sh4")
        add_step(9, f"9-{side}2", "m0007/12", f"Xiphias Hinge, Pin & Muzzle ({e13}/{a5}/{d1})", e13, a_s1, "to_sh1", "to_e13")
        add_step(9, f"9-{side}2", "m0007/12", f"Xiphias Hinge, Pin & Muzzle ({e13}/{a5}/{d1})", a5, a_s1, "to_sh1", "to_a5")
        add_step(9, f"9-{side}2", "m0007/12", f"Xiphias Hinge, Pin & Muzzle ({e13}/{a5}/{d1})", d1, a_s1, "to_sh1", "to_d1")
        add_step(9, f"9-{side}3", "m0007/12", f"Xiphias Rear Housing ({a_r1}/{a_r2}/{d2})", a_r1, b_out, "to_mount", "to_rear",
                 align_rot=rr_roll)
        add_step(9, f"9-{side}3", "m0007/12", f"Xiphias Rear Housing ({a_r1}/{a_r2}/{d2})", a_r2, a_r1, "to_rear1", "to_rear2")
        add_step(9, f"9-{side}3", "m0007/12", f"Xiphias Rear Housing ({a_r1}/{a_r2}/{d2})", d2, a_r1, "to_rear1", "to_d2")
        add_step(9, f"9-{side}4", "m0007/12", f"Lacerta Beam Saber Hilt ({sb1}/{sb2})", sb1, b_out, "to_mount", "to_saber")
        add_step(9, f"9-{side}4", "m0007/12", f"Lacerta Beam Saber Hilt ({sb1}/{sb2})", sb2, sb1, "to_hilt", "to_cap")

    # STEP 10: BACKPACK & TWIN BALAENA PLASMA BEAM CANNONS
    add_step(10, "10-1", "m0007/14", "Wing Backpack Core (D-8 + D-9 + E1-16 -> D-6)", "D-8", "D-6", "to_torso", "to_backpack")
    add_step(10, "10-1", "m0007/14", "Wing Backpack Core (D-8 + D-9 + E1-16 -> D-6)", "D-9", "D-8", "to_d8", "to_d9")
    add_step(10, "10-1", "m0007/14", "Wing Backpack Core (D-8 + D-9 + E1-16 -> D-6)", "E1-16", "D-8", "to_d8", "to_e16")

    for side, sgn, b_rid, e_rid, d10 in [
        ("R", -1.0, "B1", "E1", "D-10_R"),
        ("L",  1.0, "B2", "E2", "D-10_L"),
    ]:
        e14, e15 = f"{e_rid}-14", f"{e_rid}-15"
        b15, b16, b13, b14 = f"{b_rid}-15", f"{b_rid}-16", f"{b_rid}-13", f"{b_rid}-14"
        can_axis = _unit([0.26 * sgn, 0.95, 0.16])
        can_roll = _solve_roll(can_axis, [0, 0, -1], [-1, 0, 0], [0.32 * sgn, 0.18, -0.93])
        add_step(10, f"10-{side}1", "m0007/14", f"Main Wing Root Pivot ({e14})", e14, "D-8", "to_bp", f"to_wing_{side.lower()}")
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({e15}/{b15}/{b16}/{b13}/{b14}/D-10)", e15, e14, "to_e14", "to_e15")
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({e15}/{b15}/{b16}/{b13}/{b14}/D-10)", b15, e15, "to_e15", "to_b15")
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({e15}/{b15}/{b16}/{b13}/{b14}/D-10)", b16, e15, "to_e15", "to_b16")
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({b13}/{b14}/D-10)", b13, e15, "to_e15", "to_cannon",
                 align_rot=can_roll)
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({b13}/{b14}/D-10)", b14, b13, "to_b13", "to_b14")
        add_step(10, f"10-{side}2", "m0007/14", f"Balaena Plasma Beam Cannon ({b13}/{b14}/D-10)", d10, b13, "to_b13", "to_d10")

    # STEP 11: ICONIC 10-BLADE FREEDOM WINGS (Sweeping V-Cape behind back — abs_axis_cos == 1.0000!)
    for side, sgn, e_rid, e_h, cm1, cm2, dm1, dm2, c5, c6 in [
        ("R", -1.0, "E1", "E1-17", "C-7", "C-9", "D-13", "D-14", "C-5_R", "C-6_R"),
        ("L",  1.0, "E2", "E1-18", "C-10", "C-8", "D-12", "D-11", "C-5_L", "C-6_L"),
    ]:
        e14 = f"{e_rid}-14"
        w1_axis = _unit([0.22 * sgn, 0.96, 0.16])
        w2_axis = _unit([0.30 * sgn, 0.94, 0.18])
        c6_axis = _unit([0.18 * sgn, 0.97, 0.14])
        # Tip (-local X) sweeps heroically wider outward & downward matching h192_01/02 V-cape!
        w1_roll = _solve_roll(w1_axis, [0, 0, -1], [-1, 0, 0], [0.54 * sgn, 0.16, -0.82], [0, sgn, 0], [sgn, 0, 0.4])
        w2_roll = _solve_roll(w2_axis, [0, 0, -1], [-1, 0, 0], [0.62 * sgn, 0.22, -0.75], [0, sgn, 0], [sgn, 0, 0.4])
        c6_roll = _solve_roll(c6_axis, [0, 0, -1], [-1, 0, 0], [0.34 * sgn, 0.20, -0.92])

        add_step(11, f"11-{side}1", "m0008/15", f"Inner Cobalt Winglet ({c5}/{e_h}/{c6})", c5, e14, "to_e14", "to_c5")
        add_step(11, f"11-{side}1", "m0008/15", f"Inner Cobalt Winglet ({c5}/{e_h}/{c6})", e_h, c5, "to_c5", "to_eh")
        add_step(11, f"11-{side}1", "m0008/15", f"Inner Cobalt Winglet ({c6})", c6, e_h, "to_eh", "to_c6",
                 align_rot=c6_roll)
        add_step(11, f"11-{side}2", "m0008/15", f"Freedom Main Wing Blade Front ({cm1} + {dm1})", cm1, e14, "to_e14", "to_w1",
                 align_rot=w1_roll)
        add_step(11, f"11-{side}2", "m0008/15", f"Freedom Main Wing Blade Front ({cm1} + {dm1})", dm1, cm1, "to_c_wing", "to_d_edge")
        add_step(11, f"11-{side}3", "m0008/16", f"Freedom Main Wing Blade Rear ({cm2} + {dm2})", cm2, e14, "to_e14", "to_w2",
                 align_rot=w2_roll)
        add_step(11, f"11-{side}3", "m0008/16", f"Freedom Main Wing Blade Rear ({cm2} + {dm2})", dm2, cm2, "to_c_wing", "to_d_edge")

    # STEP 12: WEAPONS (Lupus Beam Rifle on Right Hand + Anti-Beam Shield on Left Forearm!)
    rifle_p_axis = _unit([-0.15, -0.78, -0.60])
    rifle_roll = _solve_roll(rifle_p_axis, [0, 1, 0], [0, 0, 1], [0.0, -0.58, 0.81])
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "E1-30", "E1-27", "to_hand", "to_rifle",
             align_rot=rifle_roll)
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "E1-32", "E1-30", "to_e30", "to_e32")
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "E1-28", "E1-30", "to_e30", "to_e28")
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "B1-37", "E1-30", "to_e30", "to_b37")
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "E1-29", "E1-30", "to_e30", "to_e29")
    add_step(12, "12-1", "m0009/18", "MA-M20 Lupus Beam Rifle (E1-30/32/28/B1-37/E1-29/31)", "E1-31", "E1-30", "to_e30", "to_e31")

    add_step(12, "12-2", "m0009/18", "Laminated Anti-Beam Shield (E1-22 + D-3 + B1-27 + A2-17)", "E1-22", "B1-21", "to_arm", "to_shield")
    add_step(12, "12-2", "m0009/18", "Laminated Anti-Beam Shield (E1-22 + D-3 + B1-27 + A2-17)", "D-3", "E1-22", "to_clip", "to_d3")
    add_step(12, "12-2", "m0009/18", "Laminated Anti-Beam Shield (E1-22 + D-3 + B1-27 + A2-17)", "B1-27", "D-3", "to_d3", "to_b27")
    add_step(12, "12-2", "m0009/18", "Laminated Anti-Beam Shield (E1-22 + D-3 + B1-27 + A2-17)", "A2-17", "D-3", "to_d3", "to_a17")

    # =========================================================================
    # 12 AUTHENTIC BANDAI RUNNERS (Cylindrical Ø3mm/Ø2mm stepped rails + rings!)
    # Place EVERY SINGLE ONE of the 178 PART_* meshes at its exact verified
    # `data/kits/hg/h192/runner_part_boxes.json` coordinate!
    # =========================================================================
    pboxes = json.loads((REPO_ROOT / "data/kits/hg/h192/runner_part_boxes.json").read_text(encoding="utf-8"))["runners"]
    cad_layouts = json.loads((REPO_ROOT / "data/kits/hg/h192/runner_cad_layouts.json").read_text(encoding="utf-8"))["runners"]

    def _seg(p0: list[float], p1: list[float], d: float = 3.5) -> dict[str, Any]:
        return {"p0": p0, "p1": p1, "diameter_mm": d}

    runner_defs: dict[str, dict[str, Any]] = {
        "A1": {
            "name": "Runner A1 (Steel Blue — Xiphias Rail Cannons & Collar)",
            "mat": "ps_steel_blue",
            "fw": 115.0, "fh": 170.0,
            "rails": [
                _seg([0.05, 0.04], [0.95, 0.04]), _seg([0.05, 0.04], [0.05, 0.96]),
                _seg([0.95, 0.04], [0.95, 0.41]), _seg([0.95, 0.41], [0.64, 0.41]),
                _seg([0.64, 0.41], [0.50, 0.50]), _seg([0.50, 0.04], [0.50, 0.96]),
                _seg([0.05, 0.96], [0.50, 0.96]),
                _seg([0.05, 0.22], [0.95, 0.22], 2.8), _seg([0.05, 0.41], [0.50, 0.41], 2.8),
                _seg([0.05, 0.72], [0.50, 0.72], 2.8), _seg([0.36, 0.50], [0.36, 0.96], 2.8),
                _seg([0.21, 0.04], [0.21, 0.41], 2.2), _seg([0.74, 0.04], [0.74, 0.41], 2.2),
            ],
            "rings": [{"center": [0.50, 0.51], "radius_mm": 9.5, "diameter_mm": 3.4}],
            "label": {"center": [0.46, 0.03], "size_mm": [38.0, 6.0]},
        },
        "A2": {
            "name": "Runner A2 (Crimson Red — Cockpit, Chin, Shield Fin, Shoulders)",
            "mat": "ps_crimson_red",
            "fw": 96.0, "fh": 110.0,
            "rails": [
                _seg([0.08, 0.08], [0.68, 0.08]), _seg([0.08, 0.08], [0.08, 0.78]),
                _seg([0.68, 0.08], [0.68, 0.52]), _seg([0.08, 0.52], [0.78, 0.52]),
                _seg([0.08, 0.78], [0.54, 0.78]), _seg([0.52, 0.52], [0.52, 0.86]),
                _seg([0.74, 0.52], [0.74, 0.92]), _seg([0.08, 0.28], [0.68, 0.28], 2.2),
                _seg([0.33, 0.52], [0.33, 0.78], 2.0), _seg([0.48, 0.28], [0.48, 0.52], 2.0),
                _seg([0.46, 0.86], [0.64, 0.86], 2.2),
            ],
            "rings": [{"center": [0.74, 0.78], "radius_mm": 11.5, "diameter_mm": 3.0}],
            "label": {"center": [0.38, 0.05], "size_mm": [44.0, 6.5]},
        },
        "B1": {
            "name": "Runner B1 (Freedom White — Head, Arms, Legs, Shield Frame)",
            "mat": "ps_freedom_white",
            "fw": 215.0, "fh": 135.0,
            "rails": [
                _seg([0.04, 0.04], [0.96, 0.04]), _seg([0.04, 0.04], [0.04, 0.84]),
                _seg([0.04, 0.84], [0.11, 0.94]), _seg([0.11, 0.94], [0.96, 0.94]),
                _seg([0.96, 0.04], [0.96, 0.94]),
                _seg([0.04, 0.46], [0.96, 0.46], 2.8), _seg([0.50, 0.04], [0.50, 0.94], 2.8),
                _seg([0.22, 0.04], [0.22, 0.94], 2.5), _seg([0.41, 0.04], [0.41, 0.94], 2.5),
                _seg([0.65, 0.04], [0.65, 0.94], 2.5), _seg([0.87, 0.04], [0.87, 0.94], 2.5),
                _seg([0.04, 0.16], [0.41, 0.16], 2.5), _seg([0.50, 0.74], [0.96, 0.74], 2.5),
                _seg([0.41, 0.34], [0.50, 0.46], 2.5), _seg([0.50, 0.46], [0.58, 0.60], 2.5),
                _seg([0.58, 0.60], [0.58, 0.94], 2.4), _seg([0.04, 0.82], [0.22, 0.82], 2.4),
                _seg([0.12, 0.46], [0.12, 0.82], 2.4), _seg([0.75, 0.04], [0.75, 0.46], 2.4),
            ],
            "rings": [{"center": [0.50, 0.46], "radius_mm": 9.5, "diameter_mm": 3.4}],
            "label": {"center": [0.48, 0.025], "size_mm": [44.0, 6.0]},
        },
        "B2": {
            "name": "Runner B2 (Freedom White — Left Arm/Leg & Balaena Cannon)",
            "mat": "ps_freedom_white",
            "fw": 148.0, "fh": 145.0,
            "rails": [
                _seg([0.16, 0.08], [0.95, 0.08]), _seg([0.05, 0.20], [0.16, 0.20]),
                _seg([0.16, 0.08], [0.16, 0.20]), _seg([0.05, 0.20], [0.05, 0.95]),
                _seg([0.05, 0.95], [0.38, 0.95]), _seg([0.38, 0.95], [0.62, 0.68]),
                _seg([0.62, 0.68], [0.95, 0.68]), _seg([0.95, 0.08], [0.95, 0.68]),
                _seg([0.51, 0.08], [0.51, 0.90], 2.8), _seg([0.05, 0.37], [0.51, 0.37], 2.5),
                _seg([0.05, 0.64], [0.51, 0.64], 2.5), _seg([0.05, 0.81], [0.51, 0.81], 2.5),
                _seg([0.81, 0.08], [0.81, 0.68], 2.5), _seg([0.34, 0.08], [0.34, 0.64], 2.2),
                _seg([0.51, 0.34], [0.81, 0.34], 2.2), _seg([0.16, 0.37], [0.16, 0.95], 2.2),
            ],
            "rings": [{"center": [0.51, 0.80], "radius_mm": 9.5, "diameter_mm": 3.4}],
            "label": {"center": [0.50, 0.045], "size_mm": [44.0, 6.0]},
        },
        "C": {
            "name": "Runner C (Cobalt Blue — Freedom Main Wings & Feet)",
            "mat": "ps_cobalt_blue",
            "fw": 210.0, "fh": 134.0,
            "rails": [
                _seg([0.04, 0.04], [0.96, 0.04]), _seg([0.04, 0.04], [0.04, 0.42]),
                _seg([0.04, 0.42], [0.15, 0.42]), _seg([0.15, 0.42], [0.15, 0.62]),
                _seg([0.15, 0.62], [0.24, 0.62]), _seg([0.24, 0.62], [0.24, 0.95]),
                _seg([0.24, 0.95], [0.96, 0.95]), _seg([0.96, 0.04], [0.96, 0.95]),
                _seg([0.48, 0.04], [0.48, 0.95], 2.8), _seg([0.24, 0.50], [0.96, 0.50], 2.8),
                _seg([0.24, 0.62], [0.48, 0.62], 2.2), _seg([0.24, 0.42], [0.48, 0.42], 2.2),
                _seg([0.15, 0.04], [0.15, 0.42], 2.2), _seg([0.85, 0.22], [0.96, 0.22], 2.2),
                _seg([0.85, 0.76], [0.96, 0.76], 2.2),
            ],
            "rings": [{"center": [0.48, 0.50], "radius_mm": 9.5, "diameter_mm": 3.2}],
            "label": {"center": [0.22, 0.76], "size_mm": [6.0, 28.0]},
        },
        "D": {
            "name": "Runner D (Midnight Navy — Wing Leading Edges, Chest, Shield Core)",
            "mat": "ps_freedom_navy",
            "fw": 210.0, "fh": 134.0,
            "rails": [
                _seg([0.06, 0.04], [0.96, 0.04]), _seg([0.06, 0.04], [0.06, 0.75]),
                _seg([0.06, 0.75], [0.12, 0.94]), _seg([0.12, 0.94], [0.96, 0.94]),
                _seg([0.96, 0.04], [0.96, 0.94]),
                _seg([0.46, 0.04], [0.46, 0.94], 2.8), _seg([0.06, 0.48], [0.96, 0.48], 2.8),
                _seg([0.20, 0.04], [0.20, 0.94], 2.4), _seg([0.20, 0.25], [0.46, 0.25], 2.4),
                _seg([0.20, 0.76], [0.46, 0.76], 2.4), _seg([0.64, 0.04], [0.64, 0.94], 2.4),
                _seg([0.50, 0.16], [0.50, 0.36], 2.0), _seg([0.50, 0.58], [0.50, 0.78], 2.0),
            ],
            "rings": [{"center": [0.46, 0.48], "radius_mm": 9.5, "diameter_mm": 3.2}],
            "label": {"center": [0.04, 0.46], "size_mm": [6.0, 28.0]},
        },
        "E1": {
            "name": "Runner E1 (Frame Grey — Inner Frame, Hands, Lupus Beam Rifle)",
            "mat": "ps_frame_grey",
            "fw": 124.0, "fh": 162.0,
            "rails": [
                _seg([0.09, 0.04], [0.94, 0.04]), _seg([0.09, 0.04], [0.09, 0.91]),
                _seg([0.09, 0.91], [0.94, 0.91]), _seg([0.94, 0.04], [0.94, 0.91]),
                _seg([0.52, 0.04], [0.52, 0.91], 3.0), _seg([0.09, 0.47], [0.94, 0.47], 3.0),
                _seg([0.09, 0.16], [0.94, 0.16], 2.5), _seg([0.09, 0.32], [0.94, 0.32], 2.5),
                _seg([0.09, 0.60], [0.52, 0.60], 2.5), _seg([0.09, 0.72], [0.52, 0.72], 2.5),
                _seg([0.09, 0.82], [0.52, 0.82], 2.5), _seg([0.70, 0.16], [0.70, 0.91], 2.5),
                _seg([0.30, 0.16], [0.30, 0.32], 2.2), _seg([0.35, 0.60], [0.35, 0.91], 2.2),
            ],
            "rings": [{"center": [0.52, 0.47], "radius_mm": 9.0, "diameter_mm": 3.4}],
            "label": {"center": [0.74, 0.90], "size_mm": [40.0, 7.5]},
        },
        "E2": {
            "name": "Runner E2 (Frame Grey — Left Arm/Leg Inner Frame)",
            "mat": "ps_frame_grey",
            "fw": 94.0, "fh": 106.0,
            "rails": [
                _seg([0.08, 0.04], [0.94, 0.04]), _seg([0.08, 0.04], [0.08, 0.89]),
                _seg([0.08, 0.89], [0.72, 0.89]), _seg([0.94, 0.04], [0.94, 0.58]),
                _seg([0.72, 0.58], [0.94, 0.58]), _seg([0.70, 0.04], [0.70, 0.89], 3.0),
                _seg([0.08, 0.33], [0.94, 0.33], 2.5), _seg([0.08, 0.58], [0.70, 0.58], 2.5),
                _seg([0.08, 0.74], [0.70, 0.74], 2.2),
                _seg([0.35, 0.04], [0.35, 0.33], 2.2), _seg([0.42, 0.58], [0.42, 0.89], 2.2),
                _seg([0.22, 0.58], [0.22, 0.89], 2.2),
            ],
            "rings": [{"center": [0.70, 0.58], "radius_mm": 8.5, "diameter_mm": 3.4}],
            "label": {"center": [0.38, 0.94], "size_mm": [40.0, 6.5]},
        },
        "F1": {
            "name": "Runner F1 (Clear Neon Yellow — Dual-Eye Camera Visor)",
            "mat": "clear_yellow",
            "fw": 46.0, "fh": 44.0,
            "rails": [
                _seg([0.08, 0.08], [0.92, 0.08]), _seg([0.08, 0.08], [0.08, 0.92]),
                _seg([0.08, 0.92], [0.92, 0.92]), _seg([0.92, 0.08], [0.92, 0.92]),
                _seg([0.08, 0.44], [0.92, 0.44], 2.0),
            ],
            "rings": [],
            "label": {"center": [0.50, 0.16], "size_mm": [36.0, 10.0]},
        },
        "F2": {
            "name": "Runner F2 (Antenna Yellow — Inner Vertical V-Fin)",
            "mat": "ps_yellow",
            "fw": 56.0, "fh": 32.0,
            "rails": [
                _seg([0.06, 0.08], [0.94, 0.08]), _seg([0.06, 0.08], [0.06, 0.92]),
                _seg([0.06, 0.92], [0.94, 0.92]), _seg([0.94, 0.08], [0.94, 0.92]),
                _seg([0.50, 0.55], [0.50, 0.92], 2.0),
            ],
            "rings": [],
            "label": {"center": [0.78, 0.12], "size_mm": [16.0, 5.5]},
        },
        "SB-13": {
            "name": "Runner SB-13 (Clear Beam Pink — Lacerta Beam Sabers)",
            "mat": "clear_pink",
            "fw": 112.0, "fh": 31.0,
            "rails": [
                _seg([0.05, 0.30], [0.94, 0.30], 2.4), _seg([0.05, 0.90], [0.94, 0.90], 2.4),
                _seg([0.05, 0.30], [0.05, 0.90], 2.4), _seg([0.94, 0.30], [0.94, 0.90], 2.4),
                _seg([0.05, 0.60], [0.15, 0.60], 1.8), _seg([0.82, 0.60], [0.94, 0.60], 1.8),
            ],
            "rings": [],
            "label": {"center": [0.49, 0.17], "size_mm": [60.0, 7.5]},
        },
        "PC-002": {
            "name": "Runner PC-002 (Bandai Standard Soft PE Polycaps)",
            "mat": "pe_polycap_grey",
            "fw": 62.0, "fh": 90.0,
            "rails": [
                _seg([0.13, 0.04], [0.47, 0.04], 2.6), _seg([0.47, 0.04], [0.47, 0.16], 2.6),
                _seg([0.13, 0.16], [0.92, 0.16], 2.6), _seg([0.13, 0.04], [0.13, 0.96], 2.6),
                _seg([0.92, 0.16], [0.92, 0.96], 2.6), _seg([0.13, 0.96], [0.92, 0.96], 2.6),
                _seg([0.13, 0.36], [0.92, 0.36], 2.2), _seg([0.13, 0.55], [0.92, 0.55], 2.2),
                _seg([0.13, 0.76], [0.92, 0.76], 2.2),
                _seg([0.27, 0.16], [0.27, 0.96], 1.8), _seg([0.42, 0.16], [0.42, 0.96], 1.8),
                _seg([0.58, 0.16], [0.58, 0.96], 1.8), _seg([0.75, 0.16], [0.75, 0.96], 1.8),
            ],
            "rings": [],
            "label": {"center": [0.60, 0.10], "size_mm": [18.0, 9.0]},
        },
    }

    # Assign exact verified runner_placement coordinates from runner_part_boxes.json!
    by_runner: dict[str, list[dict[str, Any]]] = {rid: [] for rid in runner_defs}
    code_use: dict[tuple[str, str], int] = {}
    for p in parts:
        rid = p["runner_id"]
        code = p["manual_part_code"]
        by_runner[rid].append(p)
        use_i = code_use.get((rid, code), 0)
        code_use[(rid, code)] = use_i + 1
        box = pboxes[rid][code][use_i]["box"]
        u = (box[0] + box[2] * 0.5) / 100.0
        v = (box[1] + box[3] * 0.5) / 100.0
        # Calibrated vertical registration matching exact trimmed Bandai manual CAD
        if rid == "B1":
            v = max(0.06, v - 0.015)
        elif rid == "C":
            if code == "C-10":
                v = max(0.10, v - 0.01)
            elif code == "C-7":
                v = min(0.86, v + 0.07)
            else:
                v = min(0.90, v + 0.04)
        elif rid == "D" and code not in ("D-3", "D-10", "D-14", "D-13"):
            v = min(0.90, v + 0.04)
        fw, fh = runner_defs[rid]["fw"], runner_defs[rid]["fh"]
        p["runner_placement"]["position_mm"] = [round((u - 0.5) * fw, 2), round((0.5 - v) * fh, 2), 0.0]

    # Spread 12 runners cleanly in a 4x3 floor grid at Frame 1 (well below assembled Gundam)
    runners_list = []
    r_order = list(runner_defs.keys())
    for idx, rid in enumerate(r_order):
        cfg = runner_defs[rid]
        row, col = divmod(idx, 4)
        ox = (col - 1.5) * 260.0
        oy = -220.0 - row * 230.0
        oz = -25.0
        runners_list.append({
            "runner_id": rid,
            "display_name": cfg["name"],
            "material_ref": cfg["mat"],
            "frame_size_mm": [cfg["fw"], cfg["fh"]],
            "origin_offset_mm": [ox, oy, oz],
            "outer_rail_diameter_mm": 3.0 if rid not in ("PC-002", "SB-13", "F1", "F2") else 2.4,
            "sub_rail_diameter_mm": 2.0 if rid not in ("PC-002", "SB-13", "F1", "F2") else 1.6,
            "color_zones": [],
            "custom_rails": cfg["rails"],
            "custom_rings": cfg["rings"],
            "label_plate": cfg["label"],
            "part_ids": [p["part_id"] for p in by_runner[rid]],
        })

    bp: dict[str, Any] = {
        "kit_meta": {
            "grade": "hg",
            "kit_id": "h192",
            "name": "HGCE #192 ZGMF-X10A Freedom Gundam Full Kit (1:1 Manual BOM)",
            "scale": "1/144",
            "canonical_height_m": 18.03,
            "dalong_url": "https://www.dalong.net/reviews/hg/h192/h192_p.htm",
            "sub_assembly": "full",
            "root_part_id": "C-4",
            "root_world_offset_mm": [0.0, 0.0, 106.5],
            "timeline_frames": 600,
            "clearance_profile": "digital",
            "expected_bbox_mm": {
                "width_mm": [70.0, 185.0],
                "depth_mm": [28.0, 110.0],
                "height_mm": [115.0, 165.0],
            },
            "fidelity_references": {
                "front_iso": {"source_rel_path": "review/h192_02.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "03_assembled_front_iso.png"},
                "rear_iso": {"source_rel_path": "review/h192_03.jpg", "crop_norm": [0.02, 0.02, 0.98, 0.98], "render_filename": "04_assembled_rear_iso.png"},
            },
        },
        "materials": {
            "ps_freedom_white": {"label": "Bandai PS Freedom White", "plastic_type": "PS", "hex": "#F0F2F5", "roughness": 0.28, "metallic": 0.0, "subsurface": 0.05},
            "ps_freedom_navy":  {"label": "Bandai PS Midnight Navy", "plastic_type": "PS", "hex": "#212B40", "roughness": 0.30, "metallic": 0.04, "subsurface": 0.03},
            "ps_steel_blue":    {"label": "Bandai PS Steel Blue",    "plastic_type": "PS", "hex": "#7885A3", "roughness": 0.30, "metallic": 0.04, "subsurface": 0.04},
            "ps_cobalt_blue":   {"label": "Bandai PS Cobalt Blue",   "plastic_type": "PS", "hex": "#2254B6", "roughness": 0.28, "metallic": 0.02, "subsurface": 0.04},
            "ps_crimson_red":   {"label": "Bandai PS Crimson Red",   "plastic_type": "PS", "hex": "#C9242B", "roughness": 0.28, "metallic": 0.0,  "subsurface": 0.05},
        },
        "runners": runners_list,
        "parts": parts,
        "assembly_steps": steps,
    }
    return bp


def main() -> None:
    bp = build_blueprint()
    out_path = REPO_ROOT / "data" / "kits" / "hg" / "h192" / "full.json"
    out_path.write_text(json.dumps(bp, ensure_ascii=False, indent=2), encoding="utf-8")
    by_r = {r["runner_id"]: len(r["part_ids"]) for r in bp["runners"]}
    print(f"Generated {out_path}")
    print(f"Total 1:1 parts: {len(bp['parts'])} | By runner: {by_r} | Total steps: {len(bp['assembly_steps'])}")


if __name__ == "__main__":
    main()
