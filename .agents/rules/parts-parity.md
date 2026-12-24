---
trigger: always_on
---
# 1:1 Bandai Manual Parts-List Parity Rule

Every Gunpla kit added, modified, exported, or deployed in this repository MUST strictly satisfy 100% 1:1 runner and part-count parity with its official Bandai instruction manual Parts List:

1. **Manifest First**: Before modeling any new kit, transcribe every runner ID and every individual part number (including duplicate `x2` / `x4` parts, polycaps `PC-*`, beam sabers `SB-*`, and stands `BA-*`) from the kit's official manual Parts List scan into `data/kits/<grade>/<kit_id>/parts_manifest.json`.
2. **No Simplified Part Counts**: Never substitute a simplified subset of parts (e.g., 40–50 summary blocks) for a kit whose official manual lists 140–180 parts. Every single part code in `parts_manifest.json` must exist as its own distinct `PART_*` mesh on its exact runner in `full.glb` and `runner_parts.json`.
3. **Mandatory Gate Before Export/Deploy**: `python -m src.validation.parts_parity_gate` and `pytest tests/test_parts_parity.py` MUST exit 0 (100% PASS) before exporting `site/dist/` or deploying to Cloudflare Pages.
