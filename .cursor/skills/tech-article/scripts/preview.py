#!/usr/bin/env python3
"""Generate a local HTML preview for an article."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import ArticleError, configure_stdio, load_article, markdown_to_html, wrap_html_document
from generate_cover import generate_cover
from validate import validate_article


def build_preview(article_dir: Path) -> Path:
    generate_cover(article_dir)
    errors, warnings = validate_article(article_dir)
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        raise ArticleError("预览前请先修复校验错误:\n" + "\n".join(errors))

    article = load_article(article_dir)
    title = str(article["meta"].get("title") or article["dir"].name)
    summary = str(article["meta"].get("summary") or "")
    body = article["body"]
    body_html = markdown_to_html(body)
    parts: list[str] = []
    if not body.lstrip().startswith("# "):
        parts.append(f"<h1>{title}</h1>")
        if summary:
            parts.append(f"<p><strong>摘要：</strong>{summary}</p>")
        parts.append(body_html)
    else:
        if summary and "</h1>" in body_html:
            heading, rest = body_html.split("</h1>", 1)
            parts.append(heading + "</h1>")
            parts.append(f"<p><strong>摘要：</strong>{summary}</p>")
            parts.append(rest.lstrip("\n"))
        else:
            if summary:
                parts.append(f"<p><strong>摘要：</strong>{summary}</p>")
            parts.append(body_html)
    output = article["dir"] / "preview.html"
    output.write_text(wrap_html_document(title, "\n".join(parts)), encoding="utf-8")
    return output


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Generate articles/<slug>/preview.html")
    parser.add_argument("article_dir", help="Path to articles/<slug>")
    args = parser.parse_args()
    try:
        output = build_preview(Path(args.article_dir))
    except ArticleError as exc:
        print(f"ERROR: {exc}")
        return 1
    print(f"OK: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
