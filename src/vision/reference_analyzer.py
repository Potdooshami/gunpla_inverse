"""Universal Computer Vision reference analyzer for Dalong.net kits.

Performs:
1. Manual page panel segmentation (isolating runner maps and step diagrams)
2. Part-layout photo contour analysis (e.g., `j_head.jpg` loose part detection)
3. Scale calibration from canonical mobile suit height & grade scale (1/144, 1/100, 1/60)
4. Orthographic reference plate generation for Blender viewport alignment
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np

GRADE_SCALE_DENOM = {
    "hg": 144.0,
    "rg": 144.0,
    "eg": 144.0,
    "mg": 100.0,
    "fm": 100.0,
    "re": 100.0,
    "pg": 60.0,
    "sd": 144.0,
}


@dataclass
class DetectedPartRegion:
    index: int
    bbox_px: list[int]  # [x, y, w, h]
    area_px: float
    aspect_ratio: float
    estimated_w_mm: float
    estimated_h_mm: float
    crop_path: str


@dataclass
class ReferencePlate:
    name: str
    source_image: str
    plate_path: str
    width_px: int
    height_px: int
    physical_width_mm: float
    physical_height_mm: float
    projection: str = "FRONT"  # FRONT, SIDE, TOP, MANUAL


@dataclass
class CalibrationMetrics:
    grade: str
    kit_id: str
    scale_denom: float
    canonical_height_m: float
    target_kit_height_mm: float
    mm_per_pixel_review: float
    mm_per_pixel_part_layout: float
    plates: list[ReferencePlate] = field(default_factory=list)
    detected_sub_parts: dict[str, list[DetectedPartRegion]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def estimate_review_scale(review_img_path: Path, target_height_mm: float) -> float:
    """Estimate mm/px from a standing front review photo using foreground silhouette height."""
    img = cv2.imread(str(review_img_path))
    if img is None:
        return target_height_mm / 600.0

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # Dalong review photos typically use bright studio white/light-grey backdrops
    border_vals = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
    bg_median = float(np.median(border_vals))

    diff = np.abs(gray.astype(np.float32) - bg_median)
    mask = (diff > 22.0).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

    ys, xs = np.where(mask > 0)
    if len(ys) < 100:
        return target_height_mm / (h * 0.8)

    fg_height_px = float(np.percentile(ys, 99) - np.percentile(ys, 1))
    if fg_height_px < h * 0.25:
        fg_height_px = h * 0.80

    return round(target_height_mm / fg_height_px, 5)


def extract_manual_panels(
    manual_img_path: Path,
    out_dir: Path,
    prefix: str,
) -> list[ReferencePlate]:
    """Slice a Dalong manual scan into clean high-contrast reference plates."""
    img = cv2.imread(str(manual_img_path))
    if img is None:
        return []

    out_dir.mkdir(parents=True, exist_ok=True)
    h, w = img.shape[:2]

    # Save full normalized manual page plate
    full_path = out_dir / f"{prefix}_full.png"
    cv2.imwrite(str(full_path), img)
    plates = [
        ReferencePlate(
            name=f"{prefix}_full",
            source_image=manual_img_path.as_posix(),
            plate_path=full_path.as_posix(),
            width_px=w,
            height_px=h,
            physical_width_mm=148.0,  # Standard HG manual A5-ish width
            physical_height_mm=round(148.0 * (h / max(w, 1)), 2),
            projection="MANUAL",
        )
    ]

    # Detect major rectangular diagram blocks using inverted adaptive threshold
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 40, 140)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    dilated = cv2.dilate(edges, kernel, iterations=2)
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    min_area = (w * h) * 0.04
    boxes: list[tuple[int, int, int, int]] = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw * bh >= min_area and bw < w * 0.96 and bh < h * 0.96:
            boxes.append((x, y, bw, bh))

    # Sort top-to-bottom, left-to-right
    boxes.sort(key=lambda b: (b[1] // max(h // 4, 1), b[0]))
    for idx, (x, y, bw, bh) in enumerate(boxes[:6], start=1):
        pad = 8
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(w, x + bw + pad), min(h, y + bh + pad)
        crop = img[y0:y1, x0:x1]
        crop_path = out_dir / f"{prefix}_panel_{idx:02d}.png"
        cv2.imwrite(str(crop_path), crop)
        ch, cw = crop.shape[:2]
        plates.append(
            ReferencePlate(
                name=f"{prefix}_panel_{idx:02d}",
                source_image=manual_img_path.as_posix(),
                plate_path=crop_path.as_posix(),
                width_px=cw,
                height_px=ch,
                physical_width_mm=round(148.0 * (cw / max(w, 1)), 2),
                physical_height_mm=round(148.0 * (ch / max(w, 1)), 2),
                projection="MANUAL",
            )
        )

    return plates


def analyze_part_layout_photo(
    layout_img_path: Path,
    out_dir: Path,
    sub_name: str,
    mm_per_pixel: float,
) -> tuple[list[DetectedPartRegion], ReferencePlate | None]:
    """Detect individual loose parts from Dalong `#pa` sub-assembly photos (e.g. `j_head.jpg`)."""
    img = cv2.imread(str(layout_img_path))
    if img is None:
        return [], None

    out_dir.mkdir(parents=True, exist_ok=True)
    h, w = img.shape[:2]

    # Dalong `#pa` photos have a uniform light or dark matte background; segment by background diff
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    border_pixels = np.vstack(
        [
            img[0:10, :, :].reshape(-1, 3),
            img[-10:, :, :].reshape(-1, 3),
            img[:, 0:10, :].reshape(-1, 3),
            img[:, -10:, :].reshape(-1, 3),
        ]
    )
    bg_bgr = np.median(border_pixels, axis=0)
    dist = np.linalg.norm(img.astype(np.float32) - bg_bgr.astype(np.float32), axis=2)

    # Combine color distance and saturation contrast for white parts on light-grey backdrop
    sat_mask = (hsv[:, :, 1] > 35).astype(np.uint8)
    dist_mask = (dist > 24.0).astype(np.uint8)
    mask = np.clip(sat_mask | dist_mask, 0, 1).astype(np.uint8) * 255

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = (w * h) * 0.004

    annotated = img.copy()
    regions: list[DetectedPartRegion] = []
    valid_boxes: list[tuple[int, int, int, int, float]] = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw > w * 0.92 and bh > h * 0.92:
            continue
        valid_boxes.append((x, y, bw, bh, area))

    valid_boxes.sort(key=lambda b: (b[1] // max(h // 3, 1), b[0]))

    for idx, (x, y, bw, bh, area) in enumerate(valid_boxes, start=1):
        pad = 6
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(w, x + bw + pad), min(h, y + bh + pad)
        crop_path = out_dir / f"part_{sub_name}_{idx:02d}.png"
        cv2.imwrite(str(crop_path), img[y0:y1, x0:x1])

        cv2.rectangle(annotated, (x, y), (x + bw, y + bh), (0, 200, 80), 2)
        cv2.putText(
            annotated,
            f"P{idx}",
            (x, max(16, y - 4)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 140, 255),
            2,
        )
        regions.append(
            DetectedPartRegion(
                index=idx,
                bbox_px=[x, y, bw, bh],
                area_px=round(float(area), 1),
                aspect_ratio=round(bw / max(bh, 1), 3),
                estimated_w_mm=round(bw * mm_per_pixel, 2),
                estimated_h_mm=round(bh * mm_per_pixel, 2),
                crop_path=crop_path.as_posix(),
            )
        )

    annotated_path = out_dir / f"layout_{sub_name}_annotated.png"
    cv2.imwrite(str(annotated_path), annotated)

    plate = ReferencePlate(
        name=f"layout_{sub_name}",
        source_image=layout_img_path.as_posix(),
        plate_path=annotated_path.as_posix(),
        width_px=w,
        height_px=h,
        physical_width_mm=round(w * mm_per_pixel, 2),
        physical_height_mm=round(h * mm_per_pixel, 2),
        projection="TOP",
    )
    return regions, plate


def analyze_kit_references(
    grade: str,
    kit_id: str,
    canonical_height_m: float = 18.0,
    raw_root: Path = Path("data/raw"),
    processed_root: Path = Path("data/processed"),
) -> CalibrationMetrics:
    """Run full CV reference analysis on a scraped kit asset bundle."""
    grade = grade.lower()
    kit_id = kit_id.lower()
    index_path = raw_root / grade / kit_id / "asset_index.json"
    if not index_path.exists():
        raise FileNotFoundError(f"Asset index not found: {index_path}. Run scraper first.")

    asset_index = json.loads(index_path.read_text(encoding="utf-8"))
    out_root = processed_root / grade / kit_id
    plates_dir = out_root / "plates"
    plates_dir.mkdir(parents=True, exist_ok=True)

    scale_denom = GRADE_SCALE_DENOM.get(grade, 144.0)
    target_height_mm = round((canonical_height_m * 1000.0) / scale_denom, 2)

    # 1. Estimate review photo scale
    review_photos = asset_index.get("review_photos", [])
    if review_photos:
        mm_per_px_review = estimate_review_scale(
            Path(review_photos[0]["local_path"]), target_height_mm
        )
    else:
        mm_per_px_review = round(target_height_mm / 600.0, 5)

    # Macro close-up part layout photos typically span ~75-95mm across the horizontal frame
    mm_per_px_layout = round(85.0 / 600.0, 5)

    metrics = CalibrationMetrics(
        grade=grade,
        kit_id=kit_id,
        scale_denom=scale_denom,
        canonical_height_m=canonical_height_m,
        target_kit_height_mm=target_height_mm,
        mm_per_pixel_review=mm_per_px_review,
        mm_per_pixel_part_layout=mm_per_px_layout,
    )

    # 2. Extract manual page plates (focus on first 4 pages containing parts map & head/body steps)
    for page in asset_index.get("manual_pages", []):
        p = Path(page["local_path"])
        if p.exists():
            metrics.plates.extend(extract_manual_panels(p, plates_dir / "manual", p.stem))

    # 3. Copy runner photos as reference plates
    for runner in asset_index.get("runner_photos", []):
        p = Path(runner["local_path"])
        if p.exists():
            img = cv2.imread(str(p))
            if img is not None:
                rh, rw = img.shape[:2]
                dest = plates_dir / "runners" / f"{p.stem}.png"
                dest.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(dest), img)
                metrics.plates.append(
                    ReferencePlate(
                        name=f"runner_{p.stem}",
                        source_image=p.as_posix(),
                        plate_path=dest.as_posix(),
                        width_px=rw,
                        height_px=rh,
                        physical_width_mm=240.0,
                        physical_height_mm=round(240.0 * (rh / max(rw, 1)), 2),
                        projection="TOP",
                    )
                )

    # 4. Analyze dedicated per-subassembly part layout photos (`#pa`, e.g. `j_head.jpg`)
    for layout in asset_index.get("part_layout_photos", []):
        p = Path(layout["local_path"])
        if p.exists():
            # Infer sub-assembly name from filename e.g. h191_j_head -> head
            stem = p.stem.lower()
            sub_name = stem.split("_j_")[-1] if "_j_" in stem else stem
            img = cv2.imread(str(p))
            if img is not None:
                lw = img.shape[1]
                local_mm_per_px = round(85.0 / max(lw, 1), 5)
                regions, plate = analyze_part_layout_photo(
                    p, plates_dir / "parts" / sub_name, sub_name, local_mm_per_px
                )
                metrics.detected_sub_parts[sub_name] = regions
                if plate:
                    metrics.plates.append(plate)

    # 5. Add front review photo as orthographic reference plate
    if review_photos:
        p = Path(review_photos[0]["local_path"])
        if p.exists():
            img = cv2.imread(str(p))
            if img is not None:
                rh, rw = img.shape[:2]
                dest = plates_dir / "review_front.png"
                cv2.imwrite(str(dest), img)
                metrics.plates.append(
                    ReferencePlate(
                        name="review_front",
                        source_image=p.as_posix(),
                        plate_path=dest.as_posix(),
                        width_px=rw,
                        height_px=rh,
                        physical_width_mm=round(rw * mm_per_px_review, 2),
                        physical_height_mm=round(rh * mm_per_px_review, 2),
                        projection="FRONT",
                    )
                )

    out_json = out_root / "calibration_metrics.json"
    out_json.write_text(
        json.dumps(metrics.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze scraped Dalong.net references with CV")
    parser.add_argument("--grade", required=True)
    parser.add_argument("--kit", required=True)
    parser.add_argument("--height-m", type=float, default=18.0)
    args = parser.parse_args()

    m = analyze_kit_references(args.grade, args.kit, canonical_height_m=args.height_m)
    print(
        f"[OK] Calibrated {m.grade}/{m.kit_id}: target_height={m.target_kit_height_mm}mm, "
        f"review={m.mm_per_pixel_review}mm/px, plates={len(m.plates)}, "
        f"sub_part_groups={list(m.detected_sub_parts.keys())}"
    )


if __name__ == "__main__":
    main()
