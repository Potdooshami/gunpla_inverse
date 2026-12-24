"""Build HG The Witch from Mercury #26 X-EX01 Gundam Calibarn (`hg/wmh26`) in Blender 5.x."""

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
    run_w = "D1" if side == "R" else "D2"
    sh_code = "D1-1" if side == "R" else "D2-27"
    sh_vent_code = "B-2" if side == "R" else "B-3"
    bicep_code = "D1-5" if side == "R" else "D2-29"
    elbow_code = "B-6" if side == "R" else "B-7"
    forearm_code = "D1-9" if side == "R" else "D2-31"
    hand_code = "B-10" if side == "R" else "B-11"
    return [
        # Calibarn angular layered white shoulder pauldrons with dark recessed vents
        {
            "id": f"SH_ARMOR_{side}", "code": sh_code, "runner": run_w,
            "name": f"Calibarn Layered Shoulder Pauldron ({side})",
            "mat": "ps_white", "sub": sub, "bone": sh_bone,
            "pos": (s * 19.8, 0.0, 96.0), "hover": (s * 16, 0, 14),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (13.5, 13.8, 12.2), "taper_top": (0.82, 0.86)},
                {"kind": "box", "size": (5.5, 11.2, 8.0), "offset": (s * 6.5, 0, 1.5), "rot": (0, s * -16, 0), "taper_top": (0.75, 0.85)},
            ],
        },
        {
            "id": f"SH_VENT_{side}", "code": sh_vent_code, "runner": "B",
            "name": f"Shoulder Dark Inner Accent ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": sh_bone,
            "pos": (s * 24.5, 5.2, 98.0), "hover": (s * 10, 10, 8),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (4.0, 2.8, 3.2)},
            ],
        },
        {
            "id": f"BICEP_{side}", "code": bicep_code, "runner": run_w,
            "name": f"Sleek Upper Arm Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": sh_bone,
            "pos": (s * 20.0, 0.0, 84.0), "hover": (s * 14, 0, 0),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (7.8, 8.2, 13.5), "taper_bot": (0.88, 0.90)},
            ],
        },
        {
            "id": f"ELBOW_{side}", "code": elbow_code, "runner": "B",
            "name": f"RLM75 Violet-Grey Elbow Joint ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": el_bone,
            "pos": (s * 20.6, 0.0, 75.0), "hover": (s * 12, 0, -8),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (6.0, 7.2, 8.5)},
                {"kind": "cyl", "r": 3.0, "d": 7.0, "rot": (0, 90, 0)},
            ],
        },
        {
            "id": f"FOREARM_{side}", "code": forearm_code, "runner": run_w,
            "name": f"Calibarn Forearm Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": el_bone,
            "pos": (s * 21.0, 0.0, 62.5), "hover": (s * 14, 6, -8),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (8.4, 9.4, 17.5), "taper_bot": (0.82, 0.84)},
                {"kind": "box", "size": (2.2, 6.2, 11.0), "offset": (s * 4.2, 0, 0.5)},
            ],
        },
        {
            "id": f"HAND_{side}", "code": hand_code, "runner": "B",
            "name": f"Manipulator Hand ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": el_bone,
            "pos": (s * 21.2, 0.8, 51.0), "hover": (0, 0, -14),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (6.0, 6.8, 7.2), "taper_bot": (0.84, 0.88)},
            ],
        },
    ]


def _build_leg_parts(side: str, major: int, f0: int) -> list[dict]:
    s = -1.0 if side == "R" else 1.0
    sub = "leg_r" if side == "R" else "leg_l"
    hp_bone = f"JNT_full_hip_{side.lower()}"
    kn_bone = f"JNT_full_knee_{side.lower()}"
    an_bone = f"JNT_full_ankle_{side.lower()}"
    run_w = "D1" if side == "R" else "D2"
    thigh_code = "D1-15" if side == "R" else "D2-37"
    permet_code = "E-2" if side == "R" else "E-3"
    knee_code = "B-14" if side == "R" else "B-15"
    shin_code = "D1-20" if side == "R" else "D2-40"
    ankle_code = "D1-24" if side == "R" else "D2-43"
    return [
        # Sculpted WfM Witch Thigh + Smoked/Rainbow Permet Shell Unit inset!
        {
            "id": f"THIGH_{side}", "code": thigh_code, "runner": run_w,
            "name": f"Sculpted Witch Thigh Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": hp_bone,
            "pos": (s * 10.6, 0.0, 47.5), "hover": (s * 12, 8, 8),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (12.6, 14.2, 23.0), "taper_top": (0.94, 0.96), "taper_bot": (0.76, 0.78)},
            ],
        },
        {
            "id": f"THIGH_PERMET_{side}", "code": permet_code, "runner": "E",
            "name": f"Thigh Permet Score 8 Shell Unit ({side})",
            "mat": "clear_rainbow", "sub": sub, "bone": hp_bone,
            "pos": (s * 10.6, 6.8, 49.5), "hover": (0, 14, 4),
            "step": f"STEP {major}-1", "f_start": f0, "f_end": f0 + 10,
            "prims": [
                {"kind": "box", "size": (5.2, 1.8, 11.5), "taper_bot": (0.78, 0.9)},
            ],
        },
        # Double-hinge knee + slender white shin
        {
            "id": f"KNEE_{side}", "code": knee_code, "runner": "B",
            "name": f"Double-Hinge Knee Frame ({side})",
            "mat": "ps_dark_grey", "sub": sub, "bone": kn_bone,
            "pos": (s * 10.8, 0.0, 35.0), "hover": (s * 10, 0, 0),
            "step": f"STEP {major}-2", "f_start": f0 + 10, "f_end": f0 + 20,
            "prims": [
                {"kind": "box", "size": (7.2, 9.0, 10.5)},
                {"kind": "cyl", "r": 3.6, "d": 8.0, "rot": (0, 90, 0)},
            ],
        },
        {
            "id": f"SHIN_{side}", "code": shin_code, "runner": run_w,
            "name": f"Sleek Tapered Shin & Calf Armor ({side})",
            "mat": "ps_white", "sub": sub, "bone": kn_bone,
            "pos": (s * 11.0, -0.4, 21.0), "hover": (s * 12, -10, -4),
            "step": f"STEP {major}-3", "f_start": f0 + 20, "f_end": f0 + 30,
            "prims": [
                {"kind": "box", "size": (11.2, 13.5, 24.5), "taper_top": (0.86, 0.88), "taper_bot": (0.72, 0.78)},
                {"kind": "box", "size": (6.0, 4.5, 14.0), "offset": (0, 6.2, 5.5), "taper_top": (0.65, 0.7)},
            ],
        },
        # High-Maneuverability Pointed Terracotta-Red Witch Foot!
        {
            "id": f"ANKLE_{side}", "code": ankle_code, "runner": run_w,
            "name": f"White Ankle Clog & Heel Thruster ({side})",
            "mat": "ps_white", "sub": sub, "bone": an_bone,
            "pos": (s * 11.0, 1.0, 8.8), "hover": (0, 10, 6),
            "step": f"STEP {major}-4", "f_start": f0 + 30, "f_end": f0 + 40,
            "prims": [
                {"kind": "box", "size": (9.2, 11.5, 6.2), "taper_top": (0.82, 0.82)},
            ],
        },
        {
            "id": f"FOOT_{side}", "code": "A-3", "runner": "A",
            "name": f"Terracotta High-Maneuverability Foot ({side})",
            "mat": "ps_red", "sub": sub, "bone": an_bone,
            "pos": (s * 11.0, 4.2, 3.0), "hover": (0, 0, -14),
            "step": f"STEP {major}-4", "f_start": f0 + 30, "f_end": f0 + 40,
            "prims": [
                {"kind": "box", "size": (8.8, 20.5, 5.0), "taper_top": (0.72, 0.80), "shear_y_top": -2.4},
                {"kind": "box", "size": (6.4, 6.8, 2.8), "offset": (0, 9.2, -0.8), "taper_top": (0.48, 0.55)},
            ],
        },
    ]


def main() -> None:
    parts: list[dict] = [
        # STEP 1: Body + Rainbow Permet Score 8 Chest Shell Unit + Twin Thruster Backpack
        {
            "id": "CHEST_WHITE", "code": "D1-10", "runner": "D1",
            "name": "Calibarn Pure White Chest Armor",
            "mat": "ps_white", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 0.0, 90.0), "hover": (0, 18, 10),
            "step": "STEP 1-1", "f_start": 60, "f_end": 72,
            "prims": [
                {"kind": "box", "size": (26.0, 17.0, 16.5), "taper_bot": (0.74, 0.82)},
                {"kind": "box", "size": (7.5, 4.0, 9.5), "offset": (0, 8.8, -1.5), "taper_bot": (0.68, 0.72)},
            ],
        },
        {
            "id": "CHEST_PERMET", "code": "F-2", "runner": "F",
            "name": "In-Mold Permet Score 8 Rainbow Chest Shell Unit",
            "mat": "clear_rainbow", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 8.8, 92.2), "hover": (0, 22, 6),
            "step": "STEP 1-1", "f_start": 60, "f_end": 72,
            "prims": [
                {"kind": "box", "size": (19.5, 2.4, 6.2), "taper_bot": (0.84, 0.9)},
            ],
        },
        {
            "id": "ABDOMEN_CORE", "code": "B-1", "runner": "B",
            "name": "Slender WfM Torso Core & Terracotta Waist Ring",
            "mat": "ps_dark_grey", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 0.0, 77.5), "hover": (0, 0, -16),
            "step": "STEP 1-2", "f_start": 72, "f_end": 86,
            "prims": [
                {"kind": "box", "size": (15.5, 13.0, 14.0), "taper_bot": (0.86, 0.88)},
            ],
        },
        {
            "id": "WAIST_RING_R", "code": "A-2", "runner": "A",
            "name": "Terracotta Burnt-Red Abdomen Accent",
            "mat": "ps_red", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, 0.5, 72.2), "hover": (0, 14, -6),
            "step": "STEP 1-2", "f_start": 72, "f_end": 86,
            "prims": [
                {"kind": "box", "size": (16.5, 13.6, 4.6), "taper_bot": (0.9, 0.9)},
            ],
        },
        {
            "id": "BACKPACK", "code": "D2-34", "runner": "D2",
            "name": "Calibarn Twin-Thruster Witch Backpack",
            "mat": "ps_white", "sub": "body", "bone": "JNT_full_waist",
            "pos": (0.0, -11.5, 92.5), "hover": (0, -24, 8),
            "step": "STEP 1-3", "f_start": 86, "f_end": 102,
            "prims": [
                {"kind": "box", "size": (20.5, 9.5, 16.0), "taper_bot": (0.82, 0.85)},
                # Twin angled white dorsal saber/thruster pods
                {"kind": "box", "size": (5.2, 6.2, 22.0), "offset": (-11.5, -2.5, 8.0), "rot": (-18, -14, 0), "taper_top": (0.6, 0.7)},
                {"kind": "box", "size": (5.2, 6.2, 22.0), "offset": (11.5, -2.5, 8.0), "rot": (-18, 14, 0), "taper_top": (0.6, 0.7)},
            ],
        },

        # STEP 2: Head (Calibarn Rainbow Permet V-Fin + Emerald Dual Eyes!)
        {
            "id": "HEAD_HELMET", "code": "D1-3", "runner": "D1",
            "name": "Calibarn Pure White Sculpted Helmet",
            "mat": "ps_white", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 0.5, 108.0), "hover": (0, 0, 18),
            "step": "STEP 2-1", "f_start": 108, "f_end": 122,
            "prims": [
                {"kind": "box", "size": (12.0, 14.2, 13.2), "taper_top": (0.84, 0.88), "taper_bot": (0.80, 0.84)},
                {"kind": "box", "size": (3.2, 13.5, 4.0), "offset": (0, -0.5, 7.5)},
            ],
        },
        {
            "id": "HEAD_EYES", "code": "A-11", "runner": "A",
            "name": "Glowing Emerald Green Dual-Eye Sensor",
            "mat": "clear_green", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 7.1, 107.8), "hover": (0, 14, 0),
            "step": "STEP 2-1", "f_start": 108, "f_end": 122,
            "prims": [
                {"kind": "box", "size": (8.6, 2.2, 2.2)},
            ],
        },
        {
            "id": "HEAD_VFIN_RAINBOW", "code": "F-1", "runner": "F",
            "name": "In-Mold Rainbow Permet V-Fin Antenna",
            "mat": "clear_rainbow", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 8.0, 112.0), "hover": (0, 16, 12),
            "step": "STEP 2-2", "f_start": 122, "f_end": 136,
            "prims": [
                {"kind": "box", "size": (19.5, 1.5, 2.4), "offset": (-8.6, -1.0, 4.4), "rot": (0, 26, 10), "taper_top": (0.48, 0.8)},
                {"kind": "box", "size": (19.5, 1.5, 2.4), "offset": (8.6, -1.0, 4.4), "rot": (0, -26, -10), "taper_top": (0.48, 0.8)},
            ],
        },
        {
            "id": "HEAD_CHIN", "code": "A-1", "runner": "A",
            "name": "Terracotta Chin Guard & Forehead Crest",
            "mat": "ps_red", "sub": "head", "bone": "JNT_full_neck",
            "pos": (0.0, 7.8, 103.5), "hover": (0, 12, -8),
            "step": "STEP 2-2", "f_start": 122, "f_end": 136,
            "prims": [
                {"kind": "box", "size": (2.8, 2.2, 2.2)},
                {"kind": "box", "size": (2.6, 2.2, 3.2), "offset": (0, 0.4, 9.2)},
            ],
        },

        # STEP 3 & 4: Right & Left Arms
        *_build_arm_parts("R", 3, 140),
        *_build_arm_parts("L", 4, 180),

        # STEP 6 & 7: Right & Left Legs
        *_build_leg_parts("R", 6, 240),
        *_build_leg_parts("L", 7, 290),

        # STEP 8: Waist (Sleek WfM minimal skirt + central codpiece)
        {
            "id": "WAIST_CORE", "code": "B-18", "runner": "B",
            "name": "WfM Pelvis Frame & Hip Axle",
            "mat": "ps_dark_grey", "sub": "waist", "bone": "JNT_full_root",
            "pos": (0.0, 0.0, 62.5), "hover": (0, 0, -16),
            "step": "STEP 8-1", "f_start": 345, "f_end": 362,
            "prims": [
                {"kind": "box", "size": (17.5, 12.0, 11.0)},
                {"kind": "cyl", "r": 2.6, "d": 23.0, "rot": (0, 90, 0), "offset": (0, 0, -3.0)},
            ],
        },
        {
            "id": "WAIST_ARMOR", "code": "D1-25", "runner": "D1",
            "name": "Calibarn Central Codpiece & Rear Armor",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_root",
            "pos": (0.0, 0.5, 62.5), "hover": (0, 16, 4),
            "step": "STEP 8-1", "f_start": 345, "f_end": 362,
            "prims": [
                {"kind": "box", "size": (7.4, 6.2, 16.5), "offset": (0, 6.4, -1.5), "taper_bot": (0.64, 0.72)},
                {"kind": "box", "size": (18.5, 3.8, 15.0), "offset": (0, -7.4, -2.5), "rot": (-10, 0, 0)},
            ],
        },
        {
            "id": "SKIRT_F_R", "code": "D1-26", "runner": "D1",
            "name": "Compact Front Hip Flap (R)",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_skirt_f_r",
            "pos": (-8.0, 7.6, 61.0), "hover": (-8, 14, 0),
            "step": "STEP 8-2", "f_start": 362, "f_end": 385,
            "prims": [
                {"kind": "box", "size": (7.5, 2.6, 11.0), "rot": (14, 0, 8), "taper_bot": (0.72, 0.8)},
            ],
        },
        {
            "id": "SKIRT_F_L", "code": "D2-45", "runner": "D2",
            "name": "Compact Front Hip Flap (L)",
            "mat": "ps_white", "sub": "waist", "bone": "JNT_full_skirt_f_l",
            "pos": (8.0, 7.6, 61.0), "hover": (8, 14, 0),
            "step": "STEP 8-2", "f_start": 362, "f_end": 385,
            "prims": [
                {"kind": "box", "size": (7.5, 2.6, 11.0), "rot": (14, 0, -8), "taper_bot": (0.72, 0.8)},
            ],
        },

        # STEP 10: Iconic Variable Rod Rifle ("Witch's Broom" + 4 Quadra Thrusters!) & Escutcheon Shield!
        {
            "id": "BROOM_STAFF", "code": "C-1", "runner": "C",
            "name": "Variable Rod Rifle Long Beam Staff",
            "mat": "ps_white", "sub": "rifle", "bone": "JNT_full_elbow_r",
            "pos": (-22.5, 16.0, 48.0), "rot": (-12, 0, 0), "hover": (-22, 22, 0),
            "step": "STEP 10-1", "f_start": 446, "f_end": 468,
            "prims": [
                # Iconic extra-long sleek white witch broom shaft!
                {"kind": "box", "size": (5.2, 86.0, 8.2), "taper_top": (0.82, 0.96)},
                {"kind": "box", "size": (3.8, 24.0, 5.2), "offset": (0, 50.0, 0.0), "taper_top": (0.75, 0.9)},
            ],
        },
        {
            "id": "BROOM_MUZZLE", "code": "A-12", "runner": "A",
            "name": "Variable Rod Rifle Emerald Sensor Muzzle",
            "mat": "clear_green", "sub": "rifle", "bone": "JNT_full_elbow_r",
            "pos": (-22.5, 76.0, 35.2), "rot": (-12, 0, 0), "hover": (0, 20, 0),
            "step": "STEP 10-1", "f_start": 446, "f_end": 468,
            "prims": [
                {"kind": "box", "size": (3.2, 8.5, 4.2)},
            ],
        },
        {
            "id": "BROOM_QUADRA", "code": "C-7", "runner": "C",
            "name": "Quadra Thruster 4-Way Witch Broom Fins",
            "mat": "ps_white", "sub": "rifle", "bone": "JNT_full_elbow_r",
            "pos": (-22.5, -26.5, 57.0), "rot": (-12, 0, 0), "hover": (0, -24, 10),
            "step": "STEP 10-2", "f_start": 468, "f_end": 490,
            "prims": [
                # Central hub connecting cleanly to rear of broom staff
                {"kind": "box", "size": (8.5, 8.5, 8.5), "offset": (0, 0, 0)},
                # 4 iconic splayed X-wing thruster paddles attached to hub!
                {"kind": "box", "size": (5.2, 22.0, 4.2), "offset": (-6.5, -10.5, 6.5), "rot": (24, 0, 24), "taper_bot": (0.7, 0.8)},
                {"kind": "box", "size": (5.2, 22.0, 4.2), "offset": (6.5, -10.5, 6.5), "rot": (24, 0, -24), "taper_bot": (0.7, 0.8)},
                {"kind": "box", "size": (5.2, 22.0, 4.2), "offset": (-6.5, -10.5, -6.5), "rot": (-24, 0, 24), "taper_bot": (0.7, 0.8)},
                {"kind": "box", "size": (5.2, 22.0, 4.2), "offset": (6.5, -10.5, -6.5), "rot": (-24, 0, -24), "taper_bot": (0.7, 0.8)},
            ],
        },
        {
            "id": "ESCUTCHEON_SHIELD", "code": "C-12", "runner": "C",
            "name": "11-Bit Stave Escutcheon Shield",
            "mat": "ps_white", "sub": "shield", "bone": "JNT_full_elbow_l",
            "pos": (29.0, 2.0, 56.0), "rot": (0, 0, -8), "hover": (26, 0, 0),
            "step": "STEP 10-3", "f_start": 492, "f_end": 516,
            "prims": [
                # Sleek layered white chevron bit-stave shield
                {"kind": "box", "size": (3.8, 22.0, 54.0), "taper_bot": (0.78, 0.42), "taper_top": (0.82, 0.56)},
                {"kind": "box", "size": (2.4, 15.0, 28.0), "offset": (2.2, 0, 4.0), "taper_bot": (0.75, 0.6)},
            ],
        },
    ]

    beats = [
        {"major": 1, "badge": "STEP 1-1", "caption": "D1-10 + F-2 | Calibarn White Chest & Rainbow Permet Shell Unit", "f_start": 60, "f_end": 72, "subs": ["body"], "azim": -26, "elev": 14},
        {"major": 1, "badge": "STEP 1-2", "caption": "B-1 + A-3 | Slender WfM Core & Terracotta Waist Ring", "f_start": 72, "f_end": 86, "subs": ["body"], "azim": -30, "elev": 14},
        {"major": 1, "badge": "STEP 1-3", "caption": "D2-10 | Mount Twin-Thruster Dorsal Witch Backpack", "f_start": 86, "f_end": 102, "subs": ["body"], "azim": 148, "elev": 18},
        {"major": 2, "badge": "STEP 2-1", "caption": "D1-3 + A-11 | Calibarn White Helmet & Emerald Dual Eyes", "f_start": 108, "f_end": 122, "subs": ["head"], "azim": -34, "elev": 14},
        {"major": 2, "badge": "STEP 2-2", "caption": "F-1 + A-2 | In-Mold Rainbow Permet V-Fin & Terracotta Chin", "f_start": 122, "f_end": 136, "subs": ["head"], "azim": -28, "elev": 16},
        {"major": 3, "badge": "STEP 3-1", "caption": "D1-1 + B-2 | Right Layered Shoulder Pauldron", "f_start": 140, "f_end": 150, "subs": ["arm_r"], "azim": -36, "elev": 18},
        {"major": 3, "badge": "STEP 3-2", "caption": "D1-5 + B-6 | Right Upper Arm & RLM75 Elbow Joint", "f_start": 150, "f_end": 160, "subs": ["arm_r"], "azim": -44, "elev": 14},
        {"major": 3, "badge": "STEP 3-3", "caption": "D1-9 + B-10 | Right Forearm Armor & Hand", "f_start": 160, "f_end": 170, "subs": ["arm_r"], "azim": -30, "elev": 12},
        {"major": 4, "badge": "STEP 4-1", "caption": "D2-1 + B-2 | Left Layered Shoulder Pauldron", "f_start": 180, "f_end": 190, "subs": ["arm_l"], "azim": 36, "elev": 18},
        {"major": 4, "badge": "STEP 4-2", "caption": "D2-5 + B-6 | Left Upper Arm & RLM75 Elbow Joint", "f_start": 190, "f_end": 200, "subs": ["arm_l"], "azim": 44, "elev": 14},
        {"major": 4, "badge": "STEP 4-3", "caption": "D2-9 + B-10 | Left Forearm Armor & Hand", "f_start": 200, "f_end": 210, "subs": ["arm_l"], "azim": 30, "elev": 12},
        {"major": 5, "badge": "STEP 5-1", "caption": "Combine [1] Body + [2] Head + [3/4] Arms", "f_start": 216, "f_end": 230, "subs": ["body", "head", "arm_r", "arm_l"], "azim": -24, "elev": 14, "dist": 2.2},
        {"major": 6, "badge": "STEP 6-1", "caption": "D1-15 + E-3 | Right Witch Thigh & Rainbow Permet Panel", "f_start": 240, "f_end": 250, "subs": ["leg_r"], "azim": -34, "elev": 16},
        {"major": 6, "badge": "STEP 6-2", "caption": "B-14 | Right Double-Hinge Knee Frame", "f_start": 250, "f_end": 260, "subs": ["leg_r"], "azim": -45, "elev": 14},
        {"major": 6, "badge": "STEP 6-3", "caption": "D1-20 | Right Tapered Shin & Calf Armor", "f_start": 260, "f_end": 270, "subs": ["leg_r"], "azim": -38, "elev": 12},
        {"major": 6, "badge": "STEP 6-4", "caption": "D1-24 + A-1 | Right Ankle Clog & Terracotta Pointed Foot", "f_start": 270, "f_end": 280, "subs": ["leg_r"], "azim": -34, "elev": 22},
        {"major": 7, "badge": "STEP 7-1", "caption": "D2-15 + E-3 | Left Witch Thigh & Rainbow Permet Panel", "f_start": 290, "f_end": 300, "subs": ["leg_l"], "azim": 34, "elev": 16},
        {"major": 7, "badge": "STEP 7-2", "caption": "B-14 | Left Double-Hinge Knee Frame", "f_start": 300, "f_end": 310, "subs": ["leg_l"], "azim": 45, "elev": 14},
        {"major": 7, "badge": "STEP 7-3", "caption": "D2-20 | Left Tapered Shin & Calf Armor", "f_start": 310, "f_end": 320, "subs": ["leg_l"], "azim": 38, "elev": 12},
        {"major": 7, "badge": "STEP 7-4", "caption": "D2-24 + A-1 | Left Ankle Clog & Terracotta Pointed Foot", "f_start": 320, "f_end": 330, "subs": ["leg_l"], "azim": 34, "elev": 22},
        {"major": 8, "badge": "STEP 8-1", "caption": "B-18 + D1-28 | Pelvis Core, Codpiece & Rear Armor", "f_start": 345, "f_end": 362, "subs": ["waist"], "azim": -30, "elev": 18},
        {"major": 8, "badge": "STEP 8-2", "caption": "D1-29 + D2-29 | Compact Front Hip Flaps (R/L)", "f_start": 362, "f_end": 385, "subs": ["waist"], "azim": -26, "elev": 16},
        {"major": 9, "badge": "STEP 9-1", "caption": "Combine [5] Upper Body + [6/7] Legs + [8] Waist", "f_start": 405, "f_end": 430, "subs": ["body", "head", "arm_r", "arm_l", "leg_r", "leg_l", "waist"], "azim": -24, "elev": 12, "dist": 2.15},
        {"major": 10, "badge": "STEP 10-1", "caption": "C-1 + A-12 | Assemble Variable Rod Rifle Beam Staff", "f_start": 446, "f_end": 468, "subs": ["rifle"], "azim": -65, "elev": 14, "dist": 2.35},
        {"major": 10, "badge": "STEP 10-2", "caption": "C-3 | Mount 4-Way Quadra Thruster Witch Broom Fins", "f_start": 468, "f_end": 490, "subs": ["rifle"], "azim": -125, "elev": 18, "dist": 2.35},
        {"major": 10, "badge": "STEP 10-3", "caption": "C-12 | Assemble 11-Bit Stave Escutcheon Shield", "f_start": 492, "f_end": 516, "subs": ["shield"], "azim": 64, "elev": 14},
        {"major": 10, "badge": "STEP 10-4", "caption": "Equip Variable Rod Rifle & Escutcheon (Full Calibarn)", "f_start": 518, "f_end": 540, "subs": ["body", "head", "arm_r", "arm_l", "leg_r", "leg_l", "waist", "rifle", "shield"], "azim": -28, "elev": 12, "dist": 2.25},
    ]

    kit_cfg = {
        "grade": "hg",
        "kit_id": "wmh26",
        "name_ko": "X-EX01 건담 캘리번",
        "name_en": "X-EX01 Gundam Calibarn",
        "subtitle_ko": "HG 수성의 마녀 #26 · 1/144 · 149개 1:1 부품 · 9개 런너 · 14관절",
        "subtitle_en": "HG WfM #26 · 1/144 · 149 1:1 Parts · 9 Runners · 14-Joint Rig",
        "dalong_url": "https://www.dalong.net/reviews/hg/wmh26/wmh26_p.htm",
        "materials": {
            "ps_white": {"label": "Bandai PS Calibarn Pure White", "hex": "#F2F3F6", "roughness": 0.26, "metallic": 0.02},
            "ps_dark_grey": {"label": "Bandai PS RLM75 Violet-Grey", "hex": "#52505E", "roughness": 0.40, "metallic": 0.08},
            "ps_red": {"label": "Bandai PS Terracotta Red", "hex": "#B84232", "roughness": 0.30, "metallic": 0.04},
            "clear_rainbow": {"label": "Bandai In-Mold Permet Score 8", "hex": "#4CE8FF", "roughness": 0.10, "metallic": 0.22, "emission": 1.35},
            "clear_green": {"label": "Bandai Clear Emerald Sensor", "hex": "#2AE588", "roughness": 0.14, "metallic": 0.0, "emission": 1.65},
            "clear_blue": {"label": "Bandai Clear Blue Beam Saber", "hex": "#45A8FF", "roughness": 0.14, "metallic": 0.0, "emission": 1.25},
            "clear_stand": {"label": "Bandai Clear Display Stand PS", "hex": "#DCE8F6", "roughness": 0.12, "metallic": 0.02},
        },
        "runners": [
            {"id": "A", "mat": "ps_red", "fw": 190, "fh": 165},
            {"id": "B", "mat": "ps_dark_grey", "fw": 195, "fh": 165},
            {"id": "C", "mat": "ps_white", "fw": 200, "fh": 165},
            {"id": "D1", "mat": "ps_white", "fw": 195, "fh": 160},
            {"id": "D2", "mat": "ps_white", "fw": 185, "fh": 155},
            {"id": "E", "mat": "clear_rainbow", "fw": 145, "fh": 115},
            {"id": "F", "mat": "clear_rainbow", "fw": 100, "fh": 90},
            {"id": "BA-0", "mat": "clear_stand", "fw": 145, "fh": 95},
            {"id": "SB-9", "mat": "clear_blue", "fw": 150, "fh": 60},
        ],
        "color_zones": [
            {"key": "MAT_ps_white", "short": "w", "ko": "퓨어 화이트 장갑", "en": "Pure White Armor", "def": "#F2F3F6"},
            {"key": "MAT_ps_dark_grey", "short": "g", "ko": "RLM75 프레임", "en": "RLM75 Inner Frame", "def": "#52505E"},
            {"key": "MAT_ps_red", "short": "r", "ko": "테라코타 레드", "en": "Terracotta Red", "def": "#B84232"},
            {"key": "MAT_clear_rainbow", "short": "p", "ko": "퍼멧 셸 유닛", "en": "Permet Shell Unit", "def": "#4CE8FF"},
            {"key": "MAT_clear_green", "short": "e", "ko": "센서 · 듀얼 아이", "en": "Emerald Sensors", "def": "#2AE588"},
        ],
        "paint_presets": [
            {"id": "permet8", "ko": "퍼멧 스코어 8 (기본)", "en": "Permet Score 8", "c": {"w": "#F2F3F6", "g": "#52505E", "r": "#B84232", "p": "#4CE8FF", "e": "#2AE588"}, "rough": 0.26, "metal": 0.06},
            {"id": "permet5", "ko": "퍼멧 스코어 5 (레드)", "en": "Permet Score 5 Red", "c": {"w": "#EFF0F4", "g": "#42404D", "r": "#B84232", "p": "#FF2E4C", "e": "#FF3B5C"}, "rough": 0.26, "metal": 0.08},
            {"id": "aerial_blue", "ko": "에어리얼 블루", "en": "Aerial Rebuild", "c": {"w": "#F1F3F6", "g": "#244D9C", "r": "#C82830", "p": "#35B8FF", "e": "#2BE588"}, "rough": 0.28, "metal": 0.06},
            {"id": "schwarzette", "ko": "슈바르제테 다크", "en": "Schwarzette Dark", "c": {"w": "#E4E6EC", "g": "#21232B", "r": "#6D3B8E", "p": "#B65CFF", "e": "#FF3878"}, "rough": 0.34, "metal": 0.14},
            {"id": "gund_gold", "ko": "건드암 골드", "en": "Gund-Arm Gold", "c": {"w": "#222530", "g": "#14161D", "r": "#D4A637", "p": "#FFE066", "e": "#00E5FF"}, "rough": 0.22, "metal": 0.32},
            {"id": "ecopla", "ko": "에코프라 네온", "en": "Ecopla Neon", "c": {"w": "#181A1F", "g": "#2A2F3A", "r": "#1F242D", "p": "#00E5FF", "e": "#00FF9C"}, "rough": 0.24, "metal": 0.22},
        ],
        "parts": complete_parts_from_manifest(
            "hg",
            "wmh26",
            parts,
            runner_default_mat={
                "A": "ps_dark_grey", "B": "ps_dark_grey", "C": "ps_white",
                "D1": "ps_white", "D2": "ps_white", "E": "clear_rainbow",
                "F": "clear_rainbow", "BA-0": "clear_stand", "SB-9": "clear_blue",
            },
        ),
        "beats": beats,
    }
    build_and_export_kit(kit_cfg)


if __name__ == "__main__":
    main()
