"""Headless Blender entry script executed via:
    blender --background --python src/blender_gen/run_blender_build.py -- --resolved-blueprint ... --out-dir ...
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Ensure repository root is importable inside Blender's bundled Python
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.blender_gen.assembler import assemble_kit_scene
from src.blender_gen.exporter import (
    export_blend_and_glb,
    render_individual_part_cards,
    render_runner_orthographic_projections,
    render_verification_stills,
)
from src.blender_gen.video_director import (
    choreograph_video_manual,
    render_video_frames,
    setup_studio_environment,
)
from src.validation.mesh_validator import validate_scene


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Compile Gunpla KitBlueprint inside Blender")
    parser.add_argument("--resolved-blueprint", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--calibration-json", type=Path, default=None)
    parser.add_argument("--skip-stills", action="store_true")
    parser.add_argument("--skip-video", action="store_true")
    parser.add_argument("--video-frame-step", type=int, default=2)
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    blueprint = json.loads(args.resolved_blueprint.read_text(encoding="utf-8"))
    args.out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Assemble full scene (runners, parts, connectors, animations, rig)
    build_info = assemble_kit_scene(blueprint, calibration_path=args.calibration_json)
    import bpy
    bpy.context.scene["gunpla_sub_assembly"] = blueprint["kit_meta"]["sub_assembly"]

    # 2. Setup studio lighting & director camera choreography
    cam_obj, target_empty = setup_studio_environment()
    choreograph_video_manual(blueprint, build_info, cam_obj, target_empty, args.out_dir)

    # 3. Validate geometry, scale, snap-fit alignment, runner gates, and rigid kinematics
    val_report = validate_scene(blueprint, build_info, args.out_dir)
    print(f"[VALIDATION] all_passed={val_report['all_passed']}")
    for k, v in val_report["checks"].items():
        print(f"  - {k}: passed={v['passed']}")

    # 4. Save .blend, export .glb, and write web_manifest.json
    exported = export_blend_and_glb(blueprint, build_info, args.out_dir)
    print(f"[EXPORT] {exported}")

    # 5. Render verification stills + Tier-1 orthographic runner projections + individual part cards
    if not args.skip_stills:
        stills = render_verification_stills(build_info, args.out_dir)
        print(f"[STILLS] Rendered {len(stills)} verification PNGs")
        r_orthos = render_runner_orthographic_projections(blueprint, build_info, args.out_dir)
        print(f"[RUNNER_ORTHO] Rendered {len(r_orthos)} orthographic runner projections")
        if blueprint["kit_meta"].get("sub_assembly") == "full":
            cards = render_individual_part_cards(blueprint, build_info, args.out_dir)
            print(f"[PART_CARDS] Rendered {len(cards)} isolated 3D part cards")

    # 6. Render video manual frame sequence (composited to MP4 by Python CLI)
    if not args.skip_video:
        frames_dir = render_video_frames(args.out_dir, frame_step=args.video_frame_step)
        print(f"[VIDEO_FRAMES] Rendered to {frames_dir}")

    if not val_report["all_passed"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
