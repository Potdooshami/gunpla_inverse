"""Universal Gunpla Kit Blueprint Schema (Pydantic v2) and Shared Library Resolver.

Defines kit-agnostic declarative geometry DSL, standardized Bandai connectors,
runners (single-color & multi-color System Injection), assembly graphs, and
output manifests for Web & Video Manual applications.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class MaterialSpec(BaseModel):
    label: str = ""
    plastic_type: str = "PS"
    hex: str = "#CCCCCC"
    roughness: float = Field(default=0.32, ge=0.0, le=1.0)
    metallic: float = Field(default=0.0, ge=0.0, le=1.0)
    subsurface: float = Field(default=0.04, ge=0.0, le=1.0)
    transmission: float = Field(default=0.0, ge=0.0, le=1.0)


class TransformSpec(BaseModel):
    location_mm: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    rotation_deg: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    scale: list[float] = Field(default_factory=lambda: [1.0, 1.0, 1.0], min_length=3, max_length=3)


class GeometryOp(BaseModel):
    """Declarative CSG / Profile / Loft / Tapered Blade geometry operation compiled to bmesh."""

    op: Literal["add", "subtract"] = "add"
    type: Literal[
        "box",
        "cylinder",
        "cone",
        "sphere",
        "extrude_polygon",
        "loft_profiles",
        "tapered_blade",
    ]
    # Box parameters
    size_mm: list[float] | None = None  # [sx, sy, sz]
    # Cylinder / Cone / Sphere parameters
    radius_mm: float | None = None
    radius_top_mm: float | None = None
    radius_bottom_mm: float | None = None
    depth_mm: float | None = None
    segments: int = 24
    # Polygon extrusion parameters
    points_2d: list[list[float]] | None = None
    plane: Literal["XY", "XZ", "YZ"] = "XZ"
    center_extrude: bool = True
    # Loft profiles parameters: list of {"z_mm": float, "points_2d": [[x,y], ...]}
    profiles: list[dict[str, Any]] | None = None
    loft_axis: Literal["X", "Y", "Z"] = "Z"
    profile_subdiv: int = 0   # Chaikin corner-cutting subdivisions for smooth curved profiles
    axis_subdiv: int = 0      # Intermediate interpolated rings along loft axis
    # Tapered blade parameters (razor-sharp V-fins, fins, wings, spikes)
    blade_spine: list[list[float]] | None = None  # 3D centerline points [[x,y,z], ...]
    root_width_mm: float | None = None
    tip_width_mm: float | None = None
    root_thickness_mm: float | None = None
    tip_thickness_mm: float | None = None
    cross_section: Literal["diamond", "hex", "flat"] = "hex"
    # Modifiers
    bevel_mm: float = 0.0
    mirror_x: bool = False
    mirror_y: bool = False
    mirror_z: bool = False
    transform: TransformSpec = Field(default_factory=TransformSpec)
    material_override: str | None = None  # Optional per-op material slot (e.g. foil eyes / vents)


class ConnectorSpec(BaseModel):
    """Explicit named mate frame on a Gunpla part (peg, socket, polycap, tab, slot, gate)."""

    id: str
    kind: Literal[
        "peg",
        "socket",
        "polycap_ball",
        "polycap_socket",
        "tab",
        "slot",
        "gate",
        "mount",
    ]
    preset: str | None = None
    position_mm: list[float] = Field(min_length=3, max_length=3)
    axis: list[float] = Field(default_factory=lambda: [0.0, 0.0, 1.0], min_length=3, max_length=3)
    diameter_mm: float | None = None
    tip_diameter_mm: float | None = None
    length_mm: float | None = None
    chamfer_mm: float | None = None
    wall_mm: float | None = None
    clearance_mm: float | None = None
    generate_geometry: bool = True


class RunnerPlacement(BaseModel):
    position_mm: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    rotation_deg: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)


class CADMeshEntry(BaseModel):
    material_ref: str
    stl_path: str


class PartSpec(BaseModel):
    part_id: str
    manual_part_code: str | None = None  # Exact Bandai runner code (e.g. "A-15", "B-7", "PC-8") for 1:1 BOM checks
    optional_runner_only: bool = False   # True for spare/optional runner parts (e.g. open hands, Bazooka, SB-13)
    display_name: str
    sub_assembly: str
    runner_id: str
    material_ref: str
    library_ref: str | None = None  # e.g. "polycaps/pc_002:PC-1"
    smooth_angle_deg: float = 34.0  # Auto-smooth / edge-split angle for crisp hard-surface shading
    cad_mesh_entries: list[CADMeshEntry] = Field(default_factory=list)
    runner_placement: RunnerPlacement = Field(default_factory=RunnerPlacement)
    geometry_ops: list[GeometryOp] = Field(default_factory=list)
    connectors: list[ConnectorSpec] = Field(default_factory=list)
    notes: str = ""


class ColorZoneSpec(BaseModel):
    material_ref: str
    x_min_mm: float
    x_max_mm: float
    y_min_mm: float
    y_max_mm: float


class RunnerSpec(BaseModel):
    runner_id: str
    display_name: str = ""
    material_ref: str
    frame_size_mm: list[float] = Field(default_factory=lambda: [90.0, 65.0], min_length=2, max_length=2)
    origin_offset_mm: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    outer_rail_diameter_mm: float = 3.0
    sub_rail_diameter_mm: float = 2.0
    color_zones: list[ColorZoneSpec] = Field(default_factory=list)
    custom_rails: list[dict[str, Any]] = Field(default_factory=list)
    custom_rings: list[dict[str, Any]] = Field(default_factory=list)
    label_plate: dict[str, Any] | None = None
    part_ids: list[str] = Field(default_factory=list)


class JointLimitsDeg(BaseModel):
    x_min: float = 0.0
    x_max: float = 0.0
    y_min: float = 0.0
    y_max: float = 0.0
    z_min: float = 0.0
    z_max: float = 0.0


class AssemblyStepSpec(BaseModel):
    step_index: int
    manual_ref: str
    major_step: int | None = None  # Bandai manual major section 1..10
    sub_step: str | None = None    # Exact sub-step label e.g. "1-1", "2-4", "10-2"
    title: str
    child_part_id: str
    parent_part_id: str
    child_connector_id: str
    parent_connector_id: str
    insertion_distance_mm: float = 12.0
    exploded_offset_mm: list[float] | None = None
    align_rotation_deg: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    joint_type: Literal["fixed", "ball", "hinge", "double_hinge", "swivel", "slider"] = "fixed"
    joint_name: str | None = None
    joint_limits_deg: JointLimitsDeg = Field(default_factory=JointLimitsDeg)
    camera_angle_deg: list[float] | None = None  # [azimuth_deg, elevation_deg]
    is_subassembly_mate: bool = False  # True when an entire pre-built sub-assembly glides into its parent (Steps 5, 9, 10)


class ExpectedBBox(BaseModel):
    width_mm: list[float] = Field(min_length=2, max_length=2)   # [min, max] along X
    depth_mm: list[float] = Field(min_length=2, max_length=2)   # [min, max] along Y
    height_mm: list[float] = Field(min_length=2, max_length=2)  # [min, max] along Z


class FidelityRefSpec(BaseModel):
    source_rel_path: str  # Relative to data/raw/<grade>/<kit_id>/, e.g. "review/h191_08.jpg"
    crop_norm: list[float] = Field(min_length=4, max_length=4)  # [x0, y0, x1, y1] in 0..1
    render_filename: str  # e.g. "03_assembled_front_iso.png"


class SubAssemblyStageSpec(BaseModel):
    """Defines where a Bandai manual sub-assembly is built off-stage and when it mates into the main body."""

    build_offset_mm: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    root_part_id: str | None = None
    build_major_step: int = 1
    intermediate_mate_step: int | None = None
    intermediate_offset_mm: list[float] | None = None
    final_mate_step: int | None = None
    camera_angle_deg: list[float] = Field(default_factory=lambda: [-22.0, 12.0], min_length=2, max_length=2)


class KitMeta(BaseModel):
    grade: str
    kit_id: str
    name: str
    scale: str = "1/144"
    canonical_height_m: float = 18.0
    dalong_url: str = ""
    sub_assembly: str = "head"
    root_part_id: str
    root_world_offset_mm: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    timeline_frames: int = 240
    sub_assembly_stages: dict[str, SubAssemblyStageSpec] = Field(default_factory=dict)
    clearance_profile: Literal["digital", "sla", "fdm"] = "digital"
    expected_bbox_mm: ExpectedBBox | None = None
    fidelity_references: dict[str, FidelityRefSpec] = Field(default_factory=dict)


class KitBlueprint(BaseModel):
    kit_meta: KitMeta
    materials: dict[str, MaterialSpec] = Field(default_factory=dict)
    runners: list[RunnerSpec] = Field(default_factory=list)
    parts: list[PartSpec] = Field(default_factory=list)
    assembly_steps: list[AssemblyStepSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_graph_integrity(self) -> "KitBlueprint":
        part_map = {p.part_id: p for p in self.parts}
        if self.kit_meta.root_part_id not in part_map:
            raise ValueError(
                f"root_part_id '{self.kit_meta.root_part_id}' not found in parts."
            )

        runner_ids = {r.runner_id for r in self.runners}
        for p in self.parts:
            if p.runner_id not in runner_ids:
                raise ValueError(
                    f"Part '{p.part_id}' references unknown runner_id '{p.runner_id}'."
                )

        # Verify assembly steps reference valid parts & connectors, and graph is acyclic
        parent_of: dict[str, str] = {}
        for step in self.assembly_steps:
            if step.parent_part_id not in part_map:
                raise ValueError(f"Step {step.step_index}: unknown parent_part_id '{step.parent_part_id}'")
            if step.child_part_id not in part_map:
                raise ValueError(f"Step {step.step_index}: unknown child_part_id '{step.child_part_id}'")
            if step.parent_part_id == step.child_part_id:
                raise ValueError(f"Step {step.step_index}: part cannot attach to itself")

            p_conns = {c.id for c in part_map[step.parent_part_id].connectors}
            c_conns = {c.id for c in part_map[step.child_part_id].connectors}
            if step.parent_connector_id not in p_conns:
                raise ValueError(
                    f"Step {step.step_index}: parent '{step.parent_part_id}' missing connector '{step.parent_connector_id}'"
                )
            if step.child_connector_id not in c_conns:
                raise ValueError(
                    f"Step {step.step_index}: child '{step.child_part_id}' missing connector '{step.child_connector_id}'"
                )
            parent_of[step.child_part_id] = step.parent_part_id

        # Cycle detection
        for node in parent_of:
            visited: set[str] = set()
            curr: str | None = node
            while curr is not None:
                if curr in visited:
                    raise ValueError(f"Cycle detected in assembly graph involving '{curr}'")
                visited.add(curr)
                curr = parent_of.get(curr)

        return self


def load_and_resolve_blueprint(
    blueprint_path: Path,
    library_root: Path = Path("data/library"),
) -> KitBlueprint:
    """Load a KitBlueprint JSON and merge shared Bandai library materials, joinery presets, and polycaps."""
    raw = json.loads(blueprint_path.read_text(encoding="utf-8"))

    # 1. Merge shared materials library
    lib_mat_path = library_root / "materials.json"
    merged_materials: dict[str, Any] = {}
    if lib_mat_path.exists():
        merged_materials.update(
            json.loads(lib_mat_path.read_text(encoding="utf-8")).get("materials", {})
        )
    merged_materials.update(raw.get("materials", {}))
    raw["materials"] = merged_materials

    # 2. Load joinery presets & clearance profile
    presets_path = library_root / "joinery_presets.json"
    presets_data: dict[str, Any] = {}
    clearance_profiles: dict[str, float] = {"digital": 0.06, "sla": 0.15, "fdm": 0.25}
    if presets_path.exists():
        pdata = json.loads(presets_path.read_text(encoding="utf-8"))
        presets_data = pdata.get("presets", {})
        clearance_profiles.update(pdata.get("clearance_profiles", {}))

    profile_name = raw.get("kit_meta", {}).get("clearance_profile", "digital")
    default_clearance = clearance_profiles.get(profile_name, 0.06)

    # 3. Resolve library_ref (e.g. "polycaps/pc_002:PC-1") and connector presets on each part
    for part in raw.get("parts", []):
        lib_ref = part.get("library_ref")
        if lib_ref:
            rel_file, lib_part_key = lib_ref.split(":", 1)
            lib_path = library_root / f"{rel_file}.json"
            if not lib_path.exists():
                raise FileNotFoundError(f"Referenced library file not found: {lib_path}")
            lib_doc = json.loads(lib_path.read_text(encoding="utf-8"))
            lib_part = lib_doc.get("parts", {}).get(lib_part_key)
            if not lib_part:
                raise KeyError(f"Library part '{lib_part_key}' not found in {lib_path}")
            if not part.get("geometry_ops"):
                part["geometry_ops"] = lib_part.get("geometry_ops", [])
            # Merge connectors: keep library connectors and allow kit overrides by id
            kit_conns = {c["id"]: c for c in part.get("connectors", [])}
            merged_conns: list[dict[str, Any]] = []
            for lc in lib_part.get("connectors", []):
                if lc["id"] in kit_conns:
                    merged_conns.append({**lc, **kit_conns.pop(lc["id"])})
                else:
                    merged_conns.append(dict(lc))
            merged_conns.extend(kit_conns.values())
            part["connectors"] = merged_conns

        for conn in part.get("connectors", []):
            preset_name = conn.get("preset")
            if preset_name and preset_name in presets_data:
                preset_vals = presets_data[preset_name]
                for k, v in preset_vals.items():
                    if k not in conn or conn[k] is None:
                        conn[k] = v
            if conn.get("clearance_mm") is None:
                conn["clearance_mm"] = default_clearance

    return KitBlueprint.model_validate(raw)
