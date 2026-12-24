---
trigger: always_on
---
# 1:1 Bandai Manual Parts-List Parity Rule

Every Gunpla kit added, modified, exported, or deployed in this repository MUST strictly satisfy 100% 1:1 runner and part-count parity with its official Bandai instruction manual Parts List:

1. **Manifest First**: Before modeling any new kit, transcribe every runner ID and every individual part number (including duplicate `x2` / `x4` parts, polycaps `PC-*`, beam sabers `SB-*`, and stands `BA-*`) from the kit's official manual Parts List scan into `data/kits/<grade>/<kit_id>/parts_manifest.json`.
2. **No Simplified Part Counts**: Never substitute a simplified subset of parts (e.g., 40–50 summary blocks) for a kit whose official manual lists 140–180 parts. Every single part code in `parts_manifest.json` must exist as its own distinct `PART_*` mesh on its exact runner in `full.glb` and `runner_parts.json`.
3. **Mandatory 3-Way Compare View (`3D 뷰` / `설명서` / `런너사진` / `같이보기`)**: Every kit MUST export aligned `runners/runner_<rid>.webp`, `refs/manual_<rid>.webp`, and `refs/real_<rid>.webp` for every runner in its manifest with `has_refs: true` in `manual_steps.json` so the 3-way compare buttons work on every single Gundam kit.
4. **Mandatory Runner Visual Fidelity Gate (No Generic Grid Runners)**: Every runner's 3D orthographic render MUST overlay its official Bandai manual CAD layout with **Mean Manual CAD IoU >= 0.45** and **per-runner IoU >= 0.30** (`verify_kit_runner_overlay_iou`). Generic rectangular `+` grid frames or mismatched part positions are strictly forbidden.
5. **Mandatory 1:1 Part-Code Hotspot Alignment Gate (No Blind Auto-Indexed Labels)**: Every kit MUST maintain a Bandai-manual-verified `data/kits/<grade>/<kit_id>/runner_part_boxes.json` (`verified_against_manual: true`) mapping 100% of official part codes to their exact part footprint `box` and Bandai printed number circle `badge_xy`. Blind `anchors[i % len(anchors)]` auto-indexing is strictly forbidden, and `verify_kit_part_label_alignment` MUST pass with 0 mismatches (100% badge ink, foreground ink, badge-to-box proximity, non-collision, and `runner_parts.json` sync).
6. **Mandatory Real-Photo vs Manual Orientation & Foreign-Runner Gate**: Every exported `refs/real_<rid>.webp` MUST be cropped cleanly (zero foreign runners in empty notches, zero Dalong watermarks) and rotated to match its official Bandai manual CAD orientation (`verify_kit_real_photo_alignment`: Mean Real-vs-Manual IoU >= 0.50, per-runner >= 0.35, 0° orientation locked against 90°/180°/270°).
7. **Mandatory Gate Before Export/Deploy**: `python -m src.validation.parts_parity_gate` and `pytest tests/test_parts_parity.py` MUST exit 0 (100% PASS) before exporting `site/dist/` or deploying to Cloudflare Pages.
