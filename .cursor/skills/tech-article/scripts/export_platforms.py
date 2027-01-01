#!/usr/bin/env python3
"""Export a docx copy of source.md with local images embedded."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from common import ArticleError, configure_stdio, ensure_dir, load_article
from validate import validate_article


def export_docx(article_dir: Path) -> Path:
    errors, warnings = validate_article(article_dir)
    for warning in warnings:
        print(f"WARNING: {warning}")
    blocking = [item for item in errors if "封面" not in item]
    if blocking:
        raise ArticleError("导出前请先修复校验错误:\n" + "\n".join(blocking))

    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise ArticleError("未找到 pandoc，无法导出 docx。请先安装 pandoc。")

    article = load_article(article_dir)
    slug = str(article["meta"].get("slug") or article_dir.name)
    output_dir = ensure_dir(article["dir"] / "platforms")
    output = output_dir / f"{slug}.docx"
    command = [
        pandoc,
        str(article["source"]),
        "-f",
        "markdown",
        "-t",
        "docx",
        "--resource-path",
        str(article["dir"]),
        "-o",
        str(output),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or str(exc)).strip()
        raise ArticleError(f"docx 导出失败: {detail}") from exc

    for leftover in output_dir.iterdir():
        if leftover.is_file() and leftover.name != output.name:
            leftover.unlink()
    return output


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Export articles/<slug>/source.md to docx.")
    parser.add_argument("article_dir", help="Path to articles/<slug>")
    args = parser.parse_args()
    try:
        output = export_docx(Path(args.article_dir))
    except ArticleError as exc:
        print(f"ERROR: {exc}")
        return 1
    print(f"OK: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
