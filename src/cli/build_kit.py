"""Unified CLI Orchestrator for Gunpla Inverse.

Usage:
    python -m src.cli.build_kit --url https://www.dalong.net/reviews/hg/h191/h191_i.htm --sub-assembly head
    python -m src.cli.build_kit --grade hg --kit h191 --sub-assembly head --skip-video
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from src.blender_gen.compat import find_blender_executable
from src.blender_gen.video_compositor import composite_manual_video
from src.ingest.dalong_scraper import parse_dalong_url, scrape_kit
from src.schema.models import load_and_resolve_blueprint
from src.validation.projection_loop import evaluate_2d_projection_overlay
from src.validation.runner_projection_loop import evaluate_runner_projection_overlay
from src.validation.visual_fidelity import evaluate_visual_fidelity
from src.vision.reference_analyzer import analyze_kit_references

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_pipeline(
    grade: str,
    kit_id: str,
    sub_assembly: str = "head",
    skip_scrape: bool = False,
    skip_vision: bool = False,
    skip_stills: bool = False,
    skip_video: bool = False,
    video_frame_step: int = 2,
) -> Path:
    grade = grade.lower()
    kit_id = kit_id.lower()

    blueprint_path = REPO_ROOT / "data" / "kits" / grade / kit_id / f"{sub_assembly}.json"
    if not blueprint_path.exists():
        raise FileNotFoundError(
            f"Blueprint not found: {blueprint_path}. "
            f"Create a declarative JSON blueprint for {grade}/{kit_id}/{sub_assembly}."
        )

    # 1. Stage 1: Scrape / verify Dalong.net cache
    raw_index = REPO_ROOT / "data" / "raw" / grade / kit_id / "asset_index.json"
    if not skip_scrape and not raw_index.exists():
        print(f"[1/5] Scraping Dalong.net assets for {grade}/{kit_id}...")
        scrape_kit(grade, kit_id, raw_root=REPO_ROOT / "data" / "raw", max_review_photos=12)
    else:
        print(f"[1/5] Using cached Dalong.net assets: {raw_index}")

    # 2. Stage 2: CV Reference Calibration
    cal_json = REPO_ROOT / "data" / "processed" / grade / kit_id / "calibration_metrics.json"
    if not skip_vision and raw_index.exists() and not cal_json.exists():
        print(f"[2/5] Running CV reference calibration for {grade}/{kit_id}...")
        analyze_kit_references(
            grade,
            kit_id,
            raw_root=REPO_ROOT / "data" / "raw",
            processed_root=REPO_ROOT / "data" / "processed",
        )
    else:
        print(f"[2/5] Using CV calibration: {cal_json if cal_json.exists() else 'none'}")

    # 3. Stage 3/4: Load, resolve shared Bandai library, and validate Pydantic schema
    print(f"[3/6] Validating & resolving blueprint {blueprint_path}...")
    resolved_bp = load_and_resolve_blueprint(blueprint_path, library_root=REPO_ROOT / "data" / "library")
    # Keep head in outputs/<grade>/<kit_id>/ for backwards compatibility; isolate full & other sub-assemblies
    if sub_assembly == "head":
        out_dir = REPO_ROOT / "outputs" / grade / kit_id
    else:
        out_dir = REPO_ROOT / "outputs" / grade / kit_id / sub_assembly
    out_dir.mkdir(parents=True, exist_ok=True)

    resolved_json_path = out_dir / f"{sub_assembly}_resolved.json"
    resolved_json_path.write_text(
        json.dumps(resolved_bp.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 4. Stage 5: Invoke Blender headlessly to compile, validate, export, and render
    blender_exe = find_blender_executable()
    blender_script = REPO_ROOT / "src" / "blender_gen" / "run_blender_build.py"
    cmd = [
        str(blender_exe),
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        str(blender_script),
        "--",
        "--resolved-blueprint",
        str(resolved_json_path),
        "--out-dir",
        str(out_dir),
        "--video-frame-step",
        str(video_frame_step),
    ]
    if cal_json.exists():
        cmd.extend(["--calibration-json", str(cal_json)])
    if skip_stills:
        cmd.append("--skip-stills")
    if skip_video:
        cmd.append("--skip-video")

    print(f"[4/5] Running Blender headless compiler ({blender_exe.name})...")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Blender build failed with exit code {proc.returncode}")

    # 5. Stage 6: Visual Fidelity Evaluation vs Real Dalong.net Reference Photos
    if not skip_stills:
        print("[5/6] Evaluating Visual Fidelity against Dalong.net reference photos...")
        fid = evaluate_visual_fidelity(
            resolved_bp.model_dump(),
            raw_kit_dir=REPO_ROOT / "data" / "raw" / grade / kit_id,
            out_dir=out_dir,
        )
        print(
            f"[FIDELITY] mean_iou={fid['mean_silhouette_iou']} | "
            f"blade_sharp={fid['blade_sharpness']['passed']} | "
            f"sheet={fid['comparison_sheet']}"
        )
        proj = evaluate_2d_projection_overlay(
            raw_kit_dir=REPO_ROOT / "data" / "raw" / grade / kit_id,
            out_dir=out_dir,
            kit_name=resolved_bp.kit_meta.name,
            sub_assembly=sub_assembly,
        )
        print(
            f"[2D_PROJECTION_LOOP] mean_edge_f1={proj['mean_edge_f1']} | "
            f"overlay_sheet={proj['overlay_sheet']}"
        )
        rproj = evaluate_runner_projection_overlay(
            blueprint=resolved_bp.model_dump(),
            raw_kit_dir=REPO_ROOT / "data" / "raw" / grade / kit_id,
            processed_kit_dir=REPO_ROOT / "data" / "processed" / grade / kit_id,
            out_dir=out_dir,
        )
        print(
            f"[TIER1_RUNNER_PROJECTION] mean_manual_f1={rproj['mean_manual_cad_edge_f1']} | "
            f"mean_real_f1={rproj['mean_real_photo_edge_f1']} | "
            f"overlay_sheet={rproj['overlay_sheet']}"
        )

    # 6. Stage 7: Composite HUD video manual MP4 + Chapter Videos + Part Showcase Videos
    if not skip_video:
        print("[6/6] Compositing Gunpla Video Instruction Manual (MP4 + Chapters + Part Videos)...")
        mp4_path = composite_manual_video(
            out_dir,
            sub_assembly=sub_assembly,
            fps=30,
            frame_step=video_frame_step,
            blueprint=resolved_bp.model_dump(),
        )
        print(f"[OK] Video Manual generated: {mp4_path}")
    else:
        print("[6/6] Video compositing skipped (--skip-video).")

    print(f"[DONE] Outputs ready in: {out_dir}")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Gunpla Inverse End-to-End Kit Builder")
    parser.add_argument("--url", type=str, help="Dalong.net kit URL")
    parser.add_argument("--grade", type=str, help="Grade code (e.g. hg, rg, mg, pg)")
    parser.add_argument("--kit", type=str, help="Kit ID (e.g. h191)")
    parser.add_argument("--sub-assembly", type=str, default="head")
    parser.add_argument("--skip-scrape", action="store_true")
    parser.add_argument("--skip-vision", action="store_true")
    parser.add_argument("--skip-stills", action="store_true")
    parser.add_argument("--skip-video", action="store_true")
    parser.add_argument("--video-frame-step", type=int, default=2)
    args = parser.parse_args()

    if args.url:
        grade, kit_id = parse_dalong_url(args.url)
    elif args.grade and args.kit:
        grade, kit_id = args.grade, args.kit
    else:
        parser.error("Provide either --url or both --grade and --kit.")

    run_pipeline(
        grade=grade,
        kit_id=kit_id,
        sub_assembly=args.sub_assembly,
        skip_scrape=args.skip_scrape,
        skip_vision=args.skip_vision,
        skip_stills=args.skip_stills,
        skip_video=args.skip_video,
        video_frame_step=args.video_frame_step,
    )


if __name__ == "__main__":
    main()
