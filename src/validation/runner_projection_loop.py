"""Tier-1 Reference Verification Loop: 3D Orthographic Runner Projection vs
Bandai Manual Parts List (CAD Orthographic Projection) & Real Dalong.net Runner Photos.

Generates a 5-column visual diagnostic sheet (`renders/runner_projection_overlay.png`):
  Col 1: Bandai Manual Parts List CAD Projection (h191_m0005.JPG — Tier-1 0° CAD reference)
  Col 2: Real Dalong.net Runner Photo (h191_r01..r03.jpg — Tier-1 color & depth reference)
  Col 3: Blender 3D True Orthographic Projection (`runner_ortho_<id>.png`)
  Col 4: 50% X-Ray Direct Overlay (Manual CAD + 3D Ortho) + Silhouette IoU
  Col 5: 50% X-Ray Direct Overlay (Real Runner Photo + 3D Ortho) + Edge F1
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _extract_runner_fg_mask(rgb: np.ndarray, is_manual: bool = False) -> np.ndarray:
    """Segment runner rails & plastic parts from white/light-grey backdrop (handles white Runner B cleanly)."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if is_manual:
        # Manual scan is grey ink on bright white paper
        mask = (gray < 228).astype(np.uint8)
    else:
        # Real Dalong runner photo sits on uniform neutral light-grey paper (~190-220)
        bg = np.median(np.concatenate([rgb[0, :, :], rgb[-1, :, :], rgb[:, 0, :], rgb[:, -1, :]], axis=0), axis=0)
        diff = np.linalg.norm(rgb.astype(np.float32) - bg.astype(np.float32), axis=2)
        # Adaptive threshold: white plastic on light-grey backdrop has subtle luminance shift + crisp shadow edges!
        mask = (diff > 14.0).astype(np.uint8)
        if mask.mean() < 0.28:
            edges = cv2.Canny(gray, 24, 72)
            k_e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            mask = np.maximum(mask, (cv2.dilate(edges, k_e) > 0).astype(np.uint8))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    return mask


def _crop_tight_to_mask(rgb: np.ndarray, mask: np.ndarray, pad: int = 8) -> tuple[np.ndarray, np.ndarray]:
    ys, xs = np.where(mask > 0)
    if len(xs) < 20:
        return rgb, mask
    h, w = rgb.shape[:2]
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(w, int(xs.max()) + pad + 1)
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(h, int(ys.max()) + pad + 1)
    return rgb[y0:y1, x0:x1], mask[y0:y1, x0:x1]


def _fit_on_canvas(img: np.ndarray, mask: np.ndarray, size: tuple[int, int], bg_val: int = 242) -> tuple[np.ndarray, np.ndarray]:
    cw, ch = size
    ih, iw = img.shape[:2]
    scale = min((cw - 16) / max(iw, 1), (ch - 16) / max(ih, 1))
    nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
    r_img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    r_msk = cv2.resize(mask, (nw, nh), interpolation=cv2.INTER_NEAREST)
    canvas = np.full((ch, cw, 3), bg_val, dtype=np.uint8)
    cmask = np.zeros((ch, cw), dtype=np.uint8)
    x0 = (cw - nw) // 2
    y0 = (ch - nh) // 2
    canvas[y0 : y0 + nh, x0 : x0 + nw] = r_img
    cmask[y0 : y0 + nh, x0 : x0 + nw] = r_msk
    return canvas, cmask


def _compute_edge_f1(mask_ref: np.ndarray, mask_ren: np.ndarray, dilate_px: int = 4) -> float:
    e_ref = cv2.Canny((mask_ref * 255).astype(np.uint8), 50, 150) > 0
    e_ren = cv2.Canny((mask_ren * 255).astype(np.uint8), 50, 150) > 0
    if e_ref.sum() == 0 or e_ren.sum() == 0:
        return 0.0
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dilate_px * 2 + 1, dilate_px * 2 + 1))
    d_ref = cv2.dilate(e_ref.astype(np.uint8), k) > 0
    d_ren = cv2.dilate(e_ren.astype(np.uint8), k) > 0
    prec = float((e_ren & d_ref).sum()) / float(e_ren.sum())
    rec = float((e_ref & d_ren).sum()) / float(e_ref.sum())
    return (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0


def _prepare_h191_runner_crops(raw_kit_dir: Path, ref_dir: Path) -> dict[str, dict[str, Path]]:
    """Extract calibrated crops of Bandai Manual Parts List (m0005) & Real Runner Photos (r01..r03)."""
    ref_dir.mkdir(parents=True, exist_ok=True)
    result: dict[str, dict[str, Path]] = {}

    m5_path = raw_kit_dir / "manual" / "h191_m0005.JPG"
    manual_crops = {
        "A": (0.015, 0.392, 0.235, 0.562),
        "B": (0.280, 0.392, 0.588, 0.558),
        "C": (0.628, 0.392, 0.960, 0.548),
        "PC-002": (0.825, 0.588, 0.915, 0.675),
        "SB-13": (0.608, 0.592, 0.790, 0.640),
    }
    if m5_path.exists():
        m5 = Image.open(m5_path).convert("RGB")
        mw, mh = m5.size
        for rid, (x0, y0, x1, y1) in manual_crops.items():
            p = ref_dir / f"manual_{rid}.png"
            m5.crop((int(x0 * mw), int(y0 * mh), int(x1 * mw), int(y1 * mh))).save(p)
            result.setdefault(rid, {})["manual"] = p

    # Real runner photos (note: real PC-002 and SB-13 in r01 are rotated 180° relative to manual Parts List!)
    real_specs = [
        ("A", raw_kit_dir / "runners" / "h191_r01.jpg", (0.025, 0.095, 0.710, 0.968), 0),
        ("PC-002", raw_kit_dir / "runners" / "h191_r01.jpg", (0.728, 0.258, 0.955, 0.715), 180),
        ("SB-13", raw_kit_dir / "runners" / "h191_r01.jpg", (0.415, 0.015, 0.870, 0.205), 180),
        ("B", raw_kit_dir / "runners" / "h191_r02.jpg", (0.020, 0.020, 0.962, 0.980), 0),
        ("C", raw_kit_dir / "runners" / "h191_r03.jpg", (0.012, 0.032, 0.972, 0.972), 0),
    ]
    for rid, src, (x0, y0, x1, y1), rot in real_specs:
        if src.exists():
            im = Image.open(src).convert("RGB")
            w, h = im.size
            cr = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
            if rot:
                cr = cr.rotate(rot, expand=True)
            p = ref_dir / f"real_{rid}.png"
            cr.save(p)
            result.setdefault(rid, {})["real"] = p
    return result


def evaluate_runner_projection_overlay(
    blueprint: dict[str, Any],
    raw_kit_dir: Path,
    processed_kit_dir: Path,
    out_dir: Path,
) -> dict[str, Any]:
    """Overlay 3D orthographic runner renders onto BOTH Bandai Manual CAD diagrams AND Real Runner Photos."""
    ref_dir = processed_kit_dir / "runner_refs"
    refs = _prepare_h191_runner_crops(raw_kit_dir, ref_dir)
    renders_dir = out_dir / "renders"

    cell_w, cell_h = 340, 290
    header_h = 46
    row_hdr_h = 28
    font_hdr = _load_font(17)
    font_sub = _load_font(13)

    runner_ids = [r["runner_id"] for r in blueprint.get("runners", [])]
    rows_data: list[tuple[str, list[tuple[str, np.ndarray]]]] = []
    metrics: dict[str, Any] = {}

    for rid in runner_ids:
        ren_path = renders_dir / f"runner_ortho_{rid}.png"
        if not ren_path.exists():
            continue
        ren_rgba = np.array(Image.open(ren_path).convert("RGBA"))
        ren_alpha = (ren_rgba[:, :, 3] > 20).astype(np.uint8)
        ren_rgb = ren_rgba[:, :, :3].copy()
        ren_rgb[ren_alpha == 0] = 242

        # Compute tight crop coordinates once so parts-only mask aligns pixel-for-pixel with full runner!
        ys, xs = np.where(ren_alpha > 0)
        h_r, w_r = ren_rgb.shape[:2]
        if len(xs) >= 20:
            rx0, rx1 = max(0, int(xs.min()) - 6), min(w_r, int(xs.max()) + 7)
            ry0, ry1 = max(0, int(ys.min()) - 6), min(h_r, int(ys.max()) + 7)
        else:
            rx0, ry0, rx1, ry1 = 0, 0, w_r, h_r
        ren_crop, ren_mask = ren_rgb[ry0:ry1, rx0:rx1], ren_alpha[ry0:ry1, rx0:rx1]
        ren_fit, ren_mfit = _fit_on_canvas(ren_crop, ren_mask, (cell_w, cell_h), bg_val=242)

        # Optional Parts-Only orthographic mask for honest part-hit precision against manual CAD!
        parts_path = renders_dir / f"runner_parts_ortho_{rid}.png"
        if parts_path.exists():
            p_rgba = np.array(Image.open(parts_path).convert("RGBA"))
            p_alpha = (p_rgba[:, :, 3] > 20).astype(np.uint8)
            _, p_mfit = _fit_on_canvas(ren_crop, p_alpha[ry0:ry1, rx0:rx1], (cell_w, cell_h), bg_val=242)
        else:
            p_mfit = ren_mfit

        # Tint 3D parts subtly in cyan-blue for high-contrast overlay against grey manual CAD!
        ren_tint = ren_fit.copy().astype(np.float32)
        fg_idx = ren_mfit > 0
        ren_tint[fg_idx, 0] = ren_tint[fg_idx, 0] * 0.45 + 15.0
        ren_tint[fg_idx, 1] = ren_tint[fg_idx, 1] * 0.80 + 40.0
        ren_tint[fg_idx, 2] = np.minimum(255.0, ren_tint[fg_idx, 2] * 0.85 + 95.0)
        ren_tint_u8 = np.clip(ren_tint, 0, 255).astype(np.uint8)

        man_path = refs.get(rid, {}).get("manual")
        real_path = refs.get(rid, {}).get("real")

        if man_path and man_path.exists():
            man_rgb = np.array(Image.open(man_path).convert("RGB"))
            man_msk = _extract_runner_fg_mask(man_rgb, is_manual=True)
            man_crop, man_cm = _crop_tight_to_mask(man_rgb, man_msk, pad=4)
            man_fit, man_mfit = _fit_on_canvas(man_crop, man_cm, (cell_w, cell_h), bg_val=246)
        else:
            man_fit = np.full((cell_h, cell_w, 3), 240, dtype=np.uint8)
            man_mfit = np.zeros((cell_h, cell_w), dtype=np.uint8)

        if real_path and real_path.exists():
            real_rgb = np.array(Image.open(real_path).convert("RGB"))
            real_msk = _extract_runner_fg_mask(real_rgb, is_manual=False)
            real_crop, real_cm = _crop_tight_to_mask(real_rgb, real_msk, pad=6)
            real_fit, real_mfit = _fit_on_canvas(real_crop, real_cm, (cell_w, cell_h), bg_val=232)
        else:
            real_fit = np.full((cell_h, cell_w, 3), 232, dtype=np.uint8)
            real_mfit = np.zeros((cell_h, cell_w), dtype=np.uint8)

        # Direct 50/50 X-Ray Overlays!
        ov_manual = cv2.addWeighted(man_fit, 0.52, ren_tint_u8, 0.48, 0)
        ov_real = cv2.addWeighted(real_fit, 0.50, ren_fit, 0.50, 0)

        # Compute IoU, Parts-Only Hit Precision, & Edge-F1 against both Tier-1 references!
        inter_m = float((man_mfit & ren_mfit).sum())
        union_m = float((man_mfit | ren_mfit).sum()) or 1.0
        iou_man = round(inter_m / union_m, 4)
        f1_man = round(_compute_edge_f1(man_mfit, ren_mfit, dilate_px=5), 4)
        p_hit_man = round(float((man_mfit & p_mfit).sum()) / max(float(p_mfit.sum()), 1.0), 4)

        inter_r = float((real_mfit & ren_mfit).sum())
        union_r = float((real_mfit | ren_mfit).sum()) or 1.0
        iou_real = round(inter_r / union_r, 4)
        f1_real = round(_compute_edge_f1(real_mfit, ren_mfit, dilate_px=5), 4)
        p_hit_real = round(float((real_mfit & p_mfit).sum()) / max(float(p_mfit.sum()), 1.0), 4)

        metrics[rid] = {
            "manual_cad_iou": iou_man,
            "manual_cad_edge_f1": f1_man,
            "parts_hit_manual_precision": p_hit_man,
            "real_photo_iou": iou_real,
            "real_photo_edge_f1": f1_real,
            "parts_hit_real_precision": p_hit_real,
        }
        rows_data.append(
            (
                rid,
                [
                    (f"RUNNER {rid} — MANUAL CAD (m0005)", man_fit),
                    (f"RUNNER {rid} — REAL PHOTO (Dalong)", real_fit),
                    (f"RUNNER {rid} — BLENDER 3D ORTHO", ren_fit),
                    (f"MANUAL+3D (IoU={iou_man:.2f}, F1={f1_man:.2f}, PHit={p_hit_man:.2f})", ov_manual),
                    (f"REAL+3D (IoU={iou_real:.2f}, F1={f1_real:.2f}, PHit={p_hit_real:.2f})", ov_real),
                ],
            )
        )

    if not rows_data:
        return {"mean_manual_f1": 0.0, "mean_real_f1": 0.0, "runners": {}, "overlay_sheet": ""}

    mean_man_f1 = round(sum(m["manual_cad_edge_f1"] for m in metrics.values()) / len(metrics), 4)
    mean_real_f1 = round(sum(m["real_photo_edge_f1"] for m in metrics.values()) / len(metrics), 4)
    mean_man_iou = round(sum(m["manual_cad_iou"] for m in metrics.values()) / len(metrics), 4)

    n_cols = 5
    n_rows = len(rows_data)
    sheet_w = n_cols * cell_w + (n_cols + 1) * 6
    sheet_h = header_h + n_rows * (row_hdr_h + cell_h + 6) + 8
    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 22, 30))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (14, 12),
        f"TIER-1 RUNNER ORTHOGRAPHIC PROJECTION LOOP | {blueprint['kit_meta']['name']} | "
        f"Mean Manual Edge-F1={mean_man_f1:.2f} | Mean Real Edge-F1={mean_real_f1:.2f}",
        fill=(242, 246, 252),
        font=font_hdr,
    )

    for r_idx, (rid, panels) in enumerate(rows_data):
        y_top = header_h + r_idx * (row_hdr_h + cell_h + 6)
        for c_idx, (title, arr) in enumerate(panels):
            x_left = 6 + c_idx * (cell_w + 6)
            col_txt = (245, 200, 65) if c_idx == 3 else ((110, 225, 255) if c_idx == 4 else (225, 232, 242))
            draw.text((x_left + 4, y_top + 6), title, fill=col_txt, font=font_sub)
            sheet.paste(Image.fromarray(arr), (x_left, y_top + row_hdr_h))

    out_png = renders_dir / "runner_projection_overlay.png"
    sheet.save(out_png)

    report = {
        "kit_id": f"{blueprint['kit_meta']['grade']}/{blueprint['kit_meta']['kit_id']}",
        "mean_manual_cad_iou": mean_man_iou,
        "mean_manual_cad_edge_f1": mean_man_f1,
        "mean_real_photo_edge_f1": mean_real_f1,
        "runners": metrics,
        "overlay_sheet": out_png.as_posix(),
    }
    (out_dir / "runner_projection_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return report
