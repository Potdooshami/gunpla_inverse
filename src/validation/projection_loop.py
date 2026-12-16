"""2D Projection Direct Overlay Verification Loop.

Renders transparent-alpha (RGBA) 3D views matched to Dalong.net 2D reference projections
and produces a 4-panel X-Ray diagnostic sheet (`renders/projection_overlay.png`):
  Panel 1: Real Dalong.net 2D Projection Photo
  Panel 2: Blender Native 3D Hard-Surface Render
  Panel 3: 50% Translucent Direct Overlay (3D directly on top of Real Photo)
  Panel 4: Edge-to-Edge Projection Diff (Red=Real, Cyan=3D Render, White=Exact Match)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _fit_rgba_render_to_box(
    rgba: np.ndarray,
    target_w: int,
    target_h: int,
    target_bbox: tuple[int, int, int, int],
    trim_bottom_frac: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Crop RGBA 3D render tightly to its true alpha mask and place cleanly inside `target_bbox`."""
    alpha = rgba[:, :, 3]
    ys, xs = np.where(alpha > 20)
    if len(ys) < 20:
        return np.zeros((target_h, target_w, 3), dtype=np.uint8), np.zeros((target_h, target_w), dtype=np.uint8)

    ry0, ry1 = int(ys.min()), int(ys.max())
    rx0, rx1 = int(xs.min()), int(xs.max())

    if trim_bottom_frac > 0.0:
        cut_y = int(ry0 + (ry1 - ry0) * (1.0 - trim_bottom_frac))
        # Trim lower exposed neck polycap when aligning against torso-mounted Dalong photo
        rgba = rgba.copy()
        rgba[cut_y:, :, 3] = 0
        ys, xs = np.where(rgba[:, :, 3] > 20)
        ry0, ry1 = int(ys.min()), int(ys.max())
        rx0, rx1 = int(xs.min()), int(xs.max())

    crop = rgba[ry0 : ry1 + 1, rx0 : rx1 + 1]
    ch, cw = crop.shape[:2]

    tx0, ty0, tx1, ty1 = target_bbox
    tw, th = max(1, tx1 - tx0), max(1, ty1 - ty0)
    scale = min(tw / float(cw), th / float(ch))
    nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))

    resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
    out_bgr = np.full((target_h, target_w, 3), 235, dtype=np.uint8)
    out_alpha = np.zeros((target_h, target_w), dtype=np.uint8)

    ox = tx0 + (tw - nw) // 2
    oy = ty0 + (th - nh) // 2
    out_bgr[oy : oy + nh, ox : ox + nw] = resized[:, :, :3]
    out_alpha[oy : oy + nh, ox : ox + nw] = resized[:, :, 3]
    return out_bgr, out_alpha


def evaluate_2d_projection_overlay(
    raw_kit_dir: Path,
    out_dir: Path,
    kit_name: str = "HGUC #191 RX-78-2 Gundam [Revive]",
    sub_assembly: str = "head",
    projection_specs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate 4-panel direct X-Ray overlay comparison sheet & edge alignment metrics."""
    renders_dir = out_dir / "renders"
    if projection_specs is None:
        if sub_assembly == "full":
            projection_specs = [
                {
                    "key": "full_front",
                    "label": "FULL FRONT STANDING",
                    "real_rel": "review/h191_02.jpg",
                    "crop_norm": [0.02, 0.02, 0.98, 0.98],
                    "render_file": "proj_front_34.png",
                    "align_box_norm": [0.06, 0.04, 0.94, 0.96],
                    "trim_bottom_frac": 0.0,
                },
                {
                    "key": "full_rear",
                    "label": "FULL REAR STANDING",
                    "real_rel": "review/h191_03.jpg",
                    "crop_norm": [0.02, 0.02, 0.98, 0.98],
                    "render_file": "proj_rear_34.png",
                    "align_box_norm": [0.06, 0.04, 0.94, 0.96],
                    "trim_bottom_frac": 0.0,
                },
                {
                    "key": "upper_body",
                    "label": "UPPER BODY DETAIL",
                    "real_rel": "review/h191_08.jpg",
                    "crop_norm": [0.06, 0.03, 0.94, 0.94],
                    "render_file": "proj_upper_34.png",
                    "align_box_norm": [0.08, 0.04, 0.90, 0.96],
                    "trim_bottom_frac": 0.0,
                },
            ]
        else:
            projection_specs = [
                {
                    "key": "front_34",
                    "label": "FRONT 3/4 PROJECTION",
                    "real_rel": "review/h191_08.jpg",
                    "crop_norm": [0.34, 0.03, 0.60, 0.29],
                    "render_file": "proj_front_34.png",
                    "align_box_norm": [0.08, 0.08, 0.90, 0.94],
                    "trim_bottom_frac": 0.20,
                },
                {
                    "key": "front_ortho",
                    "label": "FRONT ORTHO PROJECTION",
                    "real_rel": "review/h191_02.jpg",
                    "crop_norm": [0.47, 0.02, 0.67, 0.16],
                    "render_file": "proj_front_ortho.png",
                    "align_box_norm": [0.10, 0.08, 0.92, 0.88],
                    "trim_bottom_frac": 0.20,
                },
                {
                    "key": "rear_34",
                    "label": "REAR 3/4 PROJECTION",
                    "real_rel": "review/h191_09.jpg",
                    "crop_norm": [0.44, 0.04, 0.66, 0.27],
                    "render_file": "proj_rear_34.png",
                    "align_box_norm": [0.06, 0.04, 0.96, 0.96],
                    "trim_bottom_frac": 0.20,
                },
            ]

    tile = 360
    font_hdr = _load_font(15)
    font_sub = _load_font(13)

    rows_pil: list[Image.Image] = []
    metrics_by_view: dict[str, Any] = {}

    for spec in projection_specs:
        real_path = raw_kit_dir / spec["real_rel"]
        ren_path = renders_dir / spec["render_file"]
        if not real_path.exists() or not ren_path.exists():
            continue

        real_full = cv2.imread(str(real_path))
        ren_rgba = cv2.imread(str(ren_path), cv2.IMREAD_UNCHANGED)
        if real_full is None or ren_rgba is None or ren_rgba.shape[2] < 4:
            continue

        rh, rw = real_full.shape[:2]
        x0, y0, x1, y1 = spec["crop_norm"]
        real_crop = real_full[int(rh * y0) : int(rh * y1), int(rw * x0) : int(rw * x1)]
        real_sq = cv2.resize(real_crop, (tile, tile), interpolation=cv2.INTER_CUBIC)

        ax0, ay0, ax1, ay1 = spec["align_box_norm"]
        align_box = (int(tile * ax0), int(tile * ay0), int(tile * ax1), int(tile * ay1))
        ren_bgr, ren_alpha = _fit_rgba_render_to_box(
            ren_rgba, tile, tile, align_box, trim_bottom_frac=float(spec.get("trim_bottom_frac", 0.0))
        )

        # Panel 2: Clean 3D render over light studio backdrop
        studio_bg = np.full((tile, tile, 3), (232, 234, 236), dtype=np.uint8)
        a_f = (ren_alpha.astype(np.float32) / 255.0)[:, :, None]
        ren_on_studio = np.clip(ren_bgr.astype(np.float32) * a_f + studio_bg.astype(np.float32) * (1.0 - a_f), 0, 255).astype(np.uint8)

        # Panel 3: 50% X-Ray Direct Overlay (3D render directly over Real Dalong photo!)
        xray = real_sq.astype(np.float32).copy()
        blend_a = a_f * 0.52
        xray = np.clip(ren_bgr.astype(np.float32) * blend_a + xray * (1.0 - blend_a), 0, 255).astype(np.uint8)

        # Panel 4: Edge-to-Edge Projection Diff (Red=Real edges, Cyan=3D edges, White=Matched!)
        real_edges = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(real_sq, cv2.COLOR_BGR2GRAY), (3, 3), 0), 45, 125)
        ren_edges = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(ren_on_studio, cv2.COLOR_BGR2GRAY), (3, 3), 0), 45, 125)
        # Dilate slightly (3px tolerance ≈ 0.4mm) for edge-match F1 computation
        k3 = np.ones((5, 5), np.uint8)
        real_dil = cv2.dilate(real_edges, k3) > 0
        ren_dil = cv2.dilate(ren_edges, k3) > 0
        r_e = real_edges > 0
        g_e = ren_edges > 0

        prec = float((g_e & real_dil).sum()) / max(float(g_e.sum()), 1.0)
        rec = float((r_e & ren_dil).sum()) / max(float(r_e.sum()), 1.0)
        edge_f1 = round(2.0 * prec * rec / max(prec + rec, 1e-6), 4)

        edge_vis = np.full((tile, tile, 3), 18, dtype=np.uint8)
        edge_vis[r_e] = (55, 65, 240)       # BGR Red = Real Dalong edge
        edge_vis[g_e] = (240, 225, 50)      # BGR Cyan = 3D Render edge
        edge_vis[(r_e & ren_dil) | (g_e & real_dil)] = (255, 255, 255)  # White = Aligned!

        # Assemble 4-column row
        row_w = tile * 4 + 30
        row_h = tile + 38
        row_img = Image.new("RGB", (row_w, row_h), (16, 20, 28))
        draw = ImageDraw.Draw(row_img)
        draw.text((8, 10), f"{spec['label']} (REAL)", fill=(235, 240, 248), font=font_hdr)
        draw.text((tile + 14, 10), "BLENDER NATIVE 3D", fill=(235, 240, 248), font=font_hdr)
        draw.text((tile * 2 + 20, 10), "50% X-RAY DIRECT OVERLAY", fill=(250, 210, 70), font=font_hdr)
        draw.text((tile * 3 + 26, 10), f"EDGE DIFF | F1={edge_f1:.2f} (W=Match)", fill=(120, 240, 255), font=font_sub)

        for idx_col, bgr_tile in enumerate((real_sq, ren_on_studio, xray, edge_vis)):
            rgb_tile = Image.fromarray(cv2.cvtColor(bgr_tile, cv2.COLOR_BGR2RGB))
            row_img.paste(rgb_tile, (6 + idx_col * (tile + 6), 34))

        rows_pil.append(row_img)
        metrics_by_view[spec["key"]] = {
            "edge_precision": round(prec, 4),
            "edge_recall": round(rec, 4),
            "edge_f1": edge_f1,
        }

    sheet_path = renders_dir / "projection_overlay.png"
    if rows_pil:
        total_w = rows_pil[0].width
        total_h = sum(r.height for r in rows_pil) + 42
        sheet = Image.new("RGB", (total_w, total_h), (12, 16, 24))
        sdraw = ImageDraw.Draw(sheet)
        mean_f1 = round(sum(v["edge_f1"] for v in metrics_by_view.values()) / max(len(metrics_by_view), 1), 4)
        sdraw.text(
            (12, 11),
            f"2D PROJECTION <-> 3D DIRECT OVERLAY LOOP  |  {kit_name}  |  Mean Edge-F1 = {mean_f1:.2f}",
            fill=(255, 255, 255),
            font=font_hdr,
        )
        y_off = 40
        for r in rows_pil:
            sheet.paste(r, (0, y_off))
            y_off += r.height
        sheet.save(sheet_path)
    else:
        mean_f1 = 0.0

    report = {
        "kit_name": kit_name,
        "mean_edge_f1": mean_f1,
        "views": metrics_by_view,
        "overlay_sheet": sheet_path.as_posix() if rows_pil else None,
    }
    (out_dir / "projection_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
