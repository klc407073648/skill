#!/usr/bin/env python3
"""Generate assets/cover.png from article title, summary, and tags."""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

from common import ArticleError, configure_stdio, ensure_dir, load_article


COVER_SIZE = (1280, 720)
COVER_REL = "assets/cover.png"
FRONT_MATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)

FONT_CANDIDATES = {
    "bold": [
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"),
    ],
    "regular": [
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
    ],
}

ACCENTS = (
    (56, 132, 255),
    (16, 163, 127),
    (217, 119, 6),
    (220, 68, 90),
    (99, 102, 241),
)


def require_pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise ArticleError("生成封面需要 Pillow。请先执行: pip install pillow") from exc
    return Image, ImageDraw, ImageFont


def load_font(ImageFont, weight: str, size: int):
    for path in FONT_CANDIDATES[weight]:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size, index=0)
            except OSError:
                continue
    raise ArticleError("找不到可用的中文字体，无法生成封面。")


def wrap_text(draw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        trial = current + char
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
            continue
        if current:
            lines.append(current)
        current = char
    if current:
        lines.append(current)
    return lines or [""]


def fit_title(draw, ImageFont, title: str, max_width: int, max_lines: int = 3):
    for size in range(64, 35, -2):
        font = load_font(ImageFont, "bold", size)
        lines = wrap_text(draw, title, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
    font = load_font(ImageFont, "bold", 36)
    lines = wrap_text(draw, title, font, max_width)[:max_lines]
    if len(wrap_text(draw, title, font, max_width)) > max_lines:
        last = lines[-1]
        while last and draw.textlength(last + "…", font=font) > max_width:
            last = last[:-1]
        lines[-1] = (last + "…") if last else "…"
    return font, lines


def accent_for(slug: str) -> tuple[int, int, int]:
    digest = hashlib.sha256(slug.encode("utf-8")).digest()
    return ACCENTS[digest[0] % len(ACCENTS)]


def render_cover(article: dict) -> Path:
    Image, ImageDraw, ImageFont = require_pillow()
    meta = article["meta"]
    title = str(meta.get("title") or article["dir"].name)
    summary = str(meta.get("summary") or "")
    author = str(meta.get("author") or "")
    slug = str(meta.get("slug") or article["dir"].name)
    tags = meta.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    tag_text = "  ·  ".join(str(tag) for tag in tags[:3] if str(tag).strip())

    image = Image.new("RGB", COVER_SIZE, (15, 23, 32))
    draw = ImageDraw.Draw(image)
    accent = accent_for(slug)
    draw.rectangle((0, 0, 16, COVER_SIZE[1]), fill=accent)
    draw.rectangle((0, COVER_SIZE[1] - 8, COVER_SIZE[0], COVER_SIZE[1]), fill=accent)

    left = 72
    max_width = COVER_SIZE[0] - left - 72
    kicker_font = load_font(ImageFont, "regular", 24)
    summary_font = load_font(ImageFont, "regular", 28)
    footer_font = load_font(ImageFont, "regular", 22)

    kicker = tag_text or "技术稿"
    draw.text((left, 64), kicker, font=kicker_font, fill=accent)

    title_font, title_lines = fit_title(draw, ImageFont, title, max_width)
    y = 128
    line_gap = int(title_font.size * 1.28)
    for line in title_lines:
        draw.text((left, y), line, font=title_font, fill=(245, 247, 250))
        y += line_gap

    y += 18
    summary_lines = wrap_text(draw, summary, summary_font, max_width)[:3]
    for line in summary_lines:
        draw.text((left, y), line, font=summary_font, fill=(176, 186, 197))
        y += 42

    footer = "  ·  ".join(part for part in (author, slug) if part)
    draw.text((left, COVER_SIZE[1] - 64), footer, font=footer_font, fill=(148, 160, 174))

    output = ensure_dir(article["dir"] / "assets") / "cover.png"
    image.save(output, format="PNG", optimize=True)
    return output


def ensure_cover_reference(article: dict) -> None:
    source = article["source"]
    text = article["text"]
    meta = article["meta"]
    body = article["body"]
    cover = str(meta.get("cover") or "").strip()
    updated = text

    if not cover:
        match = FRONT_MATTER_RE.match(updated)
        if not match:
            raise ArticleError("source.md 必须以 YAML front matter 开头，并用 --- 包裹。")
        front = match.group(1).rstrip() + f"\ncover: {COVER_REL}\n"
        updated = f"---\n{front}---\n{updated[match.end():]}"
        cover = COVER_REL

    if cover not in body and Path(cover).name not in body:
        title = str(meta.get("title") or article["dir"].name)
        insertion = f"![{title}]({cover})\n\n"
        if body.lstrip().startswith("# "):
            first, rest = body.split("\n", 1)
            new_body = first + "\n\n" + insertion + rest.lstrip("\n")
        else:
            new_body = insertion + body
        match = FRONT_MATTER_RE.match(updated)
        if not match:
            raise ArticleError("source.md 必须以 YAML front matter 开头，并用 --- 包裹。")
        updated = updated[: match.end()] + new_body

    if updated != text:
        source.write_text(updated, encoding="utf-8")


def generate_cover(article_dir: Path, *, force: bool = False) -> Path:
    article = load_article(article_dir)
    cover_rel = str(article["meta"].get("cover") or COVER_REL).strip() or COVER_REL
    cover_path = (article["dir"] / cover_rel).resolve()
    if cover_path.is_file() and not force:
        ensure_cover_reference(article)
        return cover_path

    output = render_cover(article)
    if cover_rel != COVER_REL and not cover_path.is_file():
        ensure_dir(cover_path.parent)
        cover_path.write_bytes(output.read_bytes())
        output = cover_path
    ensure_cover_reference(load_article(article_dir))
    return output


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Generate articles/<slug>/assets/cover.png")
    parser.add_argument("article_dir", help="Path to articles/<slug>")
    parser.add_argument("--force", action="store_true", help="Regenerate even if the cover already exists.")
    args = parser.parse_args()
    try:
        output = generate_cover(Path(args.article_dir), force=args.force)
    except ArticleError as exc:
        print(f"ERROR: {exc}")
        return 1
    print(f"OK: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
