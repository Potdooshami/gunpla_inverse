"""Automated 1:1 Bandai Manual Parts-List Parity regression test for all kits."""

from __future__ import annotations

from src.validation.parts_parity_gate import (
    verify_all_kits,
    verify_kit_part_label_alignment,
    verify_kit_part_preview_correspondence,
    verify_kit_real_photo_alignment,
    verify_kit_runner_overlay_iou,
    verify_kit_web_refs,
)


def test_all_kits_match_official_bandai_parts_list() -> None:
    results = verify_all_kits()
    assert len(results) >= 1, "Expected at least hg/h191 published SPEC.md blueprint"
    failures = [f"{r.kit_key}: {r.errors}" for r in results if not r.passed]
    assert not failures, "Parts-List Parity Gate failed:\n" + "\n".join(failures)


def test_all_kits_have_3way_runner_compare_assets() -> None:
    results = verify_all_kits()
    ref_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        errs = verify_kit_web_refs(grade, kit_id)
        if errs:
            ref_failures.extend(errs)
    assert not ref_failures, "3-Way Runner Compare Gate failed:\n" + "\n".join(ref_failures)


def test_all_kits_pass_runner_visual_overlay_iou_gate() -> None:
    results = verify_all_kits()
    iou_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        mean_iou, errs = verify_kit_runner_overlay_iou(grade, kit_id)
        if errs:
            iou_failures.append(f"{r.kit_key} (mean IoU={mean_iou:.3f}): " + "; ".join(errs[:4]))
    assert not iou_failures, "Runner Visual Overlay IoU Gate failed:\n" + "\n".join(iou_failures)


def test_all_kits_pass_part_label_hotspot_alignment_gate() -> None:
    results = verify_all_kits()
    label_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        errs = verify_kit_part_label_alignment(grade, kit_id)
        if errs:
            label_failures.append(f"{r.kit_key}: " + "; ".join(errs[:5]))
    assert not label_failures, "Part-Label Hotspot Alignment Gate failed:\n" + "\n".join(label_failures)


def test_all_kits_pass_real_photo_manual_alignment_gate() -> None:
    results = verify_all_kits()
    real_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        mean_iou, errs = verify_kit_real_photo_alignment(grade, kit_id)
        if errs:
            real_failures.append(f"{r.kit_key} (mean IoU={mean_iou:.3f}): " + "; ".join(errs[:4]))
    assert not real_failures, "Real-Photo vs Manual Alignment Gate failed:\n" + "\n".join(real_failures)


def test_all_kits_pass_3d_part_preview_correspondence_gate() -> None:
    results = verify_all_kits()
    prev_failures = []
    for r in results:
        grade, kit_id = r.kit_key.split("/")
        errs = verify_kit_part_preview_correspondence(grade, kit_id)
        if errs:
            prev_failures.append(f"{r.kit_key}: " + "; ".join(errs[:4]))
    assert not prev_failures, "3D Part Preview Correspondence Gate failed:\n" + "\n".join(prev_failures)
