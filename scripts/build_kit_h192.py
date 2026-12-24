"""Build HGCE #192 ZGMF-X10A Freedom Gundam [Revive] (`hg/h192`) in Blender 5.x."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.kit_builder_core import build_and_export_kit, complete_parts_from_manifest


def _build_arm_parts(side: str, major: int, f0: int) -> list[dict]:
    s = -1.0 if side == "R" else 1.0
    sub = "arm_r" if side == "R" else "arm_l"
    sh_bone = f"JNT_full_shoulder_{side.lower()}"
    el_bone = f"JNT_full_elbow_{side.lower()}"
    run_w = "B1" if side == "R" else "B2"
    sh_trim_code = "A1-4" if side == "R" else "A1-5"
    elbow_code = "E1-3" if side == "R" else "E1-4"
    hand_code = "E1-8" if side == "R" else "E1-9"
    return [
        # Shoulder armor (swept Freedom wingtip + red accent!)
        {
            "id": f"SH_CORE_{side}", "code": f"{run_w}-1", "runner": run_w,
            "name": f"Freedom Swept Shoulder Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": sh_bone,
            "pos": (s * 20.5, 0.0, 96.5), "hover": (s * 16, 0, 14),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (14.0, 13.5, 11.5), "taper_top": (0.86, 0.88)},
                # Swept outer wingtip flare
                {"kind": "box", "size": (7.5, 12.0, 5.2), "offset": (s * 7.5, 0.0, 4.2), "rot": (0, s * -22, 0), "taper_top": (0.65, 0.8)},
            ],
        },
        {
            "id": f"SH_TRIM_{side}", "code": sh_trim_code, "runner": "A1",
            "name": f"Shoulder Red Wingtip Accent ({side})",
            "mat": "ps_red", "sub": sub, "bone": sh_bone,
            "pos": (s * 28.2, 0.0, 102.2), "hover": (s * 10, 0, 10),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (6.2, 9.8, 2.2), "rot": (0, s * -22, 0), "taper_top": (0.7, 0.85)},
            ],
        },
        # Upper arm + elbow joint
        {
            "id": f"BICEP_{side}", "code": f"{run_w}-4", "runner": run_w,
            "name": f"Upper Arm Armor Sleeve ({side})",
            "mat": "ps_white", "sub": sub, "bone": sh_bone,
            "pos": (s * 20.2, 0.0, 84.5), "hover": (s * 14, 0, 0),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (8.2, 8.6, 13.5), "taper_bot": (0.9, 0.92)},
            ],
        },
        {
            "id": f"ELBOW_{side}", "code": elbow_code, "runner": "E1",
            "name": f"Double-Hinge Elbow Frame ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": el_bone,
            "pos": (s * 20.8, 0.0, 75.0), "hover": (s * 12, 0, -8),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (6.4, 7.6, 9.0)},
                {"kind": "cyl", "r": 3.2, "d": 7.4, "rot": (0, 90, 0)},
            ],
        },
        # Forearm armor + hand
        {
            "id": f"FOREARM_{side}", "code": f"{run_w}-7", "runner": run_w,
            "name": f"Forearm Armor Housing ({side})",
            "mat": "ps_white", "sub": sub, "bone": el_bone,
            "pos": (s * 21.2, 0.0, 62.5), "hover": (s * 14, 6, -8),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (8.8, 9.8, 18.0), "taper_bot": (0.86, 0.85)},
                {"kind": "box", "size": (2.2, 7.0, 12.0), "offset": (s * 4.5, 0.0, 0.5)},
            ],
        },
        {
            "id": f"HAND_{side}", "code": hand_code, "runner": "E1",
            "name": f"Manipulator Grip Hand ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": el_bone,
            "pos": (s * 21.4, 0.8, 51.0), "hover": (0, 0, -14),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (6.2, 7.2, 7.5), "taper_bot": (0.85, 0.9)},
                {"kind": "box", "size": (4.0, 3.0, 4.2), "offset": (0, 2.2, -1.5)},
            ],
        },
    ]


def _build_leg_parts(side: str, major: int, f0: int) -> list[dict]:
    s = -1.0 if side == "R" else 1.0
    sub = "leg_r" if side == "R" else "leg_l"
    hp_bone = f"JNT_full_hip_{side.lower()}"
    kn_bone = f"JNT_full_knee_{side.lower()}"
    an_bone = f"JNT_full_ankle_{side.lower()}"
    run_w = "B1" if side == "R" else "B2"
    thigh_code = "B1-12" if side == "R" else "B2-10"
    calf_code = "B1-16" if side == "R" else "B2-13"
    ankle_code = "B1-19" if side == "R" else "B2-15"
    knee_frm_code = "E1-12" if side == "R" else "E1-13"
    knee_cap_code = "A1-9" if side == "R" else "A1-10"
    foot_code = "A1-12" if side == "R" else "A1-13"
    return [
        # Thigh armor + inner frame
        {
            "id": f"THIGH_{side}", "code": thigh_code, "runner": run_w,
            "name": f"Sleek SEED Thigh Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": hp_bone,
            "pos": (s * 10.2, 0.0, 47.0), "hover": (s * 12, 8, 8),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (11.2, 13.0, 22.5), "taper_bot": (0.84, 0.82)},
            ],
        },
        # Double-hinge knee frame + sharp dark-navy knee cap
        {
            "id": f"KNEE_FRM_{side}", "code": knee_frm_code, "runner": "E1",
            "name": f"Double-Hinge Knee Frame ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": kn_bone,
            "pos": (s * 10.6, 0.0, 35.0), "hover": (s * 10, 0, 0),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (7.5, 9.5, 11.0)},
                {"kind": "cyl", "r": 3.8, "d": 8.6, "rot": (0, 90, 0)},
            ],
        },
        {
            "id": f"KNEE_CAP_{side}", "code": knee_cap_code, "runner": "A1",
            "name": f"Angular Navy Knee Armor ({side})",
            "mat": "ps_navy", "sub": sub, "bone": kn_bone,
            "pos": (s * 10.6, 6.2, 35.5), "hover": (0, 14, 4),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (8.6, 4.8, 10.5), "taper_top": (0.75, 0.7), "shear_y_top": 1.6},
            ],
        },
        # Lower leg / calf flared armor + rear booster
        {
            "id": f"CALF_{side}", "code": calf_code, "runner": run_w,
            "name": f"Streamlined Shin & Calf Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": kn_bone,
            "pos": (s * 11.0, -0.5, 20.5), "hover": (s * 12, -10, -4),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (11.6, 14.5, 24.5), "taper_top": (0.86, 0.90), "taper_bot": (0.94, 0.96)},
                {"kind": "box", "size": (6.8, 5.2, 16.0), "offset": (0, -7.2, 2.0), "taper_bot": (0.75, 0.65)},
            ],
        },
        # Ankle guard + cobalt-blue Freedom pointed foot
        {
            "id": f"ANKLE_GRD_{side}", "code": ankle_code, "runner": run_w,
            "name": f"Ankle Armor Collar ({side})",
            "mat": "ps_white", "sub": sub, "bone": an_bone,
            "pos": (s * 11.0, 1.0, 9.2), "hover": (0, 10, 6),
            "step": f"STEP {major}-4", "f_start": f0 + 30, "f_end": f0 + 40,
            "prims": [
                {"kind": "box", "size": (10.5, 11.8, 6.2), "taper_top": (0.86, 0.85)},
            ],
        },
        {
            "id": f"FOOT_{side}", "code": foot_code, "runner": "A1",
            "name": f"Cobalt Blue Pointed Foot ({side})",
            "mat": "ps_blue", "sub": sub, "bone": an_bone,
            "pos": (s * 11.0, 4.2, 3.2), "hover": (0, 0, -14),
            "step": f"STEP {major}-4", "f_start": f0 + 30, "f_end": f0 + 40,
            "prims": [
                {"kind": "box", "size": (10.2, 21.5, 5.6), "taper_top": (0.78, 0.82), "shear_y_top": -2.2},
                {"kind": "box", "size": (7.8, 7.0, 3.2), "offset": (0, 9.0, -0.8), "taper_top": (0.55, 0.6)},
            ],
        },
    ]


def _build_wing_binder_parts() -> list[dict]:
    """Freedom's signature 10-wing Hi-MAT binders + twin M100 Balaena Plasma Cannons."""
    parts = []
    for side in ("R", "L"):
        s = -1.0 if side == "R" else 1.0
        # Outer swept dark-navy main wing blade (massive dramatic outward sweep!)
        parts.append({
            "id": f"WING_OUTER_{side}", "code": "C-2" if side == "R" else "C-3", "runner": "C",
            "name": f"Hi-MAT Main Outer Wing Binder ({side})",
            "mat": "ps_navy", "sub": "body", "bone": "JNT_full_waist",
            "pos": (s * 14.0, -13.5, 98.0), "rot": (-12, s * -28, s * -8),
            "hover": (s * 24, -22, 16),
            "step": "STEP 1-4", "f_start": 94, "f_end": 106,
            "prims": [
                {"kind": "wing", "len": 98.0, "rc": 19.0, "tc": 5.0, "th": 3.8, "sweep": -16.0, "rot": (180, 0, 0)},
                {"kind": "wing", "len": 28.0, "rc": 14.0, "tc": 5.0, "th": 4.0, "sweep": -4.0},
            ],
        })
        # Inner bright cobalt-blue wing feathers (2 fanned blades per side!)
        parts.append({
            "id": f"WING_BLUE_A_{side}", "code": "D-2" if side == "R" else "D-3", "runner": "D",
            "name": f"Cobalt Blue Inner Wing Feather A ({side})",
            "mat": "ps_blue", "sub": "body", "bone": "JNT_full_waist",
            "pos": (s * 14.0, -14.8, 95.0), "rot": (-10, s * -38, s * -6),
            "hover": (s * 22, -26, 8),
            "step": "STEP 1-4", "f_start": 94, "f_end": 106,
            "prims": [
                {"kind": "wing", "len": 86.0, "rc": 16.0, "tc": 4.4, "th": 2.8, "sweep": -12.0, "rot": (180, 0, 0)},
            ],
        })
        parts.append({
            "id": f"WING_BLUE_B_{side}", "code": "D-4" if side == "R" else "D-5", "runner": "D",
            "name": f"Cobalt Blue Inner Wing Feather B ({side})",
            "mat": "ps_blue", "sub": "body", "bone": "JNT_full_waist",
            "pos": (s * 13.0, -16.0, 93.0), "rot": (-8, s * -18, s * -4),
            "hover": (s * 18, -28, 4),
            "step": "STEP 1-4", "f_start": 94, "f_end": 106,
            "prims": [
                {"kind": "wing", "len": 72.0, "rc": 13.5, "tc": 3.8, "th": 2.4, "sweep": -8.0, "rot": (180, 0, 0)},
            ],
        })
        # M100 Balaena white plasma beam cannon nestled inside wing binder
        parts.append({
            "id": f"BALAENA_{side}", "code": "B1-22" if side == "R" else "B1-23", "runner": "B1",
            "name": f"M100 Balaena Plasma Beam Cannon ({side})",
            "mat": "ps_white", "sub": "body", "bone": "JNT_full_waist",
            "pos": (s * 15.0, -12.5, 96.0), "rot": (-10, s * -24, 0),
            "hover": (s * 20, -20, 14),
            "step": "STEP 1-4", "f_start": 94, "f_end": 106,
            "prims": [
                {"kind": "box", "size": (5.0, 7.5, 62.0), "offset": (0, 0, -26.0), "taper_bot": (0.7, 0.72)},
                {"kind": "box", "size": (6.2, 8.8, 12.0), "offset": (0, 0, 6.0)},
            ],
        })
    return parts


def main() -> None:
    parts: list[dict] = [
        # STEP 1: Body + Backpack + Hi-MAT Wing Binders
        {
            "id": "CHEST_NAVY", "code": "A1-1", "runner": "A1",
            "name": "Freedom Navy Upper Chest Armor",
            "mat": "ps_navy", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 0.5, 90.0), "hover": (0, 18, 10),
            "step": "STEP 1-1", "f_start": 60, "f_end": 70,
            "prims": [
                {"kind": "box", "size": (27.0, 17.5, 16.0), "taper_bot": (0.82, 0.85)},
                {"kind": "box", "size": (8.5, 4.5, 11.0), "offset": (0, 9.2, 1.0), "taper_bot": (0.72, 0.7)},
            ],
        },
        {
            "id": "CHEST_VENTS", "code": "E1-1", "runner": "E1",
            "name": "Twin Slotted Chest Intake Vents",
            "mat": "ps_dark_grey", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 9.2, 91.0), "hover": (0, 18, 4),
            "step": "STEP 1-1", "f_start": 60, "f_end": 70,
            "prims": [
                {"kind": "box", "size": (6.8, 3.0, 5.2), "offset": (-8.2, 0, 0)},
                {"kind": "box", "size": (6.8, 3.0, 5.2), "offset": (8.2, 0, 0)},
            ],
        },
        {
            "id": "CHEST_RED_TRIM", "code": "A1-3", "runner": "A1",
            "name": "Red Cockpit Hatch & Collar Trim",
            "mat": "ps_red", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 8.6, 94.5), "hover": (0, 16, 12),
            "step": "STEP 1-2", "f_start": 70, "f_end": 82,
            "prims": [
                {"kind": "box", "size": (10.5, 5.2, 3.2), "offset": (0, 0.8, 0)},
                {"kind": "box", "size": (12.0, 11.0, 3.6), "offset": (0, -7.2, 4.2), "taper_top": (0.85, 0.85)},
            ],
        },
        {
            "id": "ABDOMEN_BLUE", "code": "D-1", "runner": "D",
            "name": "Cobalt Blue Lower Torso & Flanks",
            "mat": "ps_blue", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 0.0, 77.0), "hover": (0, 0, -16),
            "step": "STEP 1-2", "f_start": 70, "f_end": 82,
            "prims": [
                {"kind": "box", "size": (19.5, 14.2, 13.5), "taper_bot": (0.82, 0.84)},
                {"kind": "box", "size": (9.5, 15.2, 12.0), "offset": (0, 0.5, 0.5)},
            ],
        },
        {
            "id": "BACKPACK_CORE", "code": "C-1", "runner": "C",
            "name": "Wing Binder Thruster Backpack",
            "mat": "ps_navy", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, -11.5, 92.0), "hover": (0, -24, 6),
            "step": "STEP 1-3", "f_start": 82, "f_end": 94,
            "prims": [
                {"kind": "box", "size": (22.0, 9.5, 16.5), "taper_bot": (0.84, 0.85)},
                {"kind": "cyl", "r": 3.0, "d": 5.5, "offset": (-5.5, -4.5, -7.0), "rot": (22, 0, 0), "r2": 1.8},
                {"kind": "cyl", "r": 3.0, "d": 5.5, "offset": (5.5, -4.5, -7.0), "rot": (22, 0, 0), "r2": 1.8},
            ],
        },
        *_build_wing_binder_parts(),

        # STEP 2: Head (Dual V-Fin: wide white + vertical yellow!)
        {
            "id": "HEAD_CORE", "code": "B1-2", "runner": "B1",
            "name": "Freedom Sculpted Helmet & Faceplate",
            "mat": "ps_white", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 0.5, 108.0), "hover": (0, 0, 18),
            "step": "STEP 2-1", "f_start": 108, "f_end": 122,
            "prims": [
                {"kind": "box", "size": (12.2, 14.5, 13.5), "taper_top": (0.86, 0.88), "taper_bot": (0.82, 0.85)},
                {"kind": "box", "size": (3.2, 14.0, 4.2), "offset": (0, -0.5, 7.6)},
            ],
        },
        {
            "id": "HEAD_EYES", "code": "F1-1", "runner": "F1",
            "name": "Dual-Eye Sensor Visor",
            "mat": "clear_yellow", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 7.2, 107.8), "hover": (0, 14, 0),
            "step": "STEP 2-1", "f_start": 108, "f_end": 122,
            "prims": [
                {"kind": "box", "size": (8.6, 2.2, 2.4)},
            ],
        },
        {
            "id": "HEAD_VFIN_W", "code": "B1-3", "runner": "B1",
            "name": "Wide Swept White Main V-Fin",
            "mat": "ps_white", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 8.2, 112.2), "hover": (0, 16, 12),
            "step": "STEP 2-2", "f_start": 122, "f_end": 136,
            "prims": [
                {"kind": "box", "size": (19.0, 1.4, 2.2), "offset": (-8.4, -1.2, 4.2), "rot": (0, 26, 12), "taper_top": (0.55, 0.8)},
                {"kind": "box", "size": (19.0, 1.4, 2.2), "offset": (8.4, -1.2, 4.2), "rot": (0, -26, -12), "taper_top": (0.55, 0.8)},
            ],
        },
        {
            "id": "HEAD_VFIN_Y", "code": "A1-6", "runner": "A1",
            "name": "Golden-Yellow Vertical Inner V-Fin & Red Crest",
            "mat": "ps_yellow", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 8.4, 116.0), "hover": (0, 14, 14),
            "step": "STEP 2-2", "f_start": 122, "f_end": 136,
            "prims": [
                {"kind": "box", "size": (1.8, 1.3, 12.5), "offset": (-3.0, -0.5, 3.8), "rot": (0, -14, 0), "taper_top": (0.45, 0.8)},
                {"kind": "box", "size": (1.8, 1.3, 12.5), "offset": (3.0, -0.5, 3.8), "rot": (0, 14, 0), "taper_top": (0.45, 0.8)},
            ],
        },
        {
            "id": "HEAD_CREST_R", "code": "A1-7", "runner": "A1",
            "name": "Red Forehead Sensor & Chin Guard",
            "mat": "ps_red", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 8.6, 112.5), "hover": (0, 12, 8),
            "step": "STEP 2-2", "f_start": 122, "f_end": 136,
            "prims": [
                {"kind": "box", "size": (2.8, 2.4, 3.6)},
                {"kind": "box", "size": (3.2, 2.2, 2.4), "offset": (0, -0.4, -9.5)},
            ],
        },

        # STEP 3 & 4: Right & Left Arms
        *_build_arm_parts("R", 3, 140),
        *_build_arm_parts("L", 4, 180),

        # STEP 6 & 7: Right & Left Legs
        *_build_leg_parts("R", 6, 240),
        *_build_leg_parts("L", 7, 290),

        # STEP 8: Waist & Twin MMI-M15 Xiphias Folding Railguns!
        {
            "id": "WAIST_CORE", "code": "E1-16", "runner": "E1",
            "name": "Pelvis Frame & Hip Axle",
            "mat": "ps_dark_grey", "sub": "waist", "bone": "JNT_full_root",
            "pos": (0.0, 0.0, 62.0), "hover": (0, 0, -16),
            "step": "STEP 8-1", "f_start": 345, "f_end": 360,
            "prims": [
                {"kind": "box", "size": (18.0, 12.5, 11.5)},
                {"kind": "cyl", "r": 2.6, "d": 23.0, "rot": (0, 90, 0), "offset": (0, 0, -3.0)},
            ],
        },
        {
            "id": "WAIST_CROTCH", "code": "B1-25", "runner": "B1",
            "name": "Front Center Armor & Rear Skirt",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_root",
            "pos": (0.0, 0.5, 62.5), "hover": (0, 16, 4),
            "step": "STEP 8-1", "f_start": 345, "f_end": 360,
            "prims": [
                {"kind": "box", "size": (6.8, 5.5, 14.5), "offset": (0, 6.2, -1.0), "taper_bot": (0.72, 0.78)},
                {"kind": "box", "size": (21.5, 3.8, 16.5), "offset": (0, -7.8, -3.5), "rot": (-12, 0, 0), "taper_bot": (1.1, 0.9)},
            ],
        },
        {
            "id": "WAIST_RED_V", "code": "A1-14", "runner": "A1",
            "name": "Red Waist Center Accent",
            "mat": "ps_red", "sub": "waist", "bone": "JNT_full_root",
            "pos": (0.0, 8.6, 66.0), "hover": (0, 14, 6),
            "step": "STEP 8-1", "f_start": 345, "f_end": 360,
            "prims": [
                {"kind": "box", "size": (6.2, 3.2, 4.6)},
            ],
        },
        {
            "id": "SKIRT_F_R", "code": "B1-26", "runner": "B1",
            "name": "Front Angular Skirt Armor (R)",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_skirt_f_r",
            "pos": (-7.8, 8.2, 58.5), "hover": (-8, 16, 0),
            "step": "STEP 8-2", "f_start": 360, "f_end": 376,
            "prims": [
                {"kind": "box", "size": (9.2, 2.8, 15.5), "rot": (12, 0, 6), "taper_bot": (0.82, 0.85)},
            ],
        },
        {
            "id": "SKIRT_F_L", "code": "B2-16", "runner": "B2",
            "name": "Front Angular Skirt Armor (L)",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_skirt_f_l",
            "pos": (7.8, 8.2, 58.5), "hover": (8, 16, 0),
            "step": "STEP 8-2", "f_start": 360, "f_end": 376,
            "prims": [
                {"kind": "box", "size": (9.2, 2.8, 15.5), "rot": (12, 0, -6), "taper_bot": (0.82, 0.85)},
            ],
        },
        {
            "id": "RAILGUN_R", "code": "E1-20", "runner": "E1",
            "name": "MMI-M15 Xiphias Folding Railgun (R)",
            "mat": "ps_light_grey", "sub": "waist", "bone": "JNT_full_root",
            "pos": (-16.2, -1.0, 50.0), "rot": (0, -8, 0), "hover": (-24, 0, 0),
            "step": "STEP 8-3", "f_start": 376, "f_end": 395,
            "prims": [
                {"kind": "box", "size": (4.2, 7.6, 44.0), "taper_bot": (0.78, 0.82)},
                {"kind": "box", "size": (5.2, 8.8, 8.5), "offset": (0, 0.5, 16.0)},
            ],
        },
        {
            "id": "RAILGUN_L", "code": "E1-21", "runner": "E1",
            "name": "MMI-M15 Xiphias Folding Railgun (L)",
            "mat": "ps_light_grey", "sub": "waist", "bone": "JNT_full_root",
            "pos": (16.2, -1.0, 50.0), "rot": (0, 8, 0), "hover": (24, 0, 0),
            "step": "STEP 8-3", "f_start": 376, "f_end": 395,
            "prims": [
                {"kind": "box", "size": (4.2, 7.6, 44.0), "taper_bot": (0.78, 0.82)},
                {"kind": "box", "size": (5.2, 8.8, 8.5), "offset": (0, 0.5, 16.0)},
            ],
        },

        # STEP 10: Weapons (MA-M20 Lupus Beam Rifle & Laminated Anti-Beam Shield!)
        {
            "id": "RIFLE_BODY", "code": "B1-30", "runner": "B1",
            "name": "MA-M20 Lupus Beam Rifle White Shroud",
            "mat": "ps_white", "sub": "rifle", "bone": "JNT_full_elbow_r",
            "pos": (-22.0, 17.5, 48.5), "rot": (-14, 0, 0), "hover": (-18, 22, 0),
            "step": "STEP 10-1", "f_start": 450, "f_end": 472,
            "prims": [
                {"kind": "box", "size": (5.2, 34.0, 9.2), "taper_top": (0.85, 0.92)},
                {"kind": "box", "size": (3.8, 12.0, 6.0), "offset": (0, 22.0, 0.5)},
            ],
        },
        {
            "id": "RIFLE_BLUE", "code": "D-8", "runner": "D",
            "name": "Lupus Beam Rifle Blue Top Rail & Barrel",
            "mat": "ps_blue", "sub": "rifle", "bone": "JNT_full_elbow_r",
            "pos": (-22.0, 19.5, 52.8), "rot": (-14, 0, 0), "hover": (0, 14, 14),
            "step": "STEP 10-1", "f_start": 450, "f_end": 472,
            "prims": [
                {"kind": "box", "size": (4.0, 28.0, 2.8)},
                {"kind": "cyl", "r": 1.6, "d": 18.0, "offset": (0, 26.0, -3.5), "rot": (90, 0, 0)},
            ],
        },
        {
            "id": "SHIELD_WHITE", "code": "B2-18", "runner": "B2",
            "name": "Laminated Anti-Beam Shield White Frame",
            "mat": "ps_white", "sub": "shield", "bone": "JNT_full_elbow_l",
            "pos": (29.5, 2.0, 56.0), "rot": (0, 0, -8), "hover": (26, 0, 0),
            "step": "STEP 10-2", "f_start": 476, "f_end": 500,
            "prims": [
                {"kind": "box", "size": (4.0, 21.0, 56.0), "taper_bot": (0.8, 0.55), "taper_top": (0.9, 0.72)},
            ],
        },
        {
            "id": "SHIELD_RED", "code": "A1-16", "runner": "A1",
            "name": "Anti-Beam Shield Red Center Armor",
            "mat": "ps_red", "sub": "shield", "bone": "JNT_full_elbow_l",
            "pos": (32.0, 2.0, 54.0), "rot": (0, 0, -8), "hover": (18, 0, 6),
            "step": "STEP 10-2", "f_start": 476, "f_end": 500,
            "prims": [
                {"kind": "box", "size": (2.6, 13.0, 38.0), "taper_bot": (0.7, 0.45), "taper_top": (0.85, 0.75)},
            ],
        },
    ]

    beats = [
        {"major": 1, "badge": "STEP 1-1", "caption": "A1-1 + E1-1 | Freedom Navy Chest & Twin Vents", "f_start": 60, "f_end": 70, "subs": ["body"], "azim": -28, "elev": 14},
        {"major": 1, "badge": "STEP 1-2", "caption": "A1-3 + D-1 | Red Collar Trim & Cobalt Blue Abdomen", "f_start": 70, "f_end": 82, "subs": ["body"], "azim": -26, "elev": 16},
        {"major": 1, "badge": "STEP 1-3", "caption": "C-1 | Mount Wing Binder Thruster Backpack", "f_start": 82, "f_end": 94, "subs": ["body"], "azim": 148, "elev": 18},
        {"major": 1, "badge": "STEP 1-4", "caption": "C-2 + D-2/4 + B1-22 | Assemble 10-Wing Hi-MAT Binders & Balaena Cannons", "f_start": 94, "f_end": 106, "subs": ["body"], "azim": 152, "elev": 16, "dist": 2.35},
        {"major": 2, "badge": "STEP 2-1", "caption": "B1-2 + F1-1 | Freedom Head Core & Dual-Eye Visor", "f_start": 108, "f_end": 122, "subs": ["head"], "azim": -36, "elev": 14},
        {"major": 2, "badge": "STEP 2-2", "caption": "B1-3 + A1-6 + A1-5 | Dual V-Fin (White + Yellow) & Red Crest", "f_start": 122, "f_end": 136, "subs": ["head"], "azim": -30, "elev": 16},
        {"major": 3, "badge": "STEP 3-1", "caption": "B1-1 + A1-4 | Right Swept Shoulder Armor & Red Wingtip", "f_start": 140, "f_end": 150, "subs": ["arm_r"], "azim": -38, "elev": 18},
        {"major": 3, "badge": "STEP 3-2", "caption": "B1-4 + E1-3 | Right Upper Arm & Double-Hinge Elbow", "f_start": 150, "f_end": 160, "subs": ["arm_r"], "azim": -45, "elev": 14},
        {"major": 3, "badge": "STEP 3-3", "caption": "B1-7 + E1-8 | Right Forearm Housing & Manipulator Hand", "f_start": 160, "f_end": 170, "subs": ["arm_r"], "azim": -32, "elev": 12},
        {"major": 4, "badge": "STEP 4-1", "caption": "B2-1 + A1-4 | Left Swept Shoulder Armor & Red Wingtip", "f_start": 180, "f_end": 190, "subs": ["arm_l"], "azim": 38, "elev": 18},
        {"major": 4, "badge": "STEP 4-2", "caption": "B2-4 + E1-3 | Left Upper Arm & Double-Hinge Elbow", "f_start": 190, "f_end": 200, "subs": ["arm_l"], "azim": 45, "elev": 14},
        {"major": 4, "badge": "STEP 4-3", "caption": "B2-7 + E1-8 | Left Forearm Housing & Manipulator Hand", "f_start": 200, "f_end": 210, "subs": ["arm_l"], "azim": 32, "elev": 12},
        {"major": 5, "badge": "STEP 5-1", "caption": "Combine [1] Body + [2] Head + [3/4] Arms", "f_start": 216, "f_end": 230, "subs": ["body", "head", "arm_r", "arm_l"], "azim": -24, "elev": 14, "dist": 2.2},
        {"major": 6, "badge": "STEP 6-1", "caption": "B1-12 | Right SEED Thigh Armor", "f_start": 240, "f_end": 250, "subs": ["leg_r"], "azim": -35, "elev": 16},
        {"major": 6, "badge": "STEP 6-2", "caption": "E1-12 + A1-9 | Right Double-Hinge Knee & Navy Knee Cap", "f_start": 250, "f_end": 260, "subs": ["leg_r"], "azim": -42, "elev": 14},
        {"major": 6, "badge": "STEP 6-3", "caption": "B1-16 | Right Streamlined Shin & Rear Thruster Calf", "f_start": 260, "f_end": 270, "subs": ["leg_r"], "azim": -40, "elev": 12},
        {"major": 6, "badge": "STEP 6-4", "caption": "B1-19 + A1-12 | Right Ankle Guard & Cobalt Blue Foot", "f_start": 270, "f_end": 280, "subs": ["leg_r"], "azim": -34, "elev": 22},
        {"major": 7, "badge": "STEP 7-1", "caption": "B2-12 | Left SEED Thigh Armor", "f_start": 290, "f_end": 300, "subs": ["leg_l"], "azim": 35, "elev": 16},
        {"major": 7, "badge": "STEP 7-2", "caption": "E1-12 + A1-9 | Left Double-Hinge Knee & Navy Knee Cap", "f_start": 300, "f_end": 310, "subs": ["leg_l"], "azim": 42, "elev": 14},
        {"major": 7, "badge": "STEP 7-3", "caption": "B2-16 | Left Streamlined Shin & Rear Thruster Calf", "f_start": 310, "f_end": 320, "subs": ["leg_l"], "azim": 40, "elev": 12},
        {"major": 7, "badge": "STEP 7-4", "caption": "B2-19 + A1-12 | Left Ankle Guard & Cobalt Blue Foot", "f_start": 320, "f_end": 330, "subs": ["leg_l"], "azim": 34, "elev": 22},
        {"major": 8, "badge": "STEP 8-1", "caption": "E1-16 + B1-25 + A1-14 | Waist Core, Center Block & Rear Skirt", "f_start": 345, "f_end": 360, "subs": ["waist"], "azim": -32, "elev": 18},
        {"major": 8, "badge": "STEP 8-2", "caption": "B1-26 + B2-26 | Front Angular Skirt Armor (R/L)", "f_start": 360, "f_end": 376, "subs": ["waist"], "azim": -26, "elev": 16},
        {"major": 8, "badge": "STEP 8-3", "caption": "E1-20/21 | Mount Twin MMI-M15 Xiphias Folding Railguns", "f_start": 376, "f_end": 395, "subs": ["waist"], "azim": -40, "elev": 18},
        {"major": 9, "badge": "STEP 9-1", "caption": "Combine [5] Upper Body + [6/7] Legs + [8] Waist", "f_start": 405, "f_end": 430, "subs": ["body", "head", "arm_r", "arm_l", "leg_r", "leg_l", "waist"], "azim": -24, "elev": 12, "dist": 2.15},
        {"major": 10, "badge": "STEP 10-1", "caption": "B1-30 + D-8 | Assemble MA-M20 Lupus Beam Rifle", "f_start": 450, "f_end": 472, "subs": ["rifle"], "azim": -64, "elev": 14},
        {"major": 10, "badge": "STEP 10-2", "caption": "B2-30 + A1-16 | Assemble Laminated Anti-Beam Shield", "f_start": 476, "f_end": 500, "subs": ["shield"], "azim": 64, "elev": 14},
        {"major": 10, "badge": "STEP 10-3", "caption": "Equip Lupus Beam Rifle & Anti-Beam Shield (Full Freedom)", "f_start": 505, "f_end": 540, "subs": ["body", "head", "arm_r", "arm_l", "leg_r", "leg_l", "waist", "rifle", "shield"], "azim": -26, "elev": 12, "dist": 2.15},
    ]

    kit_cfg = {
        "grade": "hg",
        "kit_id": "h192",
        "name_ko": "ZGMF-X10A 프리덤 건담 [리바이브]",
        "name_en": "ZGMF-X10A Freedom Gundam [Revive]",
        "subtitle_ko": "HGCE #192 · 1/144 · 169개 1:1 부품 · 12개 런너 · 14관절",
        "subtitle_en": "HGCE #192 · 1/144 · 169 1:1 Parts · 12 Runners · 14-Joint Rig",
        "dalong_url": "https://www.dalong.net/reviews/hg/h192/h192_p.htm",
        "materials": {
            "ps_white": {"label": "Bandai PS Freedom White", "hex": "#F1F2EE", "roughness": 0.28, "metallic": 0.02},
            "ps_navy": {"label": "Bandai PS Midnight Navy", "hex": "#1B2540", "roughness": 0.30, "metallic": 0.06},
            "ps_blue": {"label": "Bandai PS Cobalt Blue", "hex": "#1E56C5", "roughness": 0.28, "metallic": 0.04},
            "ps_red": {"label": "Bandai PS Crimson Red", "hex": "#D42630", "roughness": 0.28, "metallic": 0.04},
            "ps_yellow": {"label": "Bandai PS Antenna Yellow", "hex": "#F0BE28", "roughness": 0.28, "metallic": 0.04},
            "ps_dark_grey": {"label": "Bandai PS Joint Dark Grey", "hex": "#3B3F48", "roughness": 0.42, "metallic": 0.08},
            "ps_light_grey": {"label": "Bandai PS Railgun Blue-Grey", "hex": "#7D8596", "roughness": 0.36, "metallic": 0.06},
            "clear_yellow": {"label": "Bandai Clear Eye Yellow", "hex": "#F7E030", "roughness": 0.14, "metallic": 0.0, "emission": 1.6},
            "clear_pink": {"label": "Bandai Clear Beam Saber Pink", "hex": "#FF4FA3", "roughness": 0.16, "metallic": 0.0, "emission": 1.2},
            "pe_polycap": {"label": "Bandai PE Polycap Soft Grey", "hex": "#5C6066", "roughness": 0.56, "metallic": 0.0},
        },
        "runners": [
            {"id": "A1", "mat": "ps_red", "fw": 165, "fh": 150},
            {"id": "A2", "mat": "ps_yellow", "fw": 110, "fh": 100},
            {"id": "B1", "mat": "ps_white", "fw": 210, "fh": 165},
            {"id": "B2", "mat": "ps_white", "fw": 175, "fh": 145},
            {"id": "C", "mat": "ps_navy", "fw": 175, "fh": 140},
            {"id": "D", "mat": "ps_blue", "fw": 175, "fh": 140},
            {"id": "E1", "mat": "ps_dark_grey", "fw": 200, "fh": 165},
            {"id": "E2", "mat": "ps_dark_grey", "fw": 140, "fh": 125},
            {"id": "F1", "mat": "clear_yellow", "fw": 70, "fh": 60},
            {"id": "F2", "mat": "clear_yellow", "fw": 70, "fh": 60},
            {"id": "SB-13", "mat": "clear_pink", "fw": 150, "fh": 60},
            {"id": "PC-002", "mat": "pe_polycap", "fw": 120, "fh": 165},
        ],
        "color_zones": [
            {"key": "MAT_ps_white", "short": "w", "ko": "화이트 장갑", "en": "White Armor", "def": "#F1F2EE"},
            {"key": "MAT_ps_navy", "short": "n", "ko": "네이비 흉부·윙", "en": "Navy Chest/Wings", "def": "#1B2540"},
            {"key": "MAT_ps_blue", "short": "b", "ko": "코발트 블루", "en": "Cobalt Blue", "def": "#1E56C5"},
            {"key": "MAT_ps_red", "short": "r", "ko": "레드 포인트", "en": "Red Accents", "def": "#D42630"},
            {"key": "MAT_ps_dark_grey", "short": "g", "ko": "프레임·관절", "en": "Inner Frame", "def": "#3B3F48"},
            {"key": "MAT_ps_light_grey", "short": "l", "ko": "레일건 그레이", "en": "Xiphias Railguns", "def": "#7D8596"},
        ],
        "paint_presets": [
            {"id": "original", "ko": "오리지널 프리덤", "en": "Original Freedom", "c": {"w": "#F1F2EE", "n": "#1B2540", "b": "#1E56C5", "r": "#D42630", "g": "#3B3F48", "l": "#7D8596"}, "rough": 0.28, "metal": 0.05},
            {"id": "strike_freedom", "ko": "스트라이크 골드", "en": "Strike Gold Frame", "c": {"w": "#F4F5F2", "n": "#151E36", "b": "#1C53C0", "r": "#D82A34", "g": "#D4A637", "l": "#4A5878"}, "rough": 0.22, "metal": 0.28},
            {"id": "deactive", "ko": "디액티브 모드", "en": "Deactive Mode", "c": {"w": "#B8BEC6", "n": "#494E58", "b": "#69707D", "r": "#5B606A", "g": "#363940", "l": "#8A909B"}, "rough": 0.56, "metal": 0.04},
            {"id": "zaft_red", "ko": "자프트 레드", "en": "ZAFT Crimson", "c": {"w": "#D85358", "n": "#3D151D", "b": "#8A1D26", "r": "#E8B931", "g": "#2E3138", "l": "#58424A"}, "rough": 0.26, "metal": 0.14},
            {"id": "dark_freedom", "ko": "다크 프리덤", "en": "Midnight Stealth", "c": {"w": "#262B36", "n": "#11141C", "b": "#204088", "r": "#E03040", "g": "#4A5060", "l": "#343A48"}, "rough": 0.34, "metal": 0.18},
            {"id": "ecopla", "ko": "에코프라 네온", "en": "Ecopla Neon", "c": {"w": "#181A1F", "n": "#101216", "b": "#00D8EE", "r": "#FF2E63", "g": "#2A2F3A", "l": "#1F242E"}, "rough": 0.24, "metal": 0.22},
        ],
        "parts": complete_parts_from_manifest(
            "hg",
            "h192",
            parts,
            runner_default_mat={
                "A1": "ps_red", "A2": "ps_yellow", "B1": "ps_white", "B2": "ps_white",
                "C": "ps_navy", "D": "ps_blue", "E1": "ps_dark_grey", "E2": "ps_dark_grey",
                "F1": "clear_yellow", "F2": "clear_yellow", "SB-13": "clear_pink", "PC-002": "pe_polycap",
            },
        ),
        "beats": beats,
    }
    build_and_export_kit(kit_cfg)


if __name__ == "__main__":
    main()
