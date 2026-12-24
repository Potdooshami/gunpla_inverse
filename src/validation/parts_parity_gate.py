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
