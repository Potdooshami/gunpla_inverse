"""Post-process Blender rendered frames into Bandai-style Gunpla Video Instruction Manuals.

Produces:
  1. Master Manual Video (`{sub_assembly}_manual.mp4` H.264 + `{sub_assembly}_manual.webp` inline preview):
     - Top 10-Section Major Process Stepper Bar (`1 동체` .. `10 무장`) showing current major step at all times
     - Clean Bandai Chapter Intro Title Cards at the start of each Major Step (1..10)
     - Live Picture-in-Picture (PiP) Incoming Part Callout Panel showing isolated 3D render + runner badge
  2. Individual Major-Step Chapter Videos (`chapters/step_01_body.mp4` .. `step_10_weapons.mp4`)
  3. Dedicated Individual Parts Showcase Video (`parts_showcase.mp4` + `parts_showcase.webp`)
     + Per-Runner Part Videos (`part_videos/runner_<id>_parts.mp4`) with Runner Locator Minimap!
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FRAME_NUM_RE = re.compile(r"(\d+)\.png$", re.IGNORECASE)

MAJOR_STEP_META: dict[int, tuple[str, str, str]] = {
    1: ("동체", "BODY", "step_01_body"),
    2: ("머리", "HEAD", "step_02_head"),
    3: ("오른팔", "RIGHT ARM", "step_03_right_arm"),
    4: ("왼팔", "LEFT ARM", "step_04_left_arm"),
    5: ("상반신", "UPPER BODY", "step_05_upper_body"),
    6: ("오른다리", "RIGHT LEG", "step_06_right_leg"),
    7: ("왼다리", "LEFT LEG", "step_07_left_leg"),
    8: ("허리", "WAIST", "step_08_waist"),
    9: ("본체", "FULL BODY", "step_09_full_body"),
    10: ("무장", "WEAPONS", "step_10_weapons"),
}


def _find_ffmpeg() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        r"C:\Windows\Fonts\malgunbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    if len(h) == 6:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return (180, 185, 195)


def _encode_h264(frames: list[Image.Image], out_path: Path, fps: int) -> None:
    if not frames:
        return
    w, h = frames[0].size
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = _find_ffmpeg()
    if ffmpeg_exe:
        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-profile:v",
            "baseline",
            "-level",
            "3.1",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "20",
            "-movflags",
            "+faststart",
            str(out_path),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        for fr in frames:
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg H.264 encoding failed for {out_path}: {stderr[-300:]}")
    else:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_path), fourcc, float(fps), (w, h))
        for fr in frames:
            writer.write(cv2.cvtColor(np.array(fr), cv2.COLOR_RGB2BGR))
        writer.release()


def _save_webp(frames: list[Image.Image], out_path: Path, fps: int, width: int = 640) -> None:
    if not frames:
        return
    w, h = frames[0].size
    p_size = (width, int(round(width * h / max(w, 1))))
    previews = [fr.resize(p_size, Image.Resampling.LANCZOS) for fr in frames]
    duration_ms = max(40, int(round(1000.0 / max(fps, 1))))
    previews[0].save(
        str(out_path),
        format="WEBP",
        save_all=True,
        append_images=previews[1:],
        duration=duration_ms,
        loop=0,
        quality=76,
        method=4,
    )


def _find_segment(segments: list[dict[str, Any]], frame_num: int) -> dict[str, Any]:
    for seg in segments:
        if seg["frame_start"] <= frame_num <= seg["frame_end"]:
            return seg
    return segments[-1] if segments else {"badge": "MANUAL", "caption": ""}


def _parse_major_step(seg: dict[str, Any]) -> int | None:
    badge = str(seg.get("badge", ""))
    m = re.match(r"STEP\s+(\d+)", badge)
    if m:
        return int(m.group(1))
    return None


def _draw_major_stepper_bar(
    draw: ImageDraw.ImageDraw,
    w: int,
    active_major: int | None,
    font_pill: Any,
) -> None:
    """Draw persistent 10-section Bandai major step bar right below the top title header."""
    y0, y1 = 44, 70
    draw.rectangle([0, y0, w, y1], fill=(12, 16, 24, 215))
    pad = 6
    cell_w = (w - pad * 11) / 10.0
    for idx in range(1, 11):
        kr, _, _ = MAJOR_STEP_META[idx]
        x0 = int(pad + (idx - 1) * (cell_w + pad))
        x1 = int(x0 + cell_w)
        if active_major == idx:
            fill = (214, 38, 48, 248)
            outline = (242, 198, 48, 255)
            txt_col = (255, 255, 255, 255)
        elif active_major is not None and idx < active_major:
            fill = (34, 62, 54, 215)
            outline = (78, 152, 126, 200)
            txt_col = (195, 232, 215, 255)
        else:
            fill = (28, 36, 50, 195)
            outline = (58, 70, 92, 180)
            txt_col = (150, 164, 188, 230)
        draw.rounded_rectangle([x0, y0 + 3, x1, y1 - 3], radius=4, fill=fill, outline=outline, width=1)
        draw.text((x0 + 6, y0 + 6), f"{idx}.{kr}", fill=txt_col, font=font_pill)


def _render_chapter_title_card(
    w: int,
    h: int,
    major_step: int,
    kit_id: str,
    kit_name: str,
    step_part_codes: list[str],
    part_cards_dir: Path,
) -> Image.Image:
    """Render a crisp Bandai-manual-style Major Step Chapter Intro Title Card."""
    kr, en, _ = MAJOR_STEP_META.get(major_step, (f"공정 {major_step}", f"STEP {major_step}", f"step_{major_step:02d}"))
    card = Image.new("RGB", (w, h), (15, 20, 30))
    draw = ImageDraw.Draw(card)

    # Top accent stripe & 10-step progress bar
    draw.rectangle([0, 0, w, 44], fill=(22, 29, 44))
    draw.text((20, 12), f"{kit_id}  |  {kit_name}", fill=(225, 232, 245), font=_load_font(18))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    _draw_major_stepper_bar(ImageDraw.Draw(ov), w, major_step, _load_font(11))
    card = Image.alpha_composite(card.convert("RGBA"), ov).convert("RGB")
    draw = ImageDraw.Draw(card)

    # Center chapter banner
    draw.rounded_rectangle([60, 110, w - 60, 265], radius=12, fill=(24, 33, 50), outline=(235, 185, 36), width=2)
    draw.rounded_rectangle([88, 132, 295, 174], radius=6, fill=(214, 38, 48))
    draw.text((104, 141), f"MAJOR STEP {major_step:02d} / 10", fill=(255, 255, 255), font=_load_font(20))
    draw.text((88, 188), f"제 {major_step} 공정 : {kr} ({en})", fill=(248, 250, 255), font=_load_font(34))

    # Strip of up to 5 isolated part cards used in this major step!
    unique_codes = list(dict.fromkeys(step_part_codes))[:6]
    if unique_codes:
        draw.text((64, 286), f"사용 파츠 미리보기 ({len(dict.fromkeys(step_part_codes))}종):", fill=(235, 185, 36), font=_load_font(16))
        box_w, box_h = 132, 132
        gap = 12
        start_x = 64
        for idx, code in enumerate(unique_codes):
            bx = start_x + idx * (box_w + gap)
            by = 316
            draw.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=8, fill=(28, 36, 52), outline=(72, 88, 116), width=1)
            cpath = part_cards_dir / f"{code}.png"
            if cpath.exists():
                cim = Image.open(cpath).convert("RGBA")
                cim.thumbnail((box_w - 14, box_h - 32), Image.Resampling.LANCZOS)
                cx = bx + (box_w - cim.width) // 2
                cy = by + 6 + (box_h - 30 - cim.height) // 2
                card.paste(cim, (cx, cy), cim)
            draw.text((bx + 10, by + box_h - 24), code, fill=(245, 248, 255), font=_load_font(15))
    return card


def _generate_parts_showcase_videos(
    out_dir: Path,
    blueprint: dict[str, Any],
    part_cards_dir: Path,
    fps: int = 15,
) -> Path | None:
    """Generate dedicated Individual Parts Showcase Video (`parts_showcase.mp4` + `.webp` + per-runner MP4s)."""
    if not part_cards_dir.exists():
        return None
    parts = blueprint.get("parts", [])
    mats = blueprint.get("materials", {})
    runners = {r["runner_id"]: r for r in blueprint.get("runners", [])}

    # Map each manual_part_code -> metadata (count, major_step, runner, material, display_name, runner pos)
    code_info: dict[str, dict[str, Any]] = {}
    step_by_part: dict[str, tuple[int, str]] = {}
    for st in blueprint.get("assembly_steps", []):
        mj = int(st.get("major_step") or 1)
        ss = str(st.get("sub_step") or f"{mj}")
        step_by_part[st["child_part_id"]] = (mj, ss)

    for p in parts:
        code = p.get("manual_part_code") or p["part_id"]
        if code not in code_info:
            rid = p["runner_id"]
            r_cfg = runners.get(rid, {})
            fw, fh = r_cfg.get("frame_size_mm", [180.0, 140.0])
            pos = p.get("runner_placement", {}).get("position_mm", [0.0, 0.0, 0.0])
            u = max(0.04, min(0.96, pos[0] / max(fw, 1.0) + 0.5))
            v = max(0.04, min(0.96, 0.5 - pos[1] / max(fh, 1.0)))
            mj, ss = step_by_part.get(p["part_id"], (1, "1-1"))
            code_info[code] = {
                "code": code,
                "name": p["display_name"],
                "runner_id": rid,
                "material_ref": p["material_ref"],
                "mat_hex": mats.get(p["material_ref"], {}).get("hex", "#CCCCCC"),
                "mat_label": mats.get(p["material_ref"], {}).get("label", p["material_ref"]),
                "count": 1,
                "major_step": mj,
                "sub_step": ss,
                "uv": (u, v),
            }
        else:
            code_info[code]["count"] += 1

    # Load orthographic runner minimaps for exact part locator crosshairs!
    runner_thumbs: dict[str, Image.Image] = {}
    for rid in runners:
        rp = out_dir / "renders" / f"runner_ortho_{rid}.png"
        if rp.exists():
            im = Image.open(rp).convert("RGBA")
            bg = Image.new("RGBA", im.size, (26, 33, 48, 255))
            comp = Image.alpha_composite(bg, im).convert("RGB")
            comp.thumbnail((250, 175), Image.Resampling.LANCZOS)
            runner_thumbs[rid] = comp

    w, h = 960, 540
    f_hdr = _load_font(20)
    f_big = _load_font(44)
    f_sub = _load_font(20)
    f_sm = _load_font(15)

    all_frames: list[Image.Image] = []
    per_runner_frames: dict[str, list[Image.Image]] = {}
    kit_name = blueprint["kit_meta"]["name"]

    # Sort parts cleanly by Runner (A, B, C, PC-002) then numeric code
    def _sort_key(item: tuple[str, dict[str, Any]]) -> tuple[int, int, str]:
        code, info = item
        r_ord = {"A": 0, "B": 1, "C": 2, "PC-002": 3}.get(info["runner_id"], 9)
        m = re.search(r"(\d+)", code)
        num = int(m.group(1)) if m else 999
        return (r_ord, num, code)

    sorted_items = sorted(code_info.items(), key=_sort_key)
    total_unique = len(sorted_items)

    for idx, (code, info) in enumerate(sorted_items, start=1):
        cpath = part_cards_dir / f"{code}.png"
        if not cpath.exists():
            continue
        p_im = Image.open(cpath).convert("RGBA")
        rid = info["runner_id"]
        mj = info["major_step"]
        kr, en, _ = MAJOR_STEP_META.get(mj, ("조립", "BUILD", ""))

        # Create 6 frames per part (0.4s @ 15fps -> ~34s full 84-part catalog video!) with smooth zoom
        part_clip: list[Image.Image] = []
        for f_i in range(6):
            canvas = Image.new("RGB", (w, h), (16, 21, 32))
            draw = ImageDraw.Draw(canvas)
            # Top bar
            draw.rectangle([0, 0, w, 46], fill=(24, 32, 48))
            draw.text((20, 12), f"1:1 PARTS CATALOG  |  {kit_name}", fill=(240, 244, 252), font=f_hdr)
            draw.rounded_rectangle([w - 170, 8, w - 18, 38], radius=6, fill=(214, 38, 48))
            draw.text((w - 150, 12), f"PART {idx:02d}/{total_unique:02d}", fill=(255, 255, 255), font=_load_font(16))

            # Left showcase stage for isolated 3D part
            draw.rounded_rectangle([24, 66, 560, h - 28], radius=12, fill=(32, 40, 56), outline=(66, 82, 110), width=2)
            zoom = 1.0 + 0.08 * (f_i / 5.0)
            tw, th = int(460 * zoom), int(350 * zoom)
            scaled = p_im.resize((tw, th), Image.Resampling.LANCZOS)
            px = 24 + (536 - scaled.width) // 2
            py = 66 + ((h - 94) - scaled.height) // 2
            canvas.paste(scaled, (px, py), scaled)

            # Right spec sheet + Runner Locator Minimap
            rx = 584
            swatch = _hex_to_rgb(info["mat_hex"])
            draw.rounded_rectangle([rx, 66, w - 24, 108], radius=6, fill=swatch, outline=(235, 240, 248), width=1)
            lum = 0.299 * swatch[0] + 0.587 * swatch[1] + 0.114 * swatch[2]
            sw_txt = (20, 24, 32) if lum > 155 else (250, 252, 255)
            draw.text((rx + 14, 76), f"RUNNER {rid}  ·  {info['mat_label']}", fill=sw_txt, font=_load_font(17))

            draw.text((rx, 122), code, fill=(250, 252, 255), font=f_big)
            draw.rounded_rectangle([rx + 175, 134, rx + 255, 168], radius=6, fill=(40, 52, 74))
            draw.text((rx + 194, 140), f"x {info['count']}", fill=(242, 198, 48), font=_load_font(20))

            draw.text((rx, 182), info["name"][:34], fill=(215, 224, 238), font=f_sub)
            draw.text((rx, 214), f"사용 공정: STEP {mj} ({kr} / {en})  [{info['sub_step']}]", fill=(130, 218, 255), font=f_sm)

            # Mini Runner Locator Map with glowing gold crosshair!
            draw.text((rx, 254), f"RUNNER {rid} 위치 (1급 레퍼런스 기준):", fill=(235, 185, 36), font=f_sm)
            draw.rounded_rectangle([rx, 278, w - 24, h - 28], radius=10, fill=(22, 28, 42), outline=(70, 86, 114), width=1)
            rth = runner_thumbs.get(rid)
            if rth is not None:
                mx = rx + ((w - 24 - rx) - rth.width) // 2
                my = 278 + ((h - 306) - rth.height) // 2
                canvas.paste(rth, (mx, my))
                u, v = info["uv"]
                cx = mx + int(u * rth.width)
                cy = my + int(v * rth.height)
                draw.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], outline=(255, 210, 40), width=3)
                draw.line([cx - 18, cy, cx + 18, cy], fill=(255, 60, 60), width=2)
                draw.line([cx, cy - 18, cx, cy + 18], fill=(255, 60, 60), width=2)

            part_clip.append(canvas)

        all_frames.extend(part_clip)
        per_runner_frames.setdefault(rid, []).extend(part_clip)

    if not all_frames:
        return None

    showcase_mp4 = out_dir / "parts_showcase.mp4"
    _encode_h264(all_frames, showcase_mp4, fps=fps)
    # Compact WebP preview (2 frames per part so file stays crisp & lightweight)
    _save_webp(all_frames[::3], out_dir / "parts_showcase.webp", fps=5, width=640)

    pv_dir = out_dir / "part_videos"
    pv_dir.mkdir(parents=True, exist_ok=True)
    for rid, rframes in per_runner_frames.items():
        _encode_h264(rframes, pv_dir / f"runner_{rid}_parts.mp4", fps=fps)
    return showcase_mp4


def composite_manual_video(
    out_dir: Path,
    sub_assembly: str,
    fps: int = 30,
    frame_step: int = 2,
    blueprint: dict[str, Any] | None = None,
) -> Path:
    """Overlay Bandai-manual 10-step HUD, Chapter Title Cards, & Live PiP Part Callouts, then encode H.264 MP4s."""
    frames_dir = out_dir / "video_frames"
    script_path = out_dir / "video_script.json"
    if not frames_dir.exists() or not script_path.exists():
        raise FileNotFoundError(f"Missing video frames or video_script.json in {out_dir}")

    script = json.loads(script_path.read_text(encoding="utf-8"))
    segments = script.get("segments", [])
    total_frames = int(script.get("total_frames", 240))
    kit_name = script.get("kit_name", "Gunpla Kit")
    kit_id = script.get("kit_id", "").upper()
    is_full = sub_assembly == "full"

    png_files = sorted(frames_dir.glob("*.png"))
    if not png_files:
        raise RuntimeError(f"No PNG frames found in {frames_dir}")

    sample = Image.open(png_files[0])
    w, h = sample.size
    sample.close()

    mp4_path = out_dir / f"{sub_assembly}_manual.mp4"
    webp_path = out_dir / f"{sub_assembly}_manual.webp"
    effective_fps = max(10, int(round(fps / max(frame_step, 1))))

    part_cards_dir = out_dir / "renders" / "part_cards"
    part_meta_by_code: dict[str, dict[str, Any]] = {}
    mats = (blueprint or {}).get("materials", {})
    for p in (blueprint or {}).get("parts", []):
        code = p.get("manual_part_code") or p["part_id"]
        if code not in part_meta_by_code:
            part_meta_by_code[code] = {
                "name": p["display_name"],
                "runner_id": p["runner_id"],
                "hex": mats.get(p["material_ref"], {}).get("hex", "#CCCCCC"),
                "label": mats.get(p["material_ref"], {}).get("label", p["material_ref"]),
            }

    # Collect part codes per major step for chapter title cards
    codes_by_major: dict[int, list[str]] = {}
    for seg in segments:
        mj = _parse_major_step(seg)
        if mj is not None:
            hl = seg.get("highlight_parts", [])
            if hl:
                for token in str(hl[0]).split("+"):
                    codes_by_major.setdefault(mj, []).append(token.strip())

    font_title = _load_font(19)
    font_badge = _load_font(17)
    font_caption = _load_font(20)
    font_small = _load_font(14)
    font_pill = _load_font(11)
    font_pip_code = _load_font(20)
    font_pip_sm = _load_font(12)

    card_cache: dict[str, Image.Image] = {}

    def _get_card(code: str) -> Image.Image | None:
        if code in card_cache:
            return card_cache[code]
        p = part_cards_dir / f"{code}.png"
        if p.exists():
            im = Image.open(p).convert("RGBA")
            im.thumbnail((176, 128), Image.Resampling.LANCZOS)
            card_cache[code] = im
            return im
        return None

    composed_frames: list[Image.Image] = []
    chapter_frames: dict[int, list[Image.Image]] = {}
    seen_majors: set[int] = set()

    for png in png_files:
        m = FRAME_NUM_RE.search(png.name)
        frame_num = int(m.group(1)) if m else 1
        seg = _find_segment(segments, frame_num)
        major_step = _parse_major_step(seg) if is_full else None

        # Insert brief Bandai Chapter Intro Title Card right before each new Major Step (1..10)!
        if is_full and major_step is not None and major_step not in seen_majors:
            seen_majors.add(major_step)
            tcard = _render_chapter_title_card(
                w, h, major_step, kit_id, kit_name, codes_by_major.get(major_step, []), part_cards_dir
            )
            card_hold = max(9, int(round(effective_fps * 0.7)))  # ~0.7s crisp chapter intro at any fps
            for _ in range(card_hold):
                composed_frames.append(tcard)
                chapter_frames.setdefault(major_step, []).append(tcard)

        im = Image.open(png).convert("RGBA")
        overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Top translucent header bar
        draw.rectangle([0, 0, w, 44], fill=(15, 20, 30, 205))
        draw.text((18, 11), f"{kit_id}  |  {kit_name}", fill=(240, 244, 250, 255), font=font_title)

        # Top-right step badge pill
        badge_text = seg.get("badge", "MANUAL")
        badge_w = max(130, len(badge_text) * 12 + 28)
        draw.rounded_rectangle(
            [w - badge_w - 18, 7, w - 18, 37],
            radius=6,
            fill=(210, 38, 48, 245),
        )
        draw.text((w - badge_w - 4, 11), badge_text, fill=(255, 255, 255, 255), font=font_badge)

        # Persistent 10-Section Major Stepper Bar for full manual!
        if is_full:
            _draw_major_stepper_bar(draw, w, major_step, font_pill)

        # Live PiP Incoming Part Callout Panel (top-right under stepper bar!)
        pip_code: str | None = None
        if is_full and seg.get("type") == "assemble_step":
            hl = seg.get("highlight_parts", [])
            if hl:
                pip_code = str(hl[0]).split("+")[0].strip()

        pip_im = _get_card(pip_code) if pip_code else None
        if pip_code and pip_im is not None:
            px0, py0, px1, py1 = w - 216, 82, w - 14, 278
            draw.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=(16, 22, 34, 222), outline=(235, 185, 36, 230), width=2)
            pinfo = part_meta_by_code.get(pip_code, {})
            sw = _hex_to_rgb(pinfo.get("hex", "#CCCCCC"))
            draw.rounded_rectangle([px0 + 8, py0 + 8, px1 - 8, py0 + 34], radius=5, fill=(*sw, 245))
            lum = 0.299 * sw[0] + 0.587 * sw[1] + 0.114 * sw[2]
            stxt = (18, 22, 30, 255) if lum > 155 else (250, 252, 255, 255)
            draw.text((px0 + 16, py0 + 13), f"RUNNER {pinfo.get('runner_id', '?')}  |  {pip_code}", fill=stxt, font=font_pip_sm)
            draw.text((px0 + 12, py1 - 24), pinfo.get("name", pip_code)[:24], fill=(225, 232, 245, 255), font=font_pip_sm)

        # Bottom instruction callout banner + progress bar
        draw.rectangle([0, h - 60, w, h], fill=(15, 20, 30, 215))
        caption = seg.get("caption", "")
        draw.text((20, h - 49), caption[:78], fill=(248, 250, 252, 255), font=font_caption)

        prog = min(1.0, max(0.0, frame_num / max(total_frames, 1)))
        bar_x0, bar_x1, bar_y = 20, w - 120, h - 15
        draw.rectangle([bar_x0, bar_y, bar_x1, bar_y + 6], fill=(60, 70, 88, 220))
        draw.rectangle(
            [bar_x0, bar_y, int(bar_x0 + (bar_x1 - bar_x0) * prog), bar_y + 6],
            fill=(235, 185, 36, 255),
        )
        draw.text(
            (w - 104, h - 21),
            f"F {frame_num:03d}/{total_frames:03d}",
            fill=(190, 200, 215, 255),
            font=font_small,
        )

        composed = Image.alpha_composite(im, overlay)
        if pip_code and pip_im is not None:
            px0, py0, px1, py1 = w - 216, 82, w - 14, 278
            cx = px0 + (202 - pip_im.width) // 2
            cy = py0 + 38 + (132 - pip_im.height) // 2
            composed.paste(pip_im, (cx, cy), pip_im)
        rgb_fr = composed.convert("RGB")
        composed_frames.append(rgb_fr)
        if is_full and major_step is not None:
            chapter_frames.setdefault(major_step, []).append(rgb_fr)

    # 1. Encode Master H.264 Manual Video + Inline Animated WebP
    _encode_h264(composed_frames, mp4_path, fps=effective_fps)
    # Keep WebP snappy (~180 frames max, crisp 720px width)
    webp_stride = max(1, len(composed_frames) // 180)
    _save_webp(composed_frames[::webp_stride], webp_path, fps=max(10, int(round(effective_fps / webp_stride))), width=720)

    # 2. Encode 10 Standalone Major-Step Chapter Videos (`chapters/step_01_body.mp4` .. `step_10_weapons.mp4`)
    if is_full and chapter_frames:
        chap_dir = out_dir / "chapters"
        chap_dir.mkdir(parents=True, exist_ok=True)
        for mj, cframes in sorted(chapter_frames.items()):
            _, _, slug = MAJOR_STEP_META.get(mj, ("", "", f"step_{mj:02d}"))
            _encode_h264(cframes, chap_dir / f"{slug}.mp4", fps=effective_fps)

    # 3. Encode Dedicated Individual Parts Showcase Video (`parts_showcase.mp4` + `.webp` + `part_videos/runner_*.mp4`)
    if is_full and blueprint is not None:
        _generate_parts_showcase_videos(out_dir, blueprint, part_cards_dir, fps=effective_fps)

    return mp4_path
