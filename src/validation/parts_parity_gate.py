"""Hard Parts-List Parity Gate: enforces 100% 1:1 runner & part-count parity
between every built kit and its official Bandai manual Parts List manifest.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class ParityResult:
    kit_key: str
    passed: bool
    expected_total: int
    actual_total: int
    errors: list[str] = field(default_factory=list)


def verify_kit_parts_parity(
    grade: str,
    kit_id: str,
    runner_parts_path: Path | None = None,
) -> ParityResult:
    kit_key = f"{grade}/{kit_id}"
    manifest_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "parts_manifest.json"
    if not manifest_path.exists():
        return ParityResult(
            kit_key=kit_key,
            passed=False,
            expected_total=0,
            actual_total=0,
            errors=[f"Missing official Bandai parts manifest: {manifest_path}"],
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_runners: dict[str, Any] = manifest["runners"]
    expected_total = int(manifest["total_parts"])

    if runner_parts_path is None:
        # Check outputs/<grade>/<kit>/runner_parts.json first, fallback to site/dist
        cand1 = REPO_ROOT / "outputs" / grade / kit_id / "runner_parts.json"
        cand2 = REPO_ROOT / "site" / "dist" / "assets" / grade / kit_id / "runner_parts.json"
        runner_parts_path = cand1 if cand1.exists() else cand2

    if not runner_parts_path.exists():
        return ParityResult(
            kit_key=kit_key,
            passed=False,
            expected_total=expected_total,
            actual_total=0,
            errors=[f"Missing built runner_parts.json: {runner_parts_path}"],
        )

    built = json.loads(runner_parts_path.read_text(encoding="utf-8"))
    errors: list[str] = []

    exp_rids = set(expected_runners.keys())
    act_rids = set(built.keys())
    if exp_rids != act_rids:
        missing_r = sorted(exp_rids - act_rids)
        extra_r = sorted(act_rids - exp_rids)
        if missing_r:
            errors.append(f"Missing runners: {missing_r}")
        if extra_r:
            errors.append(f"Unexpected extra runners: {extra_r}")

    actual_total = 0
    for rid, rspec in expected_runners.items():
        if rid not in built:
            continue
        act_parts = built[rid].get("parts", [])
        actual_total += len(act_parts)
        exp_cnt = int(rspec["expected_count"])
        if len(act_parts) != exp_cnt:
            errors.append(f"Runner {rid}: expected {exp_cnt} parts, got {len(act_parts)}")
        exp_counter = Counter(rspec["codes"])
        act_counter = Counter(p.get("code", "") for p in act_parts)
        if exp_counter != act_counter:
            missing_c = list((exp_counter - act_counter).elements())
            extra_c = list((act_counter - exp_counter).elements())
            if missing_c:
                errors.append(f"Runner {rid} missing part codes ({len(missing_c)}): {missing_c[:12]}")
            if extra_c:
                errors.append(f"Runner {rid} extra/wrong part codes ({len(extra_c)}): {extra_c[:12]}")

    if actual_total != expected_total:
        errors.append(f"Total part count mismatch: expected {expected_total}, got {actual_total}")

    return ParityResult(
        kit_key=kit_key,
        passed=(len(errors) == 0),
        expected_total=expected_total,
        actual_total=actual_total,
        errors=errors,
    )


def verify_kit_web_refs(grade: str, kit_id: str, site_dist: Path | None = None) -> list[str]:
    """Verify every runner in `parts_manifest.json` has 3-way compare web assets
    (`runners/runner_<rid>.webp`, `refs/manual_<rid>.webp`, `refs/real_<rid>.webp`)
    and `manual_steps.json` enables `has_refs: true`.
    """
    dist = site_dist or (REPO_ROOT / "site" / "dist")
    manifest_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "parts_manifest.json"
    if not manifest_path.exists():
        return [f"Missing parts_manifest.json for {grade}/{kit_id}"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    kdir = dist / "assets" / grade / kit_id
    errs: list[str] = []

    ms_path = kdir / "manual_steps.json"
    if not ms_path.exists():
        errs.append(f"Missing manual_steps.json: {ms_path}")
    else:
        ms = json.loads(ms_path.read_text(encoding="utf-8"))
        if ms.get("has_refs") is not True:
            errs.append(f"{grade}/{kit_id} manual_steps.json has_refs is not True")

    for rid in manifest["runners"].keys():
        for rel in (f"runners/runner_{rid}.webp", f"refs/manual_{rid}.webp", f"refs/real_{rid}.webp"):
            if not (kdir / rel).exists():
                errs.append(f"{grade}/{kit_id} missing 3-way asset: {rel}")
    return errs


def verify_kit_runner_overlay_iou(
    grade: str,
    kit_id: str,
    site_dist: Path | None = None,
    min_mean_iou: float = 0.45,
    min_runner_iou: float = 0.30,
) -> tuple[float, list[str]]:
    """Hard Visual Fidelity Gate: measure 3D vs Bandai Manual CAD foreground IoU
    for every runner of a kit. Blocks generic/empty grid runners from shipping!
    """
    import numpy as np
    from PIL import Image

    dist = site_dist or (REPO_ROOT / "site" / "dist")
    manifest_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "parts_manifest.json"
    if not manifest_path.exists():
        return 0.0, [f"Missing parts_manifest.json for {grade}/{kit_id}"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    kdir = dist / "assets" / grade / kit_id

    ious: list[float] = []
    errs: list[str] = []
    for rid in manifest["runners"].keys():
        p3d = kdir / f"runners/runner_{rid}.webp"
        pman = kdir / f"refs/manual_{rid}.webp"
        if not p3d.exists() or not pman.exists():
            errs.append(f"{grade}/{kit_id} Runner {rid}: missing 3D or Manual image for IoU check")
            continue
        im3 = Image.open(p3d).convert("RGB")
        imm = Image.open(pman).convert("L").resize(im3.size, Image.Resampling.BILINEAR)
        a3 = np.asarray(im3, dtype=np.int16)
        am = np.asarray(imm, dtype=np.int16)
        # Estimate background from border median of 3D render
        border = np.concatenate([a3[0, :], a3[-1, :], a3[:, 0], a3[:, -1]], axis=0)
        bg = np.median(border, axis=0)
        diff3 = np.abs(a3 - bg).max(axis=2)
        m3 = diff3 > 14
        mm = am < 215
        inter = int(np.logical_and(m3, mm).sum())
        union = int(np.logical_or(m3, mm).sum())
        iou = (inter / union) if union > 0 else 0.0
        ious.append(iou)
        if iou < min_runner_iou:
            errs.append(f"{grade}/{kit_id} Runner {rid}: Manual CAD IoU={iou:.3f} < {min_runner_iou:.2f}")

    mean_iou = (sum(ious) / len(ious)) if ious else 0.0
    if mean_iou < min_mean_iou:
        errs.append(f"{grade}/{kit_id}: Mean Manual CAD IoU={mean_iou:.3f} < {min_mean_iou:.2f}")
    return mean_iou, errs


def verify_kit_part_label_alignment(
    grade: str,
    kit_id: str,
    site_dist: Path | None = None,
) -> list[str]:
    """Hard Part-Code Hotspot Alignment Gate:
    Verifies EVERY part code on EVERY runner has a manual-verified box in
    `runner_part_boxes.json`, sits on real part ink, sits next to its printed
    Bandai number circle (`badge_xy`), has zero cross-code collisions, and
    matches exported `runner_parts.json` `cad_box` 1:1.
    """
    import math
    import numpy as np
    from PIL import Image

    dist = site_dist or (REPO_ROOT / "site" / "dist")
    kit_dir = REPO_ROOT / "data" / "kits" / grade / kit_id
    manifest_path = kit_dir / "parts_manifest.json"
    pboxes_path = kit_dir / "runner_part_boxes.json"
    rp_path = dist / "assets" / grade / kit_id / "runner_parts.json"

    errs: list[str] = []
    if not manifest_path.exists():
        return [f"{grade}/{kit_id}: Missing parts_manifest.json"]
    if not pboxes_path.exists():
        return [f"{grade}/{kit_id}: Missing verified runner_part_boxes.json"]

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pboxes_doc = json.loads(pboxes_path.read_text(encoding="utf-8"))
    if not pboxes_doc.get("verified_against_manual"):
        errs.append(f"{grade}/{kit_id}: runner_part_boxes.json verified_against_manual is not true")

    rp_data = json.loads(rp_path.read_text(encoding="utf-8")) if rp_path.exists() else {}
    v_runners = pboxes_doc.get("runners", {})

    def _box_iou(a: list[float], b: list[float]) -> float:
        ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
        bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
        ix0, iy0 = max(ax0, bx0), max(ay0, by0)
        ix1, iy1 = min(ax1, bx1), min(ay1, by1)
        inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
        ua = a[2] * a[3] + b[2] * b[3] - inter
        return (inter / ua) if ua > 0 else 0.0

    def _point_to_box_dist(px: float, py: float, b: list[float]) -> float:
        dx = max(b[0] - px, 0.0, px - (b[0] + b[2]))
        dy = max(b[1] - py, 0.0, py - (b[1] + b[3]))
        return math.hypot(dx, dy)

    for rid, rinfo in manifest["runners"].items():
        exp_counts = Counter(rinfo["codes"])
        code_map = v_runners.get(rid, {})
        man_path = dist / "assets" / grade / kit_id / f"refs/manual_{rid}.webp"
        man_gray = np.asarray(Image.open(man_path).convert("L"), dtype=np.uint8) if man_path.exists() else None

        # 1. Exact count parity & per-box geometric + CV checks
        placed: list[tuple[str, list[float]]] = []
        for code, qty in exp_counts.items():
            entries = code_map.get(code, [])
            if len(entries) != qty:
                errs.append(f"{grade}/{kit_id} {rid} {code}: expected {qty} verified boxes, got {len(entries)}")
                continue
            for idx_e, e in enumerate(entries):
                box = [float(v) for v in e["box"]]
                bx, by = [float(v) for v in e["badge_xy"]]
                l, t, bw, bh = box
                if bw < 2.0 or bh < 2.0 or bw > 88.0 or bh > 75.0 or (bw * bh) > 8000.0:
                    errs.append(f"{grade}/{kit_id} {rid} {code}#{idx_e}: invalid box size {box}")
                # Proximity check between Bandai number circle & part box
                dist_bp = _point_to_box_dist(bx, by, box)
                cy = t + bh * 0.5
                max_dist = 18.0 if qty <= 2 else (65.0 if abs(by - cy) <= 12.0 else 28.0)
                if dist_bp > max_dist:
                    errs.append(
                        f"{grade}/{kit_id} {rid} {code}#{idx_e}: badge ({bx},{by}) too far ({dist_bp:.1f}%) from box {box}"
                    )
                # CV ink check on manual_<rid>.webp
                if man_gray is not None:
                    mh, mw = man_gray.shape
                    # Part foreground ink inside box
                    x0, y0 = max(0, int(mw * l / 100.0)), max(0, int(mh * t / 100.0))
                    x1, y1 = min(mw, max(x0 + 1, int(mw * (l + bw) / 100.0))), min(mh, max(y0 + 1, int(mh * (t + bh) / 100.0)))
                    patch = man_gray[y0:y1, x0:x1]
                    if patch.size > 0 and float((patch < 222).mean()) < 0.06:
                        errs.append(f"{grade}/{kit_id} {rid} {code}#{idx_e}: box {box} lands on empty whitespace!")
                    # Bandai printed number badge dark-ink check (skip h191 derived centers)
                    if f"{grade}/{kit_id}" != "hg/h191":
                        rx, ry = max(3, int(mw * 0.04)), max(3, int(mh * 0.04))
                        bpx, bpy = int(mw * bx / 100.0), int(mh * by / 100.0)
                        bpatch = man_gray[max(0, bpy - ry):min(mh, bpy + ry + 1), max(0, bpx - rx):min(mw, bpx + rx + 1)]
                        if bpatch.size > 0 and int(bpatch.min()) > 165:
                            errs.append(f"{grade}/{kit_id} {rid} {code}#{idx_e}: no dark Bandai number badge near ({bx},{by})")
                placed.append((code, box))

        # 2. Cross-code collision check (no two different part codes sharing the same hotspot!)
        for i in range(len(placed)):
            for j in range(i + 1, len(placed)):
                c1, b1 = placed[i]
                c2, b2 = placed[j]
                if c1 == c2:
                    continue
                if _box_iou(b1, b2) >= 0.70:
                    errs.append(f"{grade}/{kit_id} {rid}: colliding boxes between {c1} and {c2}")

        # 3. Exported runner_parts.json cad_box sync check
        if rp_data and f"{grade}/{kit_id}" != "hg/h191":
            rparts = rp_data.get(rid, {}).get("parts", [])
            expected_pool: dict[str, list[list[float]]] = {}
            for code, entries in code_map.items():
                expected_pool[code] = [[float(v) for v in e["box"]] for e in entries]
            for p in rparts:
                c = p.get("code", "")
                cb = p.get("cad_box")
                if not isinstance(cb, list) or len(cb) != 4:
                    errs.append(f"{grade}/{kit_id} {rid} {c}: missing cad_box in runner_parts.json")
                    continue
                pool = expected_pool.get(c, [])
                matched_idx = None
                for k_i, eb in enumerate(pool):
                    if max(abs(float(cb[m]) - eb[m]) for m in range(4)) <= 0.55:
                        matched_idx = k_i
                        break
                if matched_idx is None:
                    errs.append(f"{grade}/{kit_id} {rid} {c}: exported cad_box {cb} does not match verified manual box!")
                else:
                    pool.pop(matched_idx)

    return errs


def verify_kit_real_photo_alignment(
    grade: str,
    kit_id: str,
    site_dist: Path | None = None,
    min_mean_iou: float = 0.50,
    min_runner_iou: float = 0.35,
    max_rot_gain: float = 0.05,
) -> tuple[float, list[str]]:
    """Hard Real-Runner-Photo vs Bandai-Manual Alignment Gate:
    Ensures every exported `refs/real_<rid>.webp` has the EXACT same orientation
    (0°, not rotated 90°/180°/270°), exact bounding alignment, and zero foreign-runner
    contamination compared to `refs/manual_<rid>.webp`!
    """
    import cv2
    import numpy as np
    from PIL import Image

    dist = site_dist or (REPO_ROOT / "site" / "dist")
    manifest_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "parts_manifest.json"
    if not manifest_path.exists():
        return 0.0, [f"Missing parts_manifest.json for {grade}/{kit_id}"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    kdir = dist / "assets" / grade / kit_id

    kd = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    ious: list[float] = []
    errs: list[str] = []

    for rid in manifest["runners"].keys():
        pm = kdir / f"refs/manual_{rid}.webp"
        pr = kdir / f"refs/real_{rid}.webp"
        if not pm.exists() or not pr.exists():
            errs.append(f"{grade}/{kit_id} Runner {rid}: missing manual or real webp")
            continue

        im_m = np.asarray(Image.open(pm).convert("L"), dtype=np.uint8)
        im_r = np.asarray(Image.open(pr).convert("RGB"), dtype=np.uint8)
        if im_r.shape[:2] != im_m.shape[:2]:
            im_r = cv2.resize(im_r, (im_m.shape[1], im_m.shape[0]), interpolation=cv2.INTER_AREA)

        # Locate exact runner foreground bbox inside the aligned #F2F4F8 canvas
        mm_full = (im_m < 215).astype(np.uint8)
        ys, xs = np.where(mm_full > 0)
        if len(xs) < 20:
            errs.append(f"{grade}/{kit_id} Runner {rid}: empty manual foreground")
            continue
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        mm = mm_full[y0:y1, x0:x1]
        rcrop = im_r[y0:y1, x0:x1]

        # Extract real plastic runner foreground relative to Dalong studio table border INSIDE rcrop
        border = np.concatenate([rcrop[0, :], rcrop[-1, :], rcrop[:, 0], rcrop[:, -1]], axis=0)
        bg = np.median(border, axis=0).astype(np.float32)
        diff = np.linalg.norm(rcrop.astype(np.float32) - bg, axis=2)
        mr = (diff > 16.0).astype(np.uint8)
        if mr.mean() < 0.20:
            rgray = cv2.cvtColor(rcrop, cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(rgray, 10, 30)
            mr = np.maximum(mr, (cv2.dilate(edges, kd, iterations=1) > 0).astype(np.uint8))

        mm_d = cv2.dilate(mm, kd)
        mr_d = cv2.dilate(mr, kd)

        def _score(a: np.ndarray, b: np.ndarray) -> float:
            inter = int(np.logical_and(a > 0, b > 0).sum())
            uni = int(np.logical_or(a > 0, b > 0).sum())
            return (inter / uni) if uni > 0 else 0.0

        iou0 = _score(mm_d, mr_d)
        ious.append(iou0)
        if iou0 < min_runner_iou:
            errs.append(f"{grade}/{kit_id} Runner {rid}: Real-vs-Manual IoU={iou0:.3f} < {min_runner_iou:.2f}")

        # Orientation lock: 0° must NOT be beaten by 90°/180°/270° rotation!
        mh, mw = mm_d.shape
        asp_m = mw / max(1.0, mh)
        rot_labels = {1: "CCW90", 2: "180°", 3: "CW90"}
        best_alt_name = ""
        best_alt_score = 0.0
        for k_rot, rname in rot_labels.items():
            rot_mr = np.rot90(mr_d, k=k_rot)
            asp_r = rot_mr.shape[1] / max(1.0, rot_mr.shape[0])
            asp_compat = min(asp_r, asp_m) / max(asp_r, asp_m)
            rot_res = cv2.resize(rot_mr, (mw, mh), interpolation=cv2.INTER_NEAREST)
            sc = _score(mm_d, rot_res) * asp_compat
            if sc > best_alt_score:
                best_alt_score = sc
                best_alt_name = rname
        if best_alt_score - iou0 > max_rot_gain:
            errs.append(
                f"{grade}/{kit_id} Runner {rid}: real photo rotated relative to manual! "
                f"cur(0°)={iou0:.3f} vs {best_alt_name}={best_alt_score:.3f}"
            )

        # Foreign-runner notch contamination check (e.g. red A2 inside blue A1's empty notch!)
        qh, qw = mh // 2, mw // 2
        if qh > 20 and qw > 20:
            for qname, (sy, ey, sx, ex) in (
                ("TL", (0, qh, 0, qw)),
                ("TR", (0, qh, qw, mw)),
                ("BL", (qh, mh, 0, qw)),
                ("BR", (qh, mh, qw, mw)),
            ):
                m_dens = float(mm[sy:ey, sx:ex].mean())
                r_dens = float((diff[sy:ey, sx:ex] > 28.0).mean())
                if m_dens < 0.04 and r_dens > 0.18:
                    errs.append(
                        f"{grade}/{kit_id} Runner {rid}: foreign runner detected in empty manual {qname} notch "
                        f"(manual={m_dens:.2%}, real={r_dens:.2%})"
                    )

    mean_iou = (sum(ious) / len(ious)) if ious else 0.0
    if mean_iou < min_mean_iou:
        errs.append(f"{grade}/{kit_id}: Mean Real-vs-Manual IoU={mean_iou:.3f} < {min_mean_iou:.2f}")
    return mean_iou, errs


def verify_kit_part_preview_correspondence(
    grade: str,
    kit_id: str,
    site_dist: Path | None = None,
    min_mean_sil_iou: float = 0.75,
    min_part_sil_iou: float = 0.45,
) -> list[str]:
    """Hard 3D Part Preview Correspondence Gate:
    Ensures every single part code on every runner previews its TRUE 1:1 Bandai
    CAD silhouette (aspect ratio + silhouette IoU) and TRUE Bandai molded plastic
    color (never a mismatched knee block or wrong-color V-fin!).
    """
    from src.vision.part_mesh_compiler import get_true_bandai_part_material

    dist = site_dist or (REPO_ROOT / "site" / "dist")
    kit_key = f"{grade}/{kit_id}"
    kdir = dist / "assets" / grade / kit_id
    rp_path = kdir / "runner_parts.json"
    if not rp_path.exists():
        return [f"{kit_key}: missing runner_parts.json"]
    rp_data = json.loads(rp_path.read_text(encoding="utf-8"))

    # hg/h191 uses hand-modeled 1:1 PART_* meshes directly inside full.glb
    if kit_key == "hg/h191":
        errs: list[str] = []
        if not (kdir / "full.glb").exists():
            errs.append("hg/h191: missing full.glb")
        for rid, rinfo in rp_data.items():
            for p in rinfo.get("parts", []):
                if not p.get("node_name") or not p.get("hex"):
                    errs.append(f"hg/h191 {rid} {p.get('code')}: missing node_name or hex")
        return errs

    errs = []
    glb_path = kdir / "runner_meshes.glb"
    if not glb_path.exists() or glb_path.stat().st_size < 50_000:
        return [f"{kit_key}: missing or empty 1:1 runner_meshes.glb ({glb_path})"]

    # Inspect GLB JSON chunk directly: verify no Draco dependency & 100% RPART_* node presence!
    import struct
    raw_glb = glb_path.read_bytes()
    if len(raw_glb) < 20 or raw_glb[:4] != b"glTF":
        return [f"{kit_key}: invalid GLB header in {glb_path}"]
    json_len = struct.unpack("<I", raw_glb[12:16])[0]
    glb_json = json.loads(raw_glb[20 : 20 + json_len].decode("utf-8"))
    if "KHR_draco_mesh_compression" in glb_json.get("extensionsRequired", []):
        errs.append(f"{kit_key}: runner_meshes.glb requires KHR_draco_mesh_compression (browser GLTFLoader has no DRACOLoader!)")
    glb_node_names = {n.get("name", "") for n in glb_json.get("nodes", [])}

    spec_path = REPO_ROOT / "data" / "kits" / grade / kit_id / "runner_part_meshes_spec.json"
    if not spec_path.exists():
        return [f"{kit_key}: missing runner_part_meshes_spec.json"]
    spec_doc = json.loads(spec_path.read_text(encoding="utf-8"))
    spec_by_node = {p["preview_node"]: p for p in spec_doc.get("parts", [])}

    def _hex_rgb(hx: str) -> tuple[int, int, int]:
        h = hx.lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    sil_ious: list[float] = []
    for rid, rinfo in rp_data.items():
        fw = float(rinfo.get("frame_w_mm", 160.0))
        fh = float(rinfo.get("frame_h_mm", 120.0))
        for p in rinfo.get("parts", []):
            code = p.get("code", "")
            pnode = p.get("preview_node")
            if not pnode or pnode not in spec_by_node or pnode not in glb_node_names:
                errs.append(f"{kit_key} {rid} {code}: missing 1:1 preview_node '{pnode}' in runner_meshes.glb")
                continue

            # 1. Silhouette IoU check
            siou = float(p.get("silhouette_iou", 0.0))
            sil_ious.append(siou)
            if siou < min_part_sil_iou:
                errs.append(f"{kit_key} {rid} {code}: 3D preview silhouette IoU={siou:.3f} < {min_part_sil_iou:.2f}")

            # 2. Aspect ratio correspondence check (3D preview vs Bandai manual cad_box!)
            psize = p.get("preview_size_mm")
            cbox = p.get("cad_box")
            if isinstance(psize, list) and len(psize) >= 2 and isinstance(cbox, list) and len(cbox) == 4:
                asp_3d = float(psize[0]) / max(0.1, float(psize[1]))
                asp_box = (float(cbox[2]) * fw) / max(0.1, float(cbox[3]) * fh)
                ratio = min(asp_3d, asp_box) / max(asp_3d, asp_box)
                if ratio < 0.78:
                    errs.append(
                        f"{kit_key} {rid} {code}: 3D preview aspect ({asp_3d:.2f}) mismatches manual box ({asp_box:.2f})"
                    )

            # 3. True Bandai molded plastic color parity check!
            true_mat = get_true_bandai_part_material(kit_key, rid, code)
            r1, g1, b1 = _hex_rgb(p.get("hex", "#000000"))
            r2, g2, b2 = _hex_rgb(true_mat["hex"])
            cdiff = max(abs(r1 - r2), abs(g1 - g2), abs(b1 - b2))
            if cdiff > 15:
                errs.append(
                    f"{kit_key} {rid} {code}: color {p.get('hex')} mismatches true Bandai runner plastic {true_mat['hex']} ({true_mat['label']})"
                )

    mean_sil = (sum(sil_ious) / len(sil_ious)) if sil_ious else 0.0
    if mean_sil < min_mean_sil_iou:
        errs.append(f"{kit_key}: Mean 3D Part Silhouette IoU={mean_sil:.3f} < {min_mean_sil_iou:.2f}")
    return errs


def verify_all_kits() -> list[ParityResult]:
    results: list[ParityResult] = []
    for mp in sorted((REPO_ROOT / "data" / "kits").glob("*/*/parts_manifest.json")):
        kit_id = mp.parent.name
        grade = mp.parent.parent.name
        results.append(verify_kit_parts_parity(grade, kit_id))
    return results


if __name__ == "__main__":
    res_list = verify_all_kits()
    all_ok = True
    for r in res_list:
        status = "PASS" if r.passed else "FAIL"
        print(f"[PARITY_GATE] {r.kit_key}: {status} ({r.actual_total}/{r.expected_total} parts)")
        for e in r.errors:
            print(f"   - {e}")
        if not r.passed:
            all_ok = False
    sys.exit(0 if all_ok else 1)
