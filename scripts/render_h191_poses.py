"""Studio Action Pose Renderer for HGUC #191 RX-78-2 Gundam [Revive].

Opens the compiled, validated 141-part master scene (`outputs/hg/h191/full/full.blend`),
applies 6 iconic heroic RX-78-2 poses referencing Dalong.net (`h191_p.htm`), renders
1080x1350 studio portrait shots with real floor contact shadows / Action Base stand /
emissive Clear Pink Beam Saber (`SB-13_1`), and builds both a 2x3 Pose Gallery Sheet
and a Dalong.net Reference vs 3D Pose Comparison sheet.

Usage:
    blender --background --python scripts/render_h191_poses.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

if "--sheets-only" not in sys.argv:
    import bmesh
    import bpy
    from mathutils import Euler, Matrix, Vector
    from src.blender_gen.compat import configure_render_engine, set_bsdf_input
    from src.blender_gen.video_director import compute_objects_bbox

BLEND_PATH = REPO_ROOT / "outputs" / "hg" / "h191" / "full" / "full.blend"
OUT_DIR = REPO_ROOT / "outputs" / "hg" / "h191" / "full" / "poses"

RIFLE_IDS = ["PART_C-33", "PART_C-34", "PART_C-37", "PART_C-38", "PART_C-39", "PART_A-17"]
SHIELD_IDS = ["PART_B-7", "PART_A-15", "PART_A-16", "PART_C-20", "PART_C-21"]


def _make_studio_mat(name: str, rgba: tuple[float, float, float, float], roughness: float = 0.72, metallic: float = 0.0) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        set_bsdf_input(bsdf, ["Base Color"], rgba)
        set_bsdf_input(bsdf, ["Roughness"], roughness)
        set_bsdf_input(bsdf, ["Metallic"], metallic)
    return mat


def _make_emissive_saber_mat() -> Any:
    mat = bpy.data.materials.get("MAT_saber_beam_glow") or bpy.data.materials.new("MAT_saber_beam_glow")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    set_bsdf_input(bsdf, ["Base Color"], (1.0, 0.16, 0.56, 1.0))
    set_bsdf_input(bsdf, ["Roughness"], 0.14)
    set_bsdf_input(bsdf, ["Emission Color", "Emission"], (1.0, 0.22, 0.62, 1.0))
    set_bsdf_input(bsdf, ["Emission Strength"], 2.8)
    set_bsdf_input(bsdf, ["Alpha"], 0.88)
    return mat


def _build_studio_stage() -> tuple[Any, Any]:
    """Create a sleek dark-slate studio cyclorama floor + toggleable Bandai Action Base 2 stand."""
    col = bpy.data.collections.get("06_PoseStudio") or bpy.data.collections.new("06_PoseStudio")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    # Seamless studio infinity cyclorama (smooth curved floor -> backdrop wall, zero hard horizon line!)
    bm = bmesh.new()
    xs = [-550.0, -200.0, 0.0, 200.0, 550.0]
    # Profile curve in (Y, Z): flat floor from Y=-380..+140 at Z=0, then smooth quarter-circle curve up to Z=520!
    prof = [(-380.0, 0.0), (-120.0, 0.0), (120.0, 0.0)]
    r_curve = 140.0
    for i in range(1, 13):
        ang = (math.pi * 0.5) * (i / 12.0)
        prof.append((120.0 + math.sin(ang) * r_curve, r_curve - math.cos(ang) * r_curve))
    prof.append((120.0 + r_curve, 540.0))
    grid_verts = []
    for y, z in prof:
        row = [bm.verts.new(Vector((x, y, z))) for x in xs]
        grid_verts.append(row)
    for r_i in range(len(grid_verts) - 1):
        for c_i in range(len(xs) - 1):
            bm.faces.new([
                grid_verts[r_i][c_i],
                grid_verts[r_i][c_i + 1],
                grid_verts[r_i + 1][c_i + 1],
                grid_verts[r_i + 1][c_i],
            ])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("MESH_PoseFloor")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    floor = bpy.data.objects.new("STUDIO_FLOOR", mesh)
    floor.location = (0.0, 0.0, 0.0)
    floor.data.materials.append(_make_studio_mat("MAT_StudioFloor", (0.16, 0.18, 0.22, 1.0), roughness=0.58, metallic=0.04))
    col.objects.link(floor)

    # Bandai-style Black Action Base Stand (sleek angled support arm + hexagonal pedestal)
    sbm = bmesh.new()
    # Hexagonal pedestal at Z = 0..4
    bmesh.ops.create_cone(
        sbm, cap_ends=True, segments=6, radius1=34.0, radius2=31.0, depth=4.5,
        matrix=Matrix.Translation(Vector((0.0, 14.0, 2.25))),
    )
    # Angled support pillar rising cleanly from (0, 18, 4) to crotch socket (0, 2, 74)
    p0 = Vector((0.0, 20.0, 4.0))
    p1 = Vector((0.0, 10.0, 40.0))
    p2 = Vector((0.0, 1.5, 74.0))
    for qa, qb, rad in ((p0, p1, 3.2), (p1, p2, 2.6)):
        vec = qb - qa
        mid = (qa + qb) * 0.5
        rot = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cube(
            sbm, size=1.0,
            matrix=Matrix.Translation(mid) @ rot @ Matrix.Diagonal((rad * 1.4, rad * 2.2, vec.length, 1.0)),
        )
    smesh = bpy.data.meshes.new("MESH_ActionBase")
    sbm.to_mesh(smesh)
    sbm.free()
    stand = bpy.data.objects.new("STUDIO_ACTION_BASE", smesh)
    stand.data.materials.append(_make_studio_mat("MAT_ActionBase", (0.04, 0.045, 0.055, 1.0), roughness=0.35, metallic=0.15))
    col.objects.link(stand)
    return floor, stand


def _setup_hero_lighting(scene: Any) -> tuple[Any, Any]:
    """Upgrade world & 3-point dramatic rim lighting for high-contrast Gunpla photography."""
    world = scene.world
    if world and world.use_nodes:
        bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Color"].default_value = (0.12, 0.14, 0.18, 1.0)
            bg.inputs["Strength"].default_value = 0.72

    # Tune existing studio lights for punchy heroic Gunpla highlights & crisp rim separation
    lights_tune = {
        "Key_Light": (Vector((140.0, -210.0, 240.0)), 650000.0, 110.0, (1.0, 0.98, 0.94)),
        "Fill_Light": (Vector((-190.0, -140.0, 130.0)), 220000.0, 160.0, (0.84, 0.91, 1.0)),
        "Rim_Light": (Vector((20.0, 210.0, 190.0)), 520000.0, 95.0, (0.94, 0.97, 1.0)),
    }
    center = Vector((0.0, 0.0, 68.0))
    for lname, (loc, energy, size, col) in lights_tune.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.type == "LIGHT":
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = size
            lobj.data.color = col
            lobj.rotation_euler = (center - loc).to_track_quat("-Z", "Y").to_euler()

    # Dedicated Pose Camera
    cam_data = bpy.data.cameras.new("CAM_POSE_DATA")
    cam_data.lens = 58.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("CAM_POSE", cam_data)
    target = bpy.data.objects.new("CAM_POSE_TARGET", None)
    target.location = Vector((0.0, 0.0, 65.0))
    scene.collection.objects.link(cam_obj)
    scene.collection.objects.link(target)
    trk = cam_obj.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    scene.camera = cam_obj
    return cam_obj, target


def _build_handheld_saber(arm_obj: Any, hand_bone_name: str, hand_part_name: str, side_sign: float, angle_deg: tuple[float, float, float]) -> list[Any]:
    """Create a crisp handheld Beam Saber (white hilt + glowing clear-pink SB-13 blade) parented to hand bone."""
    col = bpy.data.collections.get("06_PoseStudio")
    hand_obj = bpy.data.objects.get(hand_part_name)
    if hand_obj is None:
        return []

    # Build white hilt (length 18mm along +Z)
    bm_h = bmesh.new()
    bmesh.ops.create_cone(
        bm_h, cap_ends=True, segments=20, radius1=1.35, radius2=1.25, depth=17.5,
        matrix=Matrix.Translation(Vector((0.0, 0.0, 4.5))),
    )
    bmesh.ops.create_cone(
        bm_h, cap_ends=True, segments=20, radius1=1.55, radius2=1.45, depth=2.0,
        matrix=Matrix.Translation(Vector((0.0, 0.0, 13.8))),
    )
    mh = bpy.data.meshes.new("MESH_POSE_SABER_HILT")
    bm_h.to_mesh(mh)
    bm_h.free()
    hilt = bpy.data.objects.new("POSE_SABER_HILT", mh)
    wmat = bpy.data.materials.get("MAT_ps_white")
    if wmat:
        hilt.data.materials.append(wmat)
    col.objects.link(hilt)

    # Build glowing tapered Clear Pink Beam Saber blade (length 92mm along +Z from emitter!)
    bm_b = bmesh.new()
    bmesh.ops.create_cone(
        bm_b, cap_ends=True, segments=20, radius1=1.85, radius2=0.32, depth=92.0,
        matrix=Matrix.Translation(Vector((0.0, 0.0, 14.5 + 46.0))),
    )
    mb = bpy.data.meshes.new("MESH_POSE_SABER_BLADE")
    bm_b.to_mesh(mb)
    bm_b.free()
    blade = bpy.data.objects.new("POSE_SABER_BLADE", mb)
    blade.data.materials.append(_make_emissive_saber_mat())
    col.objects.link(blade)

    # Subtle pink glow light mid-blade
    ldata = bpy.data.lights.new("SABER_GLOW_LIGHT", type="POINT")
    ldata.energy = 12000.0
    ldata.color = (1.0, 0.28, 0.65)
    ldata.shadow_soft_size = 18.0
    glow_l = bpy.data.objects.new("POSE_SABER_LIGHT", ldata)
    glow_l.location = Vector((0.0, 0.0, 56.0))
    glow_l.parent = blade
    col.objects.link(glow_l)

    blade.parent = hilt

    # Position hilt cleanly inside the palm grip at rest pose, then parent to forearm bone
    # Compute palm center in world space at current rest frame
    bpy.context.view_layer.update()
    palm_center, _, _ = compute_objects_bbox([hand_obj])
    grip_pos = palm_center + Vector((0.0, -1.2, -1.5))
    rot_m = Euler([math.radians(a) for a in angle_deg], "XYZ").to_matrix().to_4x4()
    hilt_world = Matrix.Translation(grip_pos) @ rot_m

    hilt.parent = arm_obj
    hilt.parent_type = "BONE"
    hilt.parent_bone = hand_bone_name
    pb = arm_obj.pose.bones[hand_bone_name]
    bone_mat = arm_obj.matrix_world @ pb.matrix
    tail_mat = Matrix.Translation(pb.tail - pb.head)
    hilt.matrix_parent_inverse = (bone_mat @ tail_mat).inverted()
    hilt.matrix_world = hilt_world
    return [hilt, blade, glow_l]


def _set_visible(obj_names: list[str], visible: bool) -> None:
    for name in obj_names:
        o = bpy.data.objects.get(name)
        if o:
            o.hide_render = not visible
            o.hide_viewport = not visible


def _frame_camera_for_pose(
    cam_obj: Any,
    target_empty: Any,
    mesh_objs: list[Any],
    az_deg: float,
    el_deg: float,
    margin: float = 1.24,
    target_z_bias: float = 0.0,
) -> None:
    """Frame 4:5 portrait studio camera cleanly around active Gundam + equipped weapons."""
    bpy.context.view_layer.update()
    center, size, rad = compute_objects_bbox(mesh_objs)
    center.z += target_z_bias
    lens_mm = float(cam_obj.data.lens)
    # For 4:5 portrait (1080x1350), Blender AUTO sensor fits width=36mm -> height=45mm? No, AUTO fits larger dim = 36mm!
    # So sensor_h = 36.0mm, sensor_w = 36.0 * (4/5) = 28.8mm!
    tan_v = (36.0 * 0.5) / lens_mm
    tan_h = (28.8 * 0.5) / lens_mm
    el_r = math.radians(abs(el_deg))
    half_v = max((size.z * math.cos(el_r) + max(size.x, size.y) * math.sin(el_r)) * 0.5, rad * 0.65)
    half_h = max(max(size.x, size.y) * 0.56, rad * 0.55)
    dist = max((half_v / tan_v) * margin, (half_h / tan_h) * margin, 180.0)

    az = math.radians(az_deg)
    el = math.radians(el_deg)
    horiz = dist * math.cos(el)
    offset = Vector((horiz * math.sin(az), -horiz * math.cos(az), dist * math.sin(el)))
    target_empty.location = center
    cam_obj.location = center + offset
    bpy.context.view_layer.update()


def _create_pose_sheets(pose_records: list[dict[str, Any]]) -> None:
    """Build 2x3 Pose Gallery Contact Sheet & Dalong Reference vs 3D Pose Comparison Sheet."""
    from PIL import Image, ImageDraw, ImageFont

    def _font(sz: int) -> Any:
        for p in (r"C:\Windows\Fonts\malgunbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
            if Path(p).exists():
                try:
                    return ImageFont.truetype(p, size=sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # 1. 2x3 High-Res Pose Gallery Contact Sheet
    cw, ch = 540, 675
    hdr_h, cap_h, pad = 64, 42, 12
    sheet = Image.new("RGB", (3 * cw + 4 * pad, hdr_h + 2 * (ch + cap_h + pad) + pad), (14, 17, 24))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 16), "HGUC #191 RX-78-2 GUNDAM [REVIVE] — 14-JOINT RIG HEROIC POSE GALLERY (DALONG.NET REF)", fill=(242, 246, 252), font=_font(24))

    f_cap = _font(18)
    for idx, rec in enumerate(pose_records):
        r, c = divmod(idx, 3)
        x0 = pad + c * (cw + pad)
        y0 = hdr_h + r * (ch + cap_h + pad)
        im = Image.open(rec["path"]).convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0 + ch, x0 + cw, y0 + ch + cap_h], fill=(22, 27, 38))
        draw.text((x0 + 12, y0 + ch + 10), f"{idx + 1}. {rec['title_kr']}  ({rec['dalong_ref']})", fill=(245, 200, 68), font=f_cap)

    sheet.save(OUT_DIR / "pose_gallery_sheet.png")

    # 2. Dalong.net Reference vs Our 3D Pose Comparison (6 side-by-side pairs in 2x3 grid!)
    pair_w, pair_h = 560, 420
    half_w = pair_w // 2
    comp = Image.new("RGB", (3 * pair_w + 4 * pad, hdr_h + 2 * (pair_h + cap_h + pad) + pad), (14, 17, 24))
    cdraw = ImageDraw.Draw(comp)
    cdraw.text((20, 16), "DALONG.NET REAL ACTION POSES vs BLENDER 14-JOINT 3D RIG COMPARISON (HGUC #191)", fill=(242, 246, 252), font=_font(24))

    def _fit_box(im: Image.Image, bw: int, bh: int, bg: tuple[int, int, int]) -> Image.Image:
        sc = min(bw / max(im.width, 1), bh / max(im.height, 1))
        nw, nh = max(1, int(im.width * sc)), max(1, int(im.height * sc))
        res = im.resize((nw, nh), Image.Resampling.LANCZOS)
        out = Image.new("RGB", (bw, bh), bg)
        out.paste(res, ((bw - nw) // 2, (bh - nh) // 2))
        return out

    f_sm = _font(15)
    for idx, rec in enumerate(pose_records):
        r, c = divmod(idx, 3)
        x0 = pad + c * (pair_w + pad)
        y0 = hdr_h + r * (pair_h + cap_h + pad)
        ref_path = REPO_ROOT / "data" / "raw" / "hg" / "h191" / "review" / rec["dalong_ref"]
        if ref_path.exists():
            ref_im = _fit_box(Image.open(ref_path).convert("RGB"), half_w - 2, pair_h, (235, 238, 242))
        else:
            ref_im = Image.new("RGB", (half_w - 2, pair_h), (40, 44, 52))
        ren_im = _fit_box(Image.open(rec["path"]).convert("RGB"), half_w - 2, pair_h, (30, 35, 44))
        comp.paste(ref_im, (x0, y0))
        comp.paste(ren_im, (x0 + half_w + 2, y0))
        cdraw.rectangle([x0, y0 + pair_h, x0 + pair_w, y0 + pair_h + cap_h], fill=(22, 27, 38))
        cdraw.text((x0 + 10, y0 + pair_h + 10), f"{idx + 1}. {rec['title_kr']}  |  Dalong ({rec['dalong_ref']}) vs 3D Rig", fill=(115, 225, 255), font=f_sm)

    comp.save(OUT_DIR / "pose_vs_dalong.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    scene = bpy.context.scene

    # Jump to clean assembled rest frame (540) and detach keyframe actions so we can freely pose!
    scene.frame_set(540)
    bpy.context.view_layer.update()

    arm_obj = bpy.data.objects.get("ARMATURE_h191_full")
    if arm_obj is None:
        raise RuntimeError("ARMATURE_h191_full not found in full.blend!")

    # Clear animation keyframes on Armature & Parts (keeping exact rest-pose transforms at frame 540!)
    if arm_obj.animation_data:
        arm_obj.animation_data_clear()
    for o in bpy.data.objects:
        if o.name.startswith("PART_") and o.animation_data:
            o.animation_data_clear()

    # Hide all runners & runner-only optional parts cleanly
    col_runners = bpy.data.collections.get("02_Runners")
    if col_runners:
        for o in col_runners.objects:
            o.hide_render = True
            o.hide_viewport = True
    for o in bpy.data.objects:
        if o.name.startswith("PART_") and o.parent and o.parent.name.startswith("RUNNER_"):
            o.hide_render = True
            o.hide_viewport = True

    # Relax rotation limit constraints slightly on shoulders/hips for heroic Last Shooting / Kneeling poses
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        for con in pb.constraints:
            if con.type == "LIMIT_ROTATION":
                con.mute = True

    # Save exact Shield rest transforms & parent so we can swap Shield between Forearm / Backpack / Hidden cleanly!
    shield_rest: dict[str, tuple[Any, str, Matrix, Matrix]] = {}
    for sname in SHIELD_IDS:
        so = bpy.data.objects.get(sname)
        if so:
            shield_rest[sname] = (so.parent, so.parent_bone, so.matrix_parent_inverse.copy(), so.matrix_world.copy())

    floor, stand = _build_studio_stage()
    cam_obj, target_empty = _setup_hero_lighting(scene)

    # Configure crisp 4:5 portrait EEVEE render
    configure_render_engine(scene, prefer_eevee=True)
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1350
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Collect visible assembled body meshes (excluding weapons/stand) for ground-plane alignment
    body_meshes = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name.startswith("PART_") and not o.hide_render
        and o.name not in RIFLE_IDS and o.name not in SHIELD_IDS
    ]

    # Define 6 ICONIC HEROIC RX-78-2 POSES (referencing Dalong.net h191_p.htm!)
    # Unified Bone Axes: X=Pitch (-X fwd/up, +X back; knee +X bends back, elbow -X bends up), Y=Yaw (+Y left, -Y right), Z=Abduction (+Z left out, -Z right out)
    poses = [
        {
            "id": "01_last_shooting",
            "title_kr": "라스트 슈팅 (Last Shooting)",
            "dalong_ref": "h191_31.jpg",
            "mode": "ground",
            "weapon": "rifle_only",
            "root_rot_deg": (4.0, 0.0, 0.0),
            "cam": (-14.0, -4.0, 1.24, 6.0),  # Low heroic angle looking slightly UP!
            "bones": {
                "waist": (-4.0, -10.0, 4.0),
                "neck": (-22.0, -8.0, 0.0),         # -X looks HEROICALLY UP at the sky!
                "shoulder_r": (-135.0, 0.0, -10.0), # Rifle straight UP to the sky (+Z)!
                "elbow_r": (-4.0, 0.0, 0.0),
                "shoulder_l": (16.0, 12.0, 26.0),
                "elbow_l": (-52.0, 0.0, 0.0),
                "hip_r": (-6.0, -14.0, -17.0),
                "knee_r": (8.0, 0.0, 0.0),
                "ankle_r": (-2.0, 4.0, 16.0),
                "hip_l": (6.0, 14.0, 17.0),
                "knee_l": (10.0, 0.0, 0.0),
                "ankle_l": (-14.0, -4.0, -16.0),
                "skirt_f_r": (-14.0, 0.0, 0.0),
                "skirt_f_l": (-10.0, 0.0, 0.0),
            },
        },
        {
            "id": "02_aerial_rifle_fire",
            "title_kr": "공중 빔 라이플 사격",
            "dalong_ref": "h191_35.jpg",
            "mode": "aerial",
            "weapon": "rifle_shield",
            "root_rot_deg": (8.0, -6.0, 8.0),
            "cam": (-18.0, 8.0, 1.26, 0.0),
            "bones": {
                "waist": (4.0, -14.0, -4.0),
                "neck": (4.0, -48.0, 0.0),          # Looking sharply RIGHT toward rifle aim!
                "shoulder_r": (-42.0, -68.0, -24.0), # Aiming Beam Rifle cleanly to the RIGHT!
                "elbow_r": (-6.0, 0.0, 0.0),
                "shoulder_l": (14.0, -18.0, 32.0),
                "elbow_l": (-68.0, 0.0, 0.0),
                "hip_r": (-26.0, -14.0, -24.0),
                "knee_r": (30.0, 0.0, 0.0),
                "ankle_r": (24.0, 4.0, 10.0),
                "hip_l": (12.0, 18.0, 26.0),
                "knee_l": (48.0, 0.0, 0.0),
                "ankle_l": (28.0, -4.0, -12.0),
                "skirt_f_r": (-34.0, 0.0, 0.0),
                "skirt_f_l": (-14.0, 0.0, 0.0),
            },
        },
        {
            "id": "03_two_hand_snipe",
            "title_kr": "빔 라이플 정조준 사격",
            "dalong_ref": "h191_38.jpg",
            "mode": "aerial",
            "weapon": "rifle_back_shield",
            "root_rot_deg": (8.0, 4.0, -6.0),
            "cam": (-30.0, 8.0, 1.24, 2.0),
            "bones": {
                "waist": (4.0, -24.0, 4.0),
                "neck": (6.0, 24.0, -4.0),          # Chin tucked, eyes locked on target!
                "shoulder_r": (-52.0, 18.0, -18.0), # Raised chest-high aiming cleanly forward!
                "elbow_r": (-6.0, 0.0, 0.0),
                "shoulder_l": (-34.0, -34.0, 22.0), # Sweeping cleanly below chin toward foregrip (never blocks face!)
                "elbow_l": (-56.0, 0.0, 0.0),
                "hip_r": (-14.0, -12.0, -22.0),
                "knee_r": (16.0, 0.0, 0.0),
                "ankle_r": (26.0, 4.0, 10.0),
                "hip_l": (-56.0, 24.0, 26.0),        # Left knee tucked high dynamically!
                "knee_l": (102.0, 0.0, 0.0),
                "ankle_l": (30.0, -6.0, -10.0),
                "skirt_f_r": (-22.0, 0.0, 0.0),
                "skirt_f_l": (-64.0, 0.0, 0.0),
            },
        },
        {
            "id": "04_kneeling_beam_saber",
            "title_kr": "무릎앉아 빔 사벨 발도",
            "dalong_ref": "h191_28.jpg",
            "mode": "ground",
            "weapon": "saber_l",
            "saber_angle_deg": (124.0, -18.0, 0.0),  # Slashing diagonally UPWARD-FORWARD matching Dalong h191_28!
            "root_rot_deg": (-10.0, 0.0, 0.0),
            "cam": (48.0, 10.0, 1.24, 8.0),     # Dramatic 3/4 side showing kneeling & upward pink diagonal blade!
            "bones": {
                "waist": (-14.0, -28.0, 0.0),
                "neck": (4.0, 34.0, 0.0),
                "shoulder_r": (32.0, 18.0, -56.0),   # Right arm swept back for martial balance!
                "elbow_r": (-48.0, 0.0, 0.0),
                "shoulder_l": (-22.0, -14.0, 14.0),  # Left arm gripping saber low-front, blade soaring UP-LEFT!
                "elbow_l": (-34.0, 0.0, 0.0),
                "hip_r": (-84.0, -8.0, -10.0),       # Right thigh forward 90°!
                "knee_r": (90.0, 0.0, 0.0),          # Right foot planted flat!
                "ankle_r": (-6.0, 4.0, 6.0),
                "hip_l": (6.0, 8.0, 10.0),           # Left knee dropped straight to floor!
                "knee_l": (108.0, 0.0, 0.0),
                "ankle_l": (48.0, 0.0, -6.0),
                "skirt_f_r": (-76.0, 0.0, 0.0),
                "skirt_f_l": (-16.0, 0.0, 0.0),
            },
        },
        {
            "id": "05_aerial_saber_charge",
            "title_kr": "공중 빔 사벨 돌격",
            "dalong_ref": "h191_46.jpg",
            "mode": "aerial",
            "weapon": "saber_l",
            "saber_angle_deg": (118.0, 22.0, 0.0),  # Reverse-grip trailing pink blade!
            "root_rot_deg": (12.0, -6.0, 10.0),
            "cam": (-18.0, 4.0, 1.24, 2.0),
            "bones": {
                "waist": (8.0, 18.0, -6.0),
                "neck": (6.0, -16.0, 4.0),
                "shoulder_r": (-124.0, -24.0, -44.0), # Reached heroically UP & OUT — face 100% clear!
                "elbow_r": (-14.0, 0.0, 0.0),
                "shoulder_l": (18.0, 14.0, 64.0),     # Left arm drawing glowing pink saber back!
                "elbow_l": (-30.0, 0.0, 0.0),
                "hip_r": (16.0, -10.0, -18.0),        # Right leg trailing sleek & straight!
                "knee_r": (20.0, 0.0, 0.0),
                "ankle_r": (34.0, 4.0, 8.0),
                "hip_l": (-62.0, 14.0, 18.0),         # Left knee driving forward-up!
                "knee_l": (108.0, 0.0, 0.0),
                "ankle_l": (28.0, -4.0, -8.0),
                "skirt_f_r": (-14.0, 0.0, 0.0),
                "skirt_f_l": (-68.0, 0.0, 0.0),
            },
        },
        {
            "id": "06_katoki_hero_stand",
            "title_kr": "카토키 풀무장 스탠딩",
            "dalong_ref": "h191_02.jpg",
            "mode": "ground",
            "weapon": "rifle_shield",
            "root_rot_deg": (0.0, 0.0, 0.0),
            "cam": (-24.0, -2.0, 1.22, 2.0),     # Heroic slight low-angle box-art stance!
            "bones": {
                "waist": (3.0, -6.0, 0.0),
                "neck": (8.0, 8.0, 0.0),          # Iconic tucked-chin (+X) heroic gaze!
                "shoulder_r": (-6.0, -12.0, -16.0),
                "elbow_r": (-12.0, 0.0, 0.0),
                "shoulder_l": (4.0, -10.0, 14.0),
                "elbow_l": (-18.0, 0.0, 0.0),
                "hip_r": (-5.0, -13.0, -13.0),
                "knee_r": (6.0, 0.0, 0.0),
                "ankle_r": (-2.0, 5.0, 12.0),
                "hip_l": (-4.0, 13.0, 13.0),
                "knee_l": (6.0, 0.0, 0.0),
                "ankle_l": (-2.0, -5.0, -12.0),
                "skirt_f_r": (-10.0, 0.0, 0.0),
                "skirt_f_l": (-10.0, 0.0, 0.0),
            },
        },
    ]

    pose_records: list[dict[str, Any]] = []
    for pcfg in poses:
        # 1. Reset Armature root & all bones cleanly to rest pose first
        arm_obj.location = Vector((0.0, 0.0, 0.0))
        arm_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        for pb in arm_obj.pose.bones:
            pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        bpy.context.view_layer.update()

        # Restore Shield to default forearm parent & unhide both backpack saber hilts
        for sname, (p_obj, p_bone, mpi, wmat) in shield_rest.items():
            so = bpy.data.objects.get(sname)
            if so:
                so.parent = p_obj
                so.parent_type = "BONE"
                so.parent_bone = p_bone
                so.matrix_parent_inverse = mpi.copy()
                so.matrix_world = wmat.copy()
        _set_visible(["PART_B-8_L", "PART_B-9_L", "PART_B-8_R", "PART_B-9_R"], True)

        # 2. Configure weapons for this pose (while at rest pose so parenting is exact!)
        temp_objs: list[Any] = []
        wmode = pcfg["weapon"]
        if wmode == "rifle_shield":
            _set_visible(RIFLE_IDS, True)
            _set_visible(SHIELD_IDS, True)
        elif wmode == "rifle_only":
            _set_visible(RIFLE_IDS, True)
            _set_visible(SHIELD_IDS, False)
        elif wmode == "rifle_back_shield":
            _set_visible(RIFLE_IDS, True)
            _set_visible(SHIELD_IDS, True)
            # Mount Shield cleanly onto the Gundam's Backpack (JNT_full_waist)!
            pb_w = arm_obj.pose.bones["JNT_full_waist"]
            bmat = arm_obj.matrix_world @ pb_w.matrix
            tmat = Matrix.Translation(pb_w.tail - pb_w.head)
            inv_w = (bmat @ tmat).inverted()
            # Shield original rest center is around (25, 0, 72); rotate +90 around Z so red face points BACK (+Y) and place at backpack (0, 17, 94)!
            b7 = bpy.data.objects.get("PART_B-7")
            if b7:
                orig_b7 = b7.matrix_world.copy()
                target_b7 = Matrix.Translation(Vector((8.0, 17.5, 108.0))) @ Matrix.Rotation(math.radians(90.0), 4, "Z") @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Rotation(math.radians(-8.0), 4, "X")
                delta = target_b7 @ orig_b7.inverted()
                for sname in SHIELD_IDS:
                    so = bpy.data.objects.get(sname)
                    if so:
                        new_w = delta @ so.matrix_world
                        so.parent = arm_obj
                        so.parent_type = "BONE"
                        so.parent_bone = "JNT_full_waist"
                        so.matrix_parent_inverse = inv_w.copy()
                        so.matrix_world = new_w
        elif wmode == "saber_l":
            _set_visible(RIFLE_IDS, False)
            _set_visible(SHIELD_IDS, False)
            _set_visible(["PART_B-8_L", "PART_B-9_L"], False)  # Drawn from left backpack rack!
            temp_objs.extend(
                _build_handheld_saber(
                    arm_obj, "JNT_full_elbow_l", "PART_C-11", 1.0, pcfg.get("saber_angle_deg", (-45.0, 15.0, 0.0))
                )
            )

        # 3. Apply Pose Bone rotations & Root orientation!
        for short_name, (rx, ry, rz) in pcfg["bones"].items():
            bname = f"JNT_full_{short_name}"
            if bname in arm_obj.pose.bones:
                arm_obj.pose.bones[bname].rotation_euler = Euler(
                    (math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ"
                )
        rrx, rry, rrz = pcfg.get("root_rot_deg", (0.0, 0.0, 0.0))
        arm_obj.rotation_euler = Euler((math.radians(rrx), math.radians(rry), math.radians(rrz)), "XYZ")
        bpy.context.view_layer.update()

        # 4. Grounding vs Aerial Action Base placement
        if pcfg["mode"] == "ground":
            stand.hide_render = True
            stand.hide_viewport = True
            floor.hide_render = False
            floor.hide_viewport = False
            # Plant lowest body mesh vertex cleanly onto studio floor Z = 0.0!
            min_z = 1e9
            for mo in body_meshes:
                for corner in mo.bound_box:
                    wc = mo.matrix_world @ Vector(corner)
                    min_z = min(min_z, wc.z)
            if min_z < 1e8:
                arm_obj.location.z -= min_z
        else:
            stand.hide_render = False
            stand.hide_viewport = False
            floor.hide_render = False
            floor.hide_viewport = False
            # Lift Gundam cleanly onto the Action Base top peg at (0, 1.5, 74)!
            pelvis = bpy.data.objects.get("PART_C-31")
            if pelvis:
                p_ctr, _, _ = compute_objects_bbox([pelvis])
                arm_obj.location += Vector((0.0, 1.5, 76.0)) - p_ctr
        bpy.context.view_layer.update()

        # 5. Frame camera cleanly around ALL currently visible Gundam + weapon parts!
        active_meshes = [
            o for o in bpy.data.objects
            if o.type == "MESH" and not o.hide_render
            and (o.name.startswith("PART_") or o.name.startswith("POSE_SABER"))
        ]
        az, el, margin, z_bias = pcfg["cam"]
        _frame_camera_for_pose(cam_obj, target_empty, active_meshes, az, el, margin=margin, target_z_bias=z_bias)

        out_png = OUT_DIR / f"{pcfg['id']}.png"
        scene.render.filepath = str(out_png)
        bpy.ops.render.render(write_still=True)
        print(f"[POSE] Rendered {out_png.name}")
        pose_records.append(
            {
                "id": pcfg["id"],
                "title_kr": pcfg["title_kr"],
                "dalong_ref": pcfg["dalong_ref"],
                "path": out_png,
            }
        )

        # Clean temporary handheld saber objects before next pose
        for to in temp_objs:
            bpy.data.objects.remove(to, do_unlink=True)

    import json
    (OUT_DIR / "pose_manifest.json").write_text(
        json.dumps(
            [{"id": r["id"], "title_kr": r["title_kr"], "dalong_ref": r["dalong_ref"], "path": str(r["path"])} for r in pose_records],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[DONE] All 6 Heroic Pose Shots saved to: {OUT_DIR}")


if __name__ == "__main__":
    if "--sheets-only" in sys.argv:
        import json
        recs = json.loads((OUT_DIR / "pose_manifest.json").read_text(encoding="utf-8"))
        for r in recs:
            r["path"] = Path(r["path"])
        _create_pose_sheets(recs)
        print(f"[SHEETS] Created pose_gallery_sheet.png & pose_vs_dalong.png in {OUT_DIR}")
    else:
        main()
