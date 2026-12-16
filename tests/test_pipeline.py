"""Automated verification test suite for Gunpla Inverse."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.ingest.dalong_scraper import (
    classify_info_image,
    parse_dalong_url,
    parse_info_html,
)
from src.schema.models import load_and_resolve_blueprint

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_parse_dalong_urls_all_grades() -> None:
    assert parse_dalong_url("https://www.dalong.net/reviews/hg/h191/h191_i.htm") == ("hg", "h191")
    assert parse_dalong_url("https://www.dalong.net/reviews/hg/h21/h21_p.htm") == ("hg", "h21")
    assert parse_dalong_url("https://www.dalong.net/reviews/rg/rg01/rg01_i_e.htm") == ("rg", "rg01")
    assert parse_dalong_url("https://www.dalong.net/reviews/mg/m163/m163_p.htm") == ("mg", "m163")
    assert parse_dalong_url("https://www.dalong.net/reviews/pg/p16/p16_i.htm") == ("pg", "p16")
    with pytest.raises(ValueError):
        parse_dalong_url("https://example.com/not-dalong")


def test_classify_info_images_legacy_and_modern() -> None:
    assert classify_info_image("p/h191_m0005.JPG", "m", "h191") == "manual_pages"
    assert classify_info_image("p/h21_m0002.jpg", "m", "h21") == "manual_pages"
    assert classify_info_image("p/h191_j_head.jpg", "pa", "h191") == "part_layout_photos"
    assert classify_info_image("p/h191_r01.jpg", "r", "h191") == "runner_photos"
    assert classify_info_image("p/h21_runner.jpg", "r", "h21") == "runner_photos"
    assert classify_info_image("p/h21_sm0001.jpg", "m", "h21") == "special_book_pages"
    assert classify_info_image("p/h191_box.jpg", "bo", "h191") == "box_open_photos"


def test_parse_info_html_extracts_sections() -> None:
    sample_html = """
    <html><body>
      <h1 class="kit-name">RX-78-2 Test</h1>
      <div class="product-image"><img src="p/h191.jpg" alt="Boxart"></div>
      <section id="m">
        <a href="p/h191_m0001.JPG" data-caption="Manual 1"><img src="th/s_h191_m0001.JPG"></a>
      </section>
      <section id="r">
        <a href="p/h191_r01.jpg" data-caption="Runner A"><img src="th/s_h191_r01.jpg"></a>
      </section>
      <section id="pa">
        <a href="p/h191_j_head.jpg" data-caption="Head"><img src="th/s_h191_j_head.jpg"></a>
      </section>
    </body></html>
    """
    parsed = parse_info_html(sample_html, "https://www.dalong.net/reviews/hg/h191/", "h191")
    assert parsed["kit_name"] == "RX-78-2 Test"
    cats = {cat for cat, _, _ in parsed["images"]}
    assert {"boxart", "manual_pages", "runner_photos", "part_layout_photos"}.issubset(cats)


def test_h191_head_blueprint_schema_and_library_resolution() -> None:
    bp_path = REPO_ROOT / "data" / "kits" / "hg" / "h191" / "head.json"
    bp = load_and_resolve_blueprint(bp_path, library_root=REPO_ROOT / "data" / "library")
    assert bp.kit_meta.grade == "hg"
    assert bp.kit_meta.kit_id == "h191"
    assert len(bp.parts) == 8
    assert len(bp.runners) == 3
    assert len(bp.assembly_steps) == 7

    # Verify PC-1 resolved from shared PC-002 polycap library
    pc1 = next(p for p in bp.parts if p.part_id == "PC-1")
    assert len(pc1.geometry_ops) >= 4
    assert any(c.id == "neck_ball_top" for c in pc1.connectors)

    # Verify shared materials merged
    assert "ps_white" in bp.materials
    assert "clear_yellow" in bp.materials
    assert "pe_polycap_grey" in bp.materials


def test_h191_build_outputs_and_validation_report() -> None:
    out_dir = REPO_ROOT / "outputs" / "hg" / "h191"
    report_path = out_dir / "validation_report.json"
    assert report_path.exists(), "Run build_kit before asserting build outputs"

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["all_passed"] is True, f"Validation failed: {report}"
    assert report["checks"]["topology"]["passed"] is True
    assert report["checks"]["scale_bbox"]["passed"] is True
    assert report["checks"]["connector_alignment"]["passed"] is True
    assert report["checks"]["runner_gates"]["passed"] is True
    assert report["checks"]["rigid_kinematics"]["passed"] is True

    # Verify all 3 target application deliverables exist and are non-empty
    assert (out_dir / "head.blend").stat().st_size > 10_000
    assert (out_dir / "head.glb").stat().st_size > 5_000
    assert (out_dir / "web_manifest.json").stat().st_size > 500
    assert (out_dir / "video_script.json").stat().st_size > 500
    assert (out_dir / "renders" / "01_runners_top.png").exists()
    assert (out_dir / "renders" / "02_exploded_iso.png").exists()
    assert (out_dir / "renders" / "03_assembled_front_iso.png").exists()
    assert (out_dir / "renders" / "04_assembled_rear_iso.png").exists()
    assert (out_dir / "renders" / "05_rig_posed.png").exists()
    assert (out_dir / "renders" / "fidelity_comparison.png").exists()
    assert (out_dir / "head_manual.mp4").stat().st_size > 10_000

    fid_path = out_dir / "fidelity_report.json"
    assert fid_path.exists()
    fid = json.loads(fid_path.read_text(encoding="utf-8"))
    assert fid["blade_sharpness"]["passed"] is True
    assert fid["views"]["front_iso"]["silhouette_iou"] >= 0.50


def test_h191_full_blueprint_schema_and_build_outputs() -> None:
    bp_path = REPO_ROOT / "data" / "kits" / "hg" / "h191" / "full.json"
    bp = load_and_resolve_blueprint(bp_path, library_root=REPO_ROOT / "data" / "library")
    assert bp.kit_meta.sub_assembly == "full"
    assert len(bp.parts) == 141
    assert len(bp.runners) == 5
    assert len(bp.assembly_steps) == 125

    out_dir = REPO_ROOT / "outputs" / "hg" / "h191" / "full"
    report_path = out_dir / "validation_report.json"
    assert report_path.exists(), "Run full-body build_kit before asserting full outputs"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["all_passed"] is True, f"Full-body validation failed: {report}"
    assert report["checks"]["manual_bom_1to1"]["passed"] is True
    assert set(range(1, 11)).issubset(set(report["checks"]["manual_bom_1to1"]["major_steps_present"]))
    assert report["checks"]["rigid_kinematics"]["joint_count"] == 14
    assert report["checks"]["rigid_kinematics"]["max_part_drift_mm"] < 0.05

    assert (out_dir / "full.blend").stat().st_size > 10_000
    assert (out_dir / "full.glb").stat().st_size > 10_000
    assert (out_dir / "web_manifest.json").stat().st_size > 1_000
    assert (out_dir / "video_script.json").stat().st_size > 1_000
    assert (out_dir / "renders" / "projection_overlay.png").exists()
    assert (out_dir / "renders" / "runner_projection_overlay.png").exists()
    rproj = json.loads((out_dir / "runner_projection_report.json").read_text(encoding="utf-8"))
    assert rproj["mean_manual_cad_iou"] >= 0.45
    assert rproj["mean_manual_cad_edge_f1"] >= 0.85
    assert (out_dir / "full_manual.mp4").stat().st_size > 20_000
    assert (out_dir / "full_manual.webp").stat().st_size > 20_000
    assert (out_dir / "parts_showcase.mp4").stat().st_size > 20_000
    assert (out_dir / "parts_showcase.webp").stat().st_size > 20_000
    assert len(list((out_dir / "chapters").glob("step_*.mp4"))) == 10
    assert len(list((out_dir / "part_videos").glob("runner_*_parts.mp4"))) == 5
