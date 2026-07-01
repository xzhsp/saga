from __future__ import annotations

import hashlib
import os
import re
import struct
import uuid
import zlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CoverImage:
    """A locally generated cover image suitable for upload.

    `path` points at the on-disk artifact; the runtime uploads it like any
    other image and then assigns it as the article cover.
    """

    asset_id: str
    path: str
    source: str
    width: int
    height: int


def generate_cover_from_template(
    title: str,
    output_dir: str | os.PathLike[str],
    *,
    width: int = 900,
    height: int = 383,
    filename: str | None = None,
) -> CoverImage:
    """Render a template cover PNG with the article title.

    The MVP intentionally stays minimal: solid background plus a single
    title line, generated either via Pillow (when installed) or via a tiny
    pure-Python PNG writer so the wider system can stay test-friendly.
    """

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_name = filename or f"cover_{uuid.uuid4().hex[:8]}.png"
    out_path = out_dir / safe_name

    bg_color = _hash_color(title)
    text_color = _contrast_color(bg_color)

    if not _render_with_pillow(title, out_path, width, height, bg_color, text_color):
        _render_solid_png(out_path, width, height, bg_color)

    return CoverImage(
        asset_id=f"cover_{uuid.uuid4().hex[:8]}",
        path=str(out_path),
        source="template_generated",
        width=width,
        height=height,
    )


def _render_with_pillow(
    title: str,
    out_path: Path,
    width: int,
    height: int,
    bg_color: tuple[int, int, int],
    text_color: tuple[int, int, int],
) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    image = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(image)
    font = _load_font(ImageFont, height)
    lines = _wrap_title(title, width)
    text_block_height = len(lines) * font.size * 1.3
    y = (height - text_block_height) / 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text(
            ((width - text_width) / 2, y),
            line,
            fill=text_color,
            font=font,
        )
        y += font.size * 1.3
    image.save(out_path, format="PNG")
    return True


def _load_font(image_font_module, height: int):
    target_size = max(28, height // 8)
    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            try:
                return image_font_module.truetype(candidate, target_size)
            except OSError:
                continue
    return image_font_module.load_default()


def _wrap_title(title: str, width: int) -> list[str]:
    if not title:
        return [""]
    char_budget = max(8, width // 40)
    chunks: list[str] = []
    current = ""
    for token in re.findall(r"\S+|\s+", title):
        if len(current) + len(token) <= char_budget:
            current += token
        else:
            if current.strip():
                chunks.append(current.strip())
            current = token if not token.isspace() else ""
    if current.strip():
        chunks.append(current.strip())
    return chunks[:3] or [title[:char_budget]]


def _hash_color(seed: str) -> tuple[int, int, int]:
    digest = hashlib.sha1(seed.encode("utf-8")).digest()
    r = 60 + digest[0] % 120
    g = 60 + digest[1] % 120
    b = 60 + digest[2] % 120
    return r, g, b


def _contrast_color(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    luminance = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (20, 20, 20) if luminance > 160 else (240, 240, 240)


def _render_solid_png(
    path: Path,
    width: int,
    height: int,
    color: tuple[int, int, int],
) -> None:
    """Write a valid solid-color PNG without any third-party dependency."""

    raw = bytearray()
    row = b"\x00" + bytes(color) * width
    for _ in range(height):
        raw.extend(row)
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png)
