"""Universal Dalong.net scraper supporting all Gunpla grades (HG/RG/MG/PG/EG/SD/FM)
and both legacy and modern (2026) Dalong.net page layouts.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image

IMAGE_EXT_RE = re.compile(r"\.(?:jpg|jpeg|png|webp)$", re.IGNORECASE)
URL_KIT_RE = re.compile(r"/reviews/([^/]+)/([^/]+)/", re.IGNORECASE)

USER_AGENT = (
    "GunplaInverseBot/0.1 (+https://github.com/gunpla_inverse; research & local caching)"
)


@dataclass
class AssetEntry:
    category: str
    filename: str
    local_path: str
    source_url: str
    caption: str = ""
    width: int = 0
    height: int = 0
    size_bytes: int = 0


@dataclass
class KitAssetIndex:
    grade: str
    kit_id: str
    base_url: str
    info_url: str
    review_url: str
    kit_name: str = ""
    release_date: str = ""
    price: str = ""
    bandai_url: str = ""
    boxart: AssetEntry | None = None
    box_open_photos: list[AssetEntry] = field(default_factory=list)
    manual_pages: list[AssetEntry] = field(default_factory=list)
    runner_photos: list[AssetEntry] = field(default_factory=list)
    part_layout_photos: list[AssetEntry] = field(default_factory=list)
    decal_photos: list[AssetEntry] = field(default_factory=list)
    review_photos: list[AssetEntry] = field(default_factory=list)
    special_book_pages: list[AssetEntry] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_dalong_url(url: str) -> tuple[str, str]:
    """Extract (grade, kit_id) from any Dalong.net review or info URL."""
    parsed = urlparse(url.strip())
    match = URL_KIT_RE.search(parsed.path)
    if not match:
        raise ValueError(
            f"Unsupported Dalong.net URL format: {url}. "
            "Expected pattern: https://www.dalong.net/reviews/<grade>/<kit_id>/<kit_id>_i.htm"
        )
    grade = match.group(1).lower()
    kit_id = match.group(2).lower()
    return grade, kit_id


def build_kit_urls(grade: str, kit_id: str) -> tuple[str, str, str]:
    """Build canonical (base_url, info_url, review_url) for a Dalong.net kit."""
    grade = grade.strip().lower()
    kit_id = kit_id.strip().lower()
    base_url = f"https://www.dalong.net/reviews/{grade}/{kit_id}/"
    info_url = urljoin(base_url, f"{kit_id}_i.htm")
    review_url = urljoin(base_url, f"{kit_id}_p.htm")
    return base_url, info_url, review_url


def decode_html_bytes(raw: bytes) -> str:
    """Decode Dalong.net HTML cleanly across UTF-8 and legacy CP949/EUC-KR pages."""
    head_sample = raw[:2048].decode("ascii", errors="ignore").lower()
    if "charset=utf-8" in head_sample or "charset=\"utf-8\"" in head_sample:
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            pass
    for enc in ("utf-8", "cp949", "euc-kr"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def classify_info_image(rel_href: str, section_id: str | None, kit_id: str) -> str:
    """Classify an image discovered on `_i.htm` into a canonical asset category."""
    fname = Path(rel_href).name.lower()
    stem = Path(fname).stem

    # Filename rules take priority for unambiguous Dalong conventions
    if re.search(r"_sm\d+$", stem):
        return "special_book_pages"
    if re.search(r"_m\d+$", stem):
        return "manual_pages"
    if re.search(r"_j_", stem):
        return "part_layout_photos"
    if re.search(r"_(?:st|seal|decal|dry|foil)\d*$", stem):
        return "decal_photos"
    if stem == kit_id.lower():
        return "boxart"
    if "_box" in stem:
        return "box_open_photos"
    if re.search(r"_r\d+$", stem) or "_runner" in stem:
        if section_id == "bo":
            return "box_open_photos"
        return "runner_photos"

    # Section-based fallback for modern Dalong 2026 HTML structure
    section_map = {
        "bo": "box_open_photos",
        "m": "manual_pages",
        "r": "runner_photos",
        "pa": "part_layout_photos",
        "p": "part_layout_photos",
        "de": "decal_photos",
    }
    if section_id and section_id.lower() in section_map:
        return section_map[section_id.lower()]

    return "runner_photos"


def _is_thumbnail_or_noise(href: str) -> bool:
    low = href.lower()
    if low.startswith("th/") or "/th/" in low or low.startswith("http"):
        return True
    if not IMAGE_EXT_RE.search(low):
        return True
    return False


def parse_info_html(html: str, base_url: str, kit_id: str) -> dict[str, Any]:
    """Parse `_i.htm` and extract metadata and categorized image URLs."""
    soup = BeautifulSoup(html, "html.parser")
    meta: dict[str, Any] = {
        "kit_name": "",
        "release_date": "",
        "price": "",
        "bandai_url": "",
        "images": [],  # list of (category, rel_href, caption)
    }

    h1 = soup.find("h1", class_="kit-name") or soup.find("title")
    if h1:
        meta["kit_name"] = h1.get_text(strip=True)

    for item in soup.select(".product-meta .meta-item"):
        val_el = item.select_one(".meta-value")
        if not val_el:
            continue
        link = val_el.find("a", href=True)
        if link and "bandai" in link["href"].lower():
            meta["bandai_url"] = link["href"]
        else:
            txt = val_el.get_text(strip=True)
            if re.match(r"^\d{4}\.\d{1,2}$", txt):
                meta["release_date"] = txt
            elif "¥" in txt or "엔" in txt or "JPY" in txt or "00" in txt:
                if not meta["price"] and any(ch.isdigit() for ch in txt):
                    meta["price"] = txt

    seen: set[str] = set()

    # Boxart from product-image block
    prod_img = soup.select_one(".product-image img[src]")
    if prod_img:
        src = prod_img["src"].strip()
        if IMAGE_EXT_RE.search(src) and src not in seen:
            seen.add(src)
            meta["images"].append(("boxart", src, prod_img.get("alt", "Boxart")))

    # All linked full-resolution gallery images
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if _is_thumbnail_or_noise(href):
            continue
        if href in seen:
            continue
        seen.add(href)

        parent_sec = a_tag.find_parent("section")
        section_id = parent_sec.get("id") if parent_sec else None
        caption = a_tag.get("data-caption", "").strip()
        if not caption:
            img_tag = a_tag.find("img")
            if img_tag:
                caption = img_tag.get("alt", "").strip()

        cat = classify_info_image(href, section_id, kit_id)
        meta["images"].append((cat, href, caption))

    return meta


def parse_review_html(html: str) -> list[tuple[str, str]]:
    """Parse `_p.htm` and return list of (rel_href, caption) for review photos."""
    soup = BeautifulSoup(html, "html.parser")
    results: list[tuple[str, str]] = []
    seen: set[str] = set()
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if _is_thumbnail_or_noise(href):
            continue
        if href in seen:
            continue
        seen.add(href)
        caption = a_tag.get("data-caption", "").strip()
        if not caption:
            img_tag = a_tag.find("img")
            if img_tag:
                caption = img_tag.get("alt", "").strip()
        results.append((href, caption))
    return results


def _download_file(
    session: requests.Session,
    url: str,
    dest: Path,
    delay_sec: float = 0.2,
    force: bool = False,
) -> tuple[int, int, int]:
    """Download an image with local caching and return (width, height, size_bytes)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if force or not dest.exists() or dest.stat().st_size == 0:
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        dest.write_bytes(resp.content)
        if delay_sec > 0:
            time.sleep(delay_sec)

    size_bytes = dest.stat().st_size
    width, height = 0, 0
    try:
        with Image.open(dest) as im:
            width, height = im.size
    except Exception:
        pass
    return width, height, size_bytes


def scrape_kit(
    grade: str,
    kit_id: str,
    raw_root: Path = Path("data/raw"),
    include_special_book: bool = False,
    include_review_photos: bool = True,
    max_review_photos: int | None = None,
    delay_sec: float = 0.2,
    force: bool = False,
) -> KitAssetIndex:
    """Download and index all reference assets for a Dalong.net kit."""
    base_url, info_url, review_url = build_kit_urls(grade, kit_id)
    kit_dir = raw_root / grade.lower() / kit_id.lower()
    kit_dir.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    # Fetch and parse info page (_i.htm)
    info_resp = session.get(info_url, timeout=30)
    info_resp.raise_for_status()
    info_html = decode_html_bytes(info_resp.content)
    (kit_dir / f"{kit_id}_i.htm").write_text(info_html, encoding="utf-8")
    info_data = parse_info_html(info_html, base_url, kit_id)

    index = KitAssetIndex(
        grade=grade.lower(),
        kit_id=kit_id.lower(),
        base_url=base_url,
        info_url=info_url,
        review_url=review_url,
        kit_name=info_data["kit_name"],
        release_date=info_data["release_date"],
        price=info_data["price"],
        bandai_url=info_data["bandai_url"],
    )

    category_subdirs = {
        "boxart": "boxart",
        "box_open_photos": "box_open",
        "manual_pages": "manual",
        "runner_photos": "runners",
        "part_layout_photos": "parts",
        "decal_photos": "decals",
        "special_book_pages": "special_book",
        "review_photos": "review",
    }

    for cat, rel_href, caption in info_data["images"]:
        if cat == "special_book_pages" and not include_special_book:
            continue
        full_url = urljoin(base_url, rel_href)
        filename = Path(rel_href).name
        dest = kit_dir / category_subdirs[cat] / filename
        w, h, sz = _download_file(session, full_url, dest, delay_sec=delay_sec, force=force)
        entry = AssetEntry(
            category=cat,
            filename=filename,
            local_path=dest.as_posix(),
            source_url=full_url,
            caption=caption,
            width=w,
            height=h,
            size_bytes=sz,
        )
        if cat == "boxart":
            index.boxart = entry
        else:
            getattr(index, cat).append(entry)

    # Fetch and parse review page (_p.htm)
    if include_review_photos:
        try:
            rev_resp = session.get(review_url, timeout=30)
            rev_resp.raise_for_status()
            rev_html = decode_html_bytes(rev_resp.content)
            (kit_dir / f"{kit_id}_p.htm").write_text(rev_html, encoding="utf-8")
            rev_imgs = parse_review_html(rev_html)
            if max_review_photos is not None:
                rev_imgs = rev_imgs[:max_review_photos]
            for rel_href, caption in rev_imgs:
                full_url = urljoin(base_url, rel_href)
                filename = Path(rel_href).name
                dest = kit_dir / "review" / filename
                w, h, sz = _download_file(
                    session, full_url, dest, delay_sec=delay_sec, force=force
                )
                index.review_photos.append(
                    AssetEntry(
                        category="review_photos",
                        filename=filename,
                        local_path=dest.as_posix(),
                        source_url=full_url,
                        caption=caption,
                        width=w,
                        height=h,
                        size_bytes=sz,
                    )
                )
        except requests.RequestException as exc:
            print(f"[WARN] Could not fetch review page {review_url}: {exc}")

    manifest_path = kit_dir / "asset_index.json"
    manifest_path.write_text(
        json.dumps(index.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape reference assets from Dalong.net")
    parser.add_argument("--url", type=str, help="Dalong.net kit URL (e.g. .../hg/h191/h191_i.htm)")
    parser.add_argument("--grade", type=str, help="Grade code (e.g. hg, rg, mg, pg)")
    parser.add_argument("--kit", type=str, help="Kit ID (e.g. h191)")
    parser.add_argument("--raw-root", type=Path, default=Path("data/raw"))
    parser.add_argument("--include-special-book", action="store_true")
    parser.add_argument("--max-review", type=int, default=12)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    if args.url:
        grade, kit_id = parse_dalong_url(args.url)
    elif args.grade and args.kit:
        grade, kit_id = args.grade, args.kit
    else:
        parser.error("Provide either --url or both --grade and --kit.")

    idx = scrape_kit(
        grade=grade,
        kit_id=kit_id,
        raw_root=args.raw_root,
        include_special_book=args.include_special_book,
        max_review_photos=args.max_review,
        force=args.force,
    )
    print(
        f"[OK] Indexed {idx.grade}/{idx.kit_id} ({idx.kit_name}): "
        f"{len(idx.manual_pages)} manual, {len(idx.runner_photos)} runners, "
        f"{len(idx.part_layout_photos)} part layouts, {len(idx.review_photos)} reviews"
    )


if __name__ == "__main__":
    main()
