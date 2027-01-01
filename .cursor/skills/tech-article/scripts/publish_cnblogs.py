#!/usr/bin/env python3
"""Create or publish a cnblogs post through the official OpenAPI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import (
    ArticleError,
    configure_stdio,
    http_json,
    load_article,
    load_credentials,
    require_confirm,
    write_json,
)
from validate import validate_article


API_BASE = "https://i.cnblogs.com/openapi/v1"


def cnblogs_headers(pat: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {pat}",
        "Authorization-Type": "pat",
        "Content-Type": "application/json",
    }


def publish_cnblogs(article_dir: Path, confirmed: bool, publish: bool) -> dict:
    action = "发布博客园文章" if publish else "写入博客园草稿"
    require_confirm(confirmed, action)
    errors, warnings = validate_article(article_dir)
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        raise ArticleError("提交博客园前请先修复校验错误:\n" + "\n".join(errors))

    creds = load_credentials()["cnblogs"]
    pat = str(creds.get("pat") or "")
    if not pat:
        raise ArticleError("缺少博客园 PAT。请配置 ~/.tech-article/credentials.json 或 CNBLOGS_PAT。")

    article = load_article(article_dir)
    meta = article["meta"]
    tags = meta.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    payload = {
        "title": str(meta.get("title") or ""),
        "body": article["body"],
        "description": str(meta.get("summary") or ""),
        "postFormat": "Markdown",
        "isPublished": bool(publish),
        "isAllowComments": True,
        "isAigc": bool(creds.get("is_aigc", True)),
        "tags": tags,
    }
    status, data = http_json(
        f"{API_BASE}/posts",
        method="POST",
        headers=cnblogs_headers(pat),
        payload=payload,
    )
    if status >= 400 or not isinstance(data, dict) or data.get("success") is False:
        raise ArticleError(f"博客园接口失败 HTTP {status}: {data}")

    value = data.get("value") or {}
    output = {
        "platform": "cnblogs",
        "mode": "publish" if publish else "draft",
        "post_id": value.get("postId"),
        "post_url": value.get("postUrl"),
        "response": data,
    }
    filename = "cnblogs-publish.json" if publish else "cnblogs-draft.json"
    write_json(article["dir"] / "publish" / filename, output)
    return output


def check_cnblogs_status(article_dir: Path, post_id: int | None, url: str | None) -> dict:
    creds = load_credentials()["cnblogs"]
    pat = str(creds.get("pat") or "")
    if not pat:
        raise ArticleError("缺少博客园 PAT。请配置 ~/.tech-article/credentials.json 或 CNBLOGS_PAT。")
    if not post_id and not url:
        draft_file = Path(article_dir) / "publish" / "cnblogs-publish.json"
        alt_file = Path(article_dir) / "publish" / "cnblogs-draft.json"
        source = draft_file if draft_file.is_file() else alt_file
        if source.is_file():
            saved = json.loads(source.read_text(encoding="utf-8"))
            post_id = saved.get("post_id")
            url = saved.get("post_url")
    if not post_id and not url:
        raise ArticleError("查询审核状态需要 --post-id、--url，或已有 publish 结果文件。")

    payload = {"postId": post_id} if post_id else {"url": url}
    status, data = http_json(
        f"{API_BASE}/posts/reviewStatus:check",
        method="POST",
        headers=cnblogs_headers(pat),
        payload=payload,
    )
    if status >= 400:
        raise ArticleError(f"博客园审核查询失败 HTTP {status}: {data}")
    write_json(Path(article_dir) / "publish" / "cnblogs-review.json", data)
    return data if isinstance(data, dict) else {"response": data}


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Publish or draft a cnblogs post.")
    parser.add_argument("article_dir", help="Path to articles/<slug>")
    parser.add_argument("--confirm", action="store_true", help="Required after the user explicitly confirms.")
    parser.add_argument("--publish", action="store_true", help="Publish publicly. Default is draft.")
    parser.add_argument("--check-status", action="store_true", help="Query review status instead of writing.")
    parser.add_argument("--post-id", type=int, help="cnblogs post id for review check.")
    parser.add_argument("--url", help="cnblogs post url for review check.")
    args = parser.parse_args()

    try:
        if args.check_status:
            result = check_cnblogs_status(Path(args.article_dir), args.post_id, args.url)
        else:
            result = publish_cnblogs(Path(args.article_dir), args.confirm, args.publish)
    except ArticleError as exc:
        print(f"ERROR: {exc}")
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
