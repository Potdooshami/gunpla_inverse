"""CV Tier-1 Manual-CAD to 3D Runner Compiler.

Extracts the exact stepped Bandai runner silhouette (outer frame, injection ring,
sub-rails, and part footprints) directly from the official Bandai Manual Parts List
orthographic CAD scan, and compiles lightweight 3D millimeter geometry specs +
part placement anchors for Blender (`kit_builder_core.py`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]

# Official Bandai Manual Parts List crop boxes (rel_path, (x0, y0, x1, y1))
KIT_MANUAL_RUNNER_CROPS: dict[str, dict[str, tuple[str, tuple[float, float, float, float]]]] = {
    "hg/h192": {
        "A1": ("manual/h192_m0004.JPG", (0.030, 0.415, 0.168, 0.556)),
        "A2": ("manual/h192_m0004.JPG", (0.180, 0.415, 0.265, 0.495)),
        "B1": ("manual/h192_m0004.JPG", (0.305, 0.402, 0.568, 0.530)),
        "B2": ("manual/h192_m0004.JPG", (0.582, 0.402, 0.758, 0.530)),
        "C":  ("manual/h192_m0004.JPG", (0.030, 0.576, 0.265, 0.686)),
        "D":  ("manual/h192_m0004.JPG", (0.282, 0.576, 0.506, 0.686)),
        "E1": ("manual/h192_m0004.JPG", (0.542, 0.568, 0.678, 0.692)),
        "E2": ("manual/h192_m0004.JPG", (0.715, 0.602, 0.815, 0.684)),
        "F1": ("manual/h192_m0004.JPG", (0.892, 0.362, 0.946, 0.404)),
        "F2": ("manual/h192_m0004.JPG", (0.888, 0.428, 0.948, 0.468)),
        "SB-13": ("manual/h192_m0004.JPG", (0.778, 0.505, 0.928, 0.550)),
        "PC-002": ("manual/h192_m0004.JPG", (0.858, 0.594, 0.942, 0.684)),
    },
    "hg/wmh26": {
        "A":  ("manual/wmh26m_0003.jpg", (0.088, 0.468, 0.264, 0.640)),
        "B":  ("manual/wmh26m_0003.jpg", (0.268, 0.468, 0.440, 0.640)),
        "C":  ("manual/wmh26m_0003.jpg", (0.448, 0.468, 0.630, 0.640)),
        "D1": ("manual/wmh26m_0003.jpg", (0.640, 0.482, 0.802, 0.634)),
        "D2": ("manual/wmh26m_0003.jpg", (0.808, 0.482, 0.964, 0.634)),
        "E":  ("manual/wmh26m_0003.jpg", (0.090, 0.662, 0.232, 0.728)),
        "F":  ("manual/wmh26m_0003.jpg", (0.354, 0.654, 0.422, 0.728)),
        "BA-0": ("manual/wmh26m_0003.jpg", (0.532, 0.658, 0.678, 0.708)),
        "SB-9": ("manual/wmh26m_0003.jpg", (0.208, 0.738, 0.415, 0.784)),
    },
}


def _extract_merged_rects(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Convert a 2D binary mask (H, W) into vertically-merged solid rectangles (x0, y0, x1, y1)."""
    h, w = mask.shape
    active: dict[tuple[int, int], int] = {}
    rects: list[tuple[int, int, int, int]] = []
    for y in range(h):
        row = mask[y]
        runs: list[tuple[int, int]] = []
        x = 0
        while x < w:
            if row[x]:
                x0 = x
                while x < w and row[x]:
                    x += 1
                runs.append((x0, x))
            else:
                x += 1
        run_set = set(runs)
        for key in list(active.keys()):
            if key not in run_set:
                rects.append((key[0], active.pop(key), key[1], y))
        for key in runs:
            if key not in active:
                active[key] = y
    for key, y0 in active.items():
        rects.append((key[0], y0, key[1], h))
    return rects


def compile_kit_runner_cad_layouts(grade: str, kit_id: str) -> Path:
    """Compile exact 3D runner relief rects + real part anchor positions from Bandai Manual CAD."""
    kit_key = f"{grade}/{kit_id}"
    crops = KIT_MANUAL_RUNNER_CROPS.get(kit_key, {})
    raw_dir = REPO_ROOT / "data" / "raw" / grade / kit_id
    out_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "runner_cad_layouts.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    layouts: dict[str, Any] = {}
    for rid, (rel_path, (fx0, fy0, fx1, fy1)) in crops.items():
        img_path = raw_dir / rel_path
        if not img_path.exists():
            continue
        im = Image.open(img_path).convert("L")
        iw, ih = im.size
        crop = im.crop((int(iw * fx0), int(ih * fy0), int(iw * fx1), int(ih * fy1)))
        arr = np.asarray(crop, dtype=np.uint8)

        # Clean binary foreground mask matching verify_kit_runner_overlay_iou (arr < 215)!
        mask = (arr < 215).astype(np.uint8)
        # Keep only the main runner connected structure (drops stray margin text specks like bottom-right of Runner F!)
        num_l, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if num_l > 1:
            areas = [int(stats[lbl, cv2.CC_STAT_AREA]) for lbl in range(1, num_l)]
            max_area = max(areas) if areas else 0
            min_keep = max(12, int(max_area * 0.03))
            for lbl in range(1, num_l):
                if stats[lbl, cv2.CC_STAT_AREA] < min_keep:
                    mask[labels == lbl] = 0

        ys, xs = np.where(mask > 0)
        if len(xs) == 0:
            continue
        bx0, bx1 = int(xs.min()), int(xs.max()) + 1
        by0, by1 = int(ys.min()), int(ys.max()) + 1
        tight = mask[by0:by1, bx0:bx1]
        th, tw = tight.shape
        aspect = tw / max(1.0, th)

        # High-precision 192-cell CAD grid with balanced threshold so thin WfM CAD lines match 1:1 width!
        grid_max = 192
        if tw >= th:
            gw = grid_max
            gh = max(24, int(round(grid_max / aspect)))
        else:
            gh = grid_max
            gw = max(24, int(round(grid_max * aspect)))

        small = cv2.resize(tight * 255, (gw, gh), interpolation=cv2.INTER_AREA)
        small_bin = (small >= 45).astype(np.uint8)

        # Separate thick part islands vs thin runner rails (for authentic 3D thickness relief!)
        kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        thick_bin = cv2.morphologyEx(small_bin, cv2.MORPH_OPEN, kern)
        rail_bin = np.clip(small_bin.astype(np.int16) - thick_bin.astype(np.int16), 0, 1).astype(np.uint8)

        rail_rects = _extract_merged_rects(rail_bin)
        thick_rects = _extract_merged_rects(thick_bin)

        # Extract individual part anchor boxes (normalized 0..1) using distance-transform peaks
        # so the outer runner frame never merges into a 100% full-canvas box!
        dist = cv2.distanceTransform(small_bin, cv2.DIST_L2, 5)
        peak_thresh = max(1.6, float(dist.max()) * 0.34)
        part_cores = (dist >= peak_thresh).astype(np.uint8)
        p_num, p_lbl, p_stats, p_cent = cv2.connectedComponentsWithStats(part_cores, connectivity=8)
        anchors: list[dict[str, float]] = []
        for lbl in range(1, p_num):
            area = int(p_stats[lbl, cv2.CC_STAT_AREA])
            bw = float(p_stats[lbl, cv2.CC_STAT_WIDTH]) / gw
            bh = float(p_stats[lbl, cv2.CC_STAT_HEIGHT]) / gh
            if area < 3 or bw > 0.55 or bh > 0.55:
                continue
            cx, cy = float(p_cent[lbl][0]) / gw, float(p_cent[lbl][1]) / gh
            # Clamp individual hotspot box to sensible part footprint (8%..28%)
            nw = max(0.08, min(0.28, bw * 1.45))
            nh = max(0.08, min(0.28, bh * 1.45))
            anchors.append({"nx": round(cx, 4), "ny": round(cy, 4), "nw": round(nw, 4), "nh": round(nh, 4), "area": area})
        # Sort top-to-bottom, left-to-right (natural Bandai runner numbering order!)
        anchors.sort(key=lambda a: (round(a["ny"] * 6), a["nx"]))

        # Normalized [x0, y0, x1, y1] in 0..1
        layouts[rid] = {
            "aspect": round(aspect, 4),
            "grid_w": gw,
            "grid_h": gh,
            "rail_rects": [[round(x0/gw, 4), round(y0/gh, 4), round(x1/gw, 4), round(y1/gh, 4)] for x0, y0, x1, y1 in rail_rects],
            "part_rects": [[round(x0/gw, 4), round(y0/gh, 4), round(x1/gw, 4), round(y1/gh, 4)] for x0, y0, x1, y1 in thick_rects],
            "anchors": anchors,
        }

    out_path.write_text(json.dumps({"kit_id": kit_key, "runners": layouts}, ensure_ascii=False), encoding="utf-8")
    print(f"[CAD_COMPILER] Compiled {len(layouts)} 1:1 runner CAD layouts -> {out_path}")
    return out_path


if __name__ == "__main__":
    compile_kit_runner_cad_layouts("hg", "h192")
    compile_kit_runner_cad_layouts("hg", "wmh26")
