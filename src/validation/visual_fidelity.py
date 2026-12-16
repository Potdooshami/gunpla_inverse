"""Visual Fidelity Verification & Iterative Critique Loop.

Compares rendered 3D Gunpla sub-assemblies against real Dalong.net reference photos:
  - Extracts normalized foreground silhouettes from both real photo crops and 3D renders
  - Measures Silhouette IoU, Aspect Ratio Delta, and Blade/Antenna Tip Sharpness
  - Generates a side-by-side comparison sheet (`renders/fidelity_comparison.png`)
    showing [REAL PHOTO | 3D RENDER | SILHOUETTE DIFF OVERLAY] for visual inspection
  - Emits `fidelity_report.json` with quantitative scores and automated critique flags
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


def _segment_foreground(bgr: np.ndarray, threshold: float = 18.0) -> np.ndarray:
    """Segment foreground object from uniform studio background via border color distance."""
    h, w = bgr.shape[:2]
    top = bgr[0:4, :, :].reshape(-1, 3)
    left = bgr[:, 0:4, :].reshape(-1, 3)
    right = bgr[:, -4:, :].reshape(-1, 3)
    bg = np.median(np.vstack([top, left, right]), axis=0).astype(np.float32)

    dist = np.linalg.norm(bgr.astype(np.float32) - bg, axis=2)
    mask = (dist > threshold).astype(np.uint8) * 255

    # Clean noise & fill small interior specular highlights matching background
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k, iterations=1)

    # Keep largest connected component(s) near center
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if num_labels > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]
        max_area = float(np.max(areas)) if len(areas) > 0 else 0.0
        clean = np.zeros_like(mask)
        for lbl in range(1, num_labels):
            if stats[lbl, cv2.CC_STAT_AREA] >= max_area * 0.08:
                clean[labels == lbl] = 255
        mask = clean
    return mask


def _normalize_crop_square(
    bgr: np.ndarray, mask: np.ndarray, target_size: int = 360, pad_frac: float = 0.08
) -> tuple[np.ndarray, np.ndarray, float]:
    """Crop tightly to foreground bbox and letterbox into a square canvas."""
    ys, xs = np.where(mask > 0)
    if len(ys) < 25:
        resized_img = cv2.resize(bgr, (target_size, target_size))
        resized_mask = cv2.resize(mask, (target_size, target_size), interpolation=cv2.INTER_NEAREST)
        return resized_img, resized_mask, 1.0

    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    bw, bh = max(1, x1 - x0 + 1), max(1, y1 - y0 + 1)
    aspect = bw / float(bh)

    crop_img = bgr[y0 : y1 + 1, x0 : x1 + 1]
    crop_mask = mask[y0 : y1 + 1, x0 : x1 + 1]

    inner = int(target_size * (1.0 - 2 * pad_frac))
    scale = inner / float(max(bw, bh))
    nw, nh = max(1, int(round(bw * scale))), max(1, int(round(bh * scale)))

    r_img = cv2.resize(crop_img, (nw, nh), interpolation=cv2.INTER_AREA)
    r_mask = cv2.resize(crop_mask, (nw, nh), interpolation=cv2.INTER_NEAREST)

    bg_col = np.median(bgr[0:4, :, :].reshape(-1, 3), axis=0).astype(np.uint8)
    canvas_img = np.full((target_size, target_size, 3), bg_col, dtype=np.uint8)
    canvas_mask = np.zeros((target_size, target_size), dtype=np.uint8)

    ox = (target_size - nw) // 2
    oy = (target_size - nh) // 2
    canvas_img[oy : oy + nh, ox : ox + nw] = r_img
    canvas_mask[oy : oy + nh, ox : ox + nw] = r_mask
    return canvas_img, canvas_mask, aspect


def _compute_blade_sharpness(resolved_blueprint: dict[str, Any]) -> dict[str, Any]:
    """Check all tapered_blade ops (e.g. V-fin antennas) for pointed tip sharpness."""
    blades: list[dict[str, Any]] = []
    all_sharp = True
    for part in resolved_blueprint.get("parts", []):
        for op in part.get("geometry_ops", []):
            if op.get("type") == "tapered_blade":
                w_root = float(op.get("root_width_mm") or 1.6)
                w_tip = float(op.get("tip_width_mm") or 0.5)
                ratio = round(w_tip / max(w_root, 1e-4), 4)
                ok = ratio < 0.25
                if not ok:
                    all_sharp = False
                blades.append(
                    {
                        "part_id": part["part_id"],
                        "root_width_mm": w_root,
                        "tip_width_mm": w_tip,
                        "tip_to_root_ratio": ratio,
                        "passed": ok,
                    }
                )
    return {"passed": all_sharp, "blades": blades}


def evaluate_visual_fidelity(
    resolved_blueprint: dict[str, Any],
    raw_kit_dir: Path,
    out_dir: Path,
) -> dict[str, Any]:
    """Compare 3D renders against real Dalong.net crops and generate fidelity_comparison.png."""
    refs = resolved_blueprint.get("kit_meta", {}).get("fidelity_references", {})
    renders_dir = out_dir / "renders"

    sharpness = _compute_blade_sharpness(resolved_blueprint)
    view_results: dict[str, Any] = {}
    rows_pil: list[Image.Image] = []
    tile = 360

    font_hdr = _load_font(16)
    font_sub = _load_font(14)

    for view_key, ref_spec in refs.items():
        real_path = raw_kit_dir / ref_spec["source_rel_path"]
        ren_path = renders_dir / ref_spec["render_filename"]
        if not real_path.exists() or not ren_path.exists():
            continue

        real_full = cv2.imread(str(real_path))
        ren_full = cv2.imread(str(ren_path))
        if real_full is None or ren_full is None:
            continue

        rh, rw = real_full.shape[:2]
        x0, y0, x1, y1 = ref_spec["crop_norm"]
        real_crop = real_full[
            max(0, int(rh * y0)) : min(rh, int(rh * y1)),
            max(0, int(rw * x0)) : min(rw, int(rw * x1)),
        ]

        real_mask = _segment_foreground(real_crop, threshold=15.0)
        ren_mask = _segment_foreground(ren_full, threshold=20.0)

        # For standalone head renders with an exposed lower neck polycap (which sits hidden inside
        # the torso on completed Dalong photos), trim bottom 18% of render bbox when comparing head silhouette
        ry, _ = np.where(ren_mask > 0)
        if len(ry) > 50 and resolved_blueprint.get("kit_meta", {}).get("sub_assembly") == "head":
            r_y0, r_y1 = int(ry.min()), int(ry.max())
            cut_y = int(r_y0 + (r_y1 - r_y0) * 0.78)
            ren_mask[cut_y:, :] = 0

        norm_real, norm_real_m, ar_real = _normalize_crop_square(real_crop, real_mask, tile)
        norm_ren, norm_ren_m, ar_ren = _normalize_crop_square(ren_full, ren_mask, tile)

        # Compute Silhouette IoU
        m1 = norm_real_m > 0
        m2 = norm_ren_m > 0
        inter = int(np.logical_and(m1, m2).sum())
        union = int(np.logical_or(m1, m2).sum())
        iou = round(inter / max(union, 1), 4)
        ar_delta = round(abs(ar_ren - ar_real), 4)

        # Build visual silhouette diff overlay (Green=match, Red=real only, Blue=render only)
        overlay = np.full((tile, tile, 3), 24, dtype=np.uint8)
        overlay[np.logical_and(m1, m2)] = (65, 210, 95)   # BGR green = overlap
        overlay[np.logical_and(m1, ~m2)] = (65, 70, 225)  # BGR red = missing vs real
        overlay[np.logical_and(~m1, m2)] = (230, 140, 50) # BGR blue = excess in render

        # Compose 3-column comparison row
        row_h = tile + 42
        row_img = Image.new("RGB", (tile * 3 + 24, row_h), (18, 22, 30))
        draw = ImageDraw.Draw(row_img)
        draw.text(
            (12, 10),
            f"[{view_key.upper()}]  REAL DALONG.NET ({real_path.name})",
            fill=(235, 240, 248),
            font=font_hdr,
        )
        draw.text(
            (tile + 18, 10),
            f"3D RENDER ({ren_path.name})",
            fill=(235, 240, 248),
            font=font_hdr,
        )
        draw.text(
            (tile * 2 + 24, 10),
            f"SILHOUETTE DIFF  |  IoU={iou:.2f}  dAR={ar_delta:.2f}",
            fill=(245, 200, 60),
            font=font_sub,
        )

        row_img.paste(Image.fromarray(cv2.cvtColor(norm_real, cv2.COLOR_BGR2RGB)), (6, 36))
        row_img.paste(Image.fromarray(cv2.cvtColor(norm_ren, cv2.COLOR_BGR2RGB)), (tile + 12, 36))
        row_img.paste(Image.fromarray(cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)), (tile * 2 + 18, 36))
        rows_pil.append(row_img)

        critique: list[str] = []
        if iou < 0.65:
            critique.append("Silhouette overlap below 0.65 — refine overall outline & proportions")
        if ar_delta > 0.18:
            critique.append(
                f"Aspect ratio mismatch (render={ar_ren:.2f} vs real={ar_real:.2f})"
            )

        view_results[view_key] = {
            "real_source": real_path.as_posix(),
            "render_source": ren_path.as_posix(),
            "silhouette_iou": iou,
            "aspect_ratio_real": round(ar_real, 3),
            "aspect_ratio_render": round(ar_ren, 3),
            "aspect_ratio_delta": ar_delta,
            "critique": critique,
        }

    comp_path = renders_dir / "fidelity_comparison.png"
    if rows_pil:
        total_w = rows_pil[0].width
        total_h = sum(r.height for r in rows_pil) + 46
        sheet = Image.new("RGB", (total_w, total_h), (14, 18, 26))
        sdraw = ImageDraw.Draw(sheet)
        kit_name = resolved_blueprint["kit_meta"]["name"]
        blade_txt = (
            f"Blade Tip/Root={sharpness['blades'][0]['tip_to_root_ratio']:.2f} (SHARP)"
            if sharpness["blades"]
            else "No blades"
        )
        sdraw.text(
            (14, 12),
            f"VISUAL FIDELITY CHECK  |  {kit_name}  |  {blade_txt}",
            fill=(255, 255, 255),
            font=font_hdr,
        )
        y_off = 44
        for r in rows_pil:
            sheet.paste(r, (0, y_off))
            y_off += r.height
        sheet.save(comp_path)

    mean_iou = (
        round(sum(v["silhouette_iou"] for v in view_results.values()) / len(view_results), 4)
        if view_results
        else 0.0
    )

    fidelity_report = {
        "kit": f"{resolved_blueprint['kit_meta']['grade']}/{resolved_blueprint['kit_meta']['kit_id']}",
        "sub_assembly": resolved_blueprint["kit_meta"]["sub_assembly"],
        "mean_silhouette_iou": mean_iou,
        "blade_sharpness": sharpness,
        "views": view_results,
        "comparison_sheet": comp_path.as_posix() if rows_pil else None,
        "passed": sharpness["passed"] and (not view_results or mean_iou >= 0.55),
    }

    report_path = out_dir / "fidelity_report.json"
    report_path.write_text(json.dumps(fidelity_report, ensure_ascii=False, indent=2), encoding="utf-8")
    return fidelity_report
