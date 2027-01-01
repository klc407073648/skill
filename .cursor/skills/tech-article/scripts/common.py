#!/usr/bin/env python3
"""Shared helpers for the tech-article skill."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from html import escape
from pathlib import Path
from typing import Any


FRONT_MATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z", re.S)
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^```([^\n`]*)\s*$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HOME_CREDENTIALS = Path.home() / ".tech-article" / "credentials.json"


class ArticleError(Exception):
    """Raised when an article or credential file is invalid."""


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8")


def char_len(text: str) -> int:
    return len(text or "")


def parse_scalar(raw: str) -> Any:
    value = raw.strip()
    if not value:
        return ""
    if value[0] in "\"'" and value[-1] == value[0] and len(value) >= 2:
        return value[1:-1]
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part) for part in inner.split(",")]
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def parse_front_matter(text: str) -> tuple[dict[str, Any], str]:
    match = FRONT_MATTER_RE.match(text)
    if not match:
        raise ArticleError("source.md 必须以 YAML front matter 开头，并用 --- 包裹。")

    meta: dict[str, Any] = {}
    current_list: str | None = None
    for raw_line in match.group(1).splitlines():
        if not raw_line.strip() or raw_line.strip().startswith("#"):
            continue
        if current_list and re.match(r"^\s*-\s+", raw_line):
            meta[current_list].append(parse_scalar(re.sub(r"^\s*-\s+", "", raw_line)))
            continue
        current_list = None
        if ":" not in raw_line:
            raise ArticleError(f"无法解析 front matter 行: {raw_line}")
        key, value = raw_line.split(":", 1)
        key = key.strip()
        if not key:
            raise ArticleError(f"front matter 缺少字段名: {raw_line}")
        if value.strip() == "":
            meta[key] = []
            current_list = key
        else:
            meta[key] = parse_scalar(value)
    return meta, match.group(2).lstrip("\n")


def load_article(article_dir: str | Path) -> dict[str, Any]:
    root = Path(article_dir).resolve()
    source = root / "source.md"
    if not source.is_file():
        raise ArticleError(f"找不到源稿: {source}")
    text = source.read_text(encoding="utf-8")
    meta, body = parse_front_matter(text)
    return {
        "dir": root,
        "source": source,
        "meta": meta,
        "body": body,
        "text": text,
    }


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload: Any) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_credentials() -> dict[str, Any]:
    data: dict[str, Any] = {}
    if HOME_CREDENTIALS.is_file():
        data = json.loads(HOME_CREDENTIALS.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ArticleError("~/.tech-article/credentials.json 必须是 JSON 对象。")

    wechat = dict(data.get("wechat") or {})
    cnblogs = dict(data.get("cnblogs") or {})
    yuque = dict(data.get("yuque") or {})

    wechat["appid"] = os.environ.get("WECHAT_APPID", wechat.get("appid", ""))
    wechat["secret"] = os.environ.get("WECHAT_SECRET", wechat.get("secret", ""))
    cnblogs["pat"] = os.environ.get("CNBLOGS_PAT", cnblogs.get("pat", ""))
    yuque["token"] = os.environ.get("YUQUE_TOKEN", yuque.get("token", ""))
    yuque["namespace"] = os.environ.get("YUQUE_NAMESPACE", yuque.get("namespace", ""))

    return {"wechat": wechat, "cnblogs": cnblogs, "yuque": yuque}


def require_confirm(confirmed: bool, action: str) -> None:
    if not confirmed:
        raise ArticleError(f"{action} 需要用户明确确认后才能执行。请加上 --confirm。")


def http_request(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    timeout: int = 30,
    disable_proxy: bool = False,
) -> tuple[int, bytes]:
    request = urllib.request.Request(url, data=data, method=method)
    for key, value in (headers or {}).items():
        if key.lower() == "content-type" and request.has_header("Content-type"):
            request.remove_header("Content-type")
        request.add_header(key, value)
    handlers: list[Any] = []
    if disable_proxy:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.getcode(), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
    except urllib.error.URLError as exc:
        raise ArticleError(f"请求失败且结果未知，已停止自动重试: {url} ({exc})") from exc


def http_json(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: Any = None,
    timeout: int = 30,
    disable_proxy: bool = False,
) -> tuple[int, Any]:
    body = None
    req_headers = dict(headers or {})
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json; charset=utf-8")
    status, raw = http_request(
        url,
        method=method,
        headers=req_headers,
        data=body,
        timeout=timeout,
        disable_proxy=disable_proxy,
    )
    if not raw:
        return status, {}
    try:
        return status, json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ArticleError(f"接口返回了非 JSON 内容: {url}") from exc


def encode_multipart(fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> tuple[bytes, str]:
    boundary = "----TechArticleBoundary7f3a9c"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(value.encode("utf-8"))
        chunks.append(b"\r\n")
    for name, (filename, content, content_type) in files.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            (
                f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                f"Content-Type: {content_type}\r\n\r\n"
            ).encode("utf-8")
        )
        chunks.append(content)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def guess_content_type(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".bmp": "image/bmp",
        ".webp": "image/webp",
    }.get(suffix, "application/octet-stream")


def inline_format(text: str) -> str:
    placeholders: list[str] = []

    def stash(html: str) -> str:
        placeholders.append(html)
        return f"@@HTML{len(placeholders) - 1}@@"

    def replace_code(match: re.Match[str]) -> str:
        return stash(f"<code>{escape(match.group(1))}</code>")

    def replace_image(match: re.Match[str]) -> str:
        alt = escape(match.group(1))
        src = escape(match.group(2).strip(), quote=True)
        return stash(f'<img alt="{alt}" src="{src}" />')

    def replace_link(match: re.Match[str]) -> str:
        label = escape(match.group(1))
        href = escape(match.group(2).strip(), quote=True)
        return stash(f'<a href="{href}">{label}</a>')

    text = re.sub(r"`([^`]+)`", replace_code, text)
    text = IMAGE_RE.sub(replace_image, text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", replace_link, text)
    text = escape(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    for index, html in enumerate(placeholders):
        text = text.replace(f"@@HTML{index}@@", html)
    return text


def markdown_to_html(markdown: str, *, wechat: bool = False) -> str:
    lines = markdown.replace("\r\n", "\n").split("\n")
    html: list[str] = []
    paragraph: list[str] = []
    list_type: str | None = None
    in_code = False
    code_lang = ""
    code_lines: list[str] = []
    quote_lines: list[str] = []

    styles = {
        "p": "margin: 0 0 1em; line-height: 1.75; font-size: 16px; color: #333;",
        "h1": "margin: 1.2em 0 0.6em; font-size: 22px; line-height: 1.4;",
        "h2": "margin: 1.2em 0 0.6em; font-size: 20px; line-height: 1.4;",
        "h3": "margin: 1.1em 0 0.5em; font-size: 18px; line-height: 1.4;",
        "pre": "margin: 0 0 1em; padding: 12px; overflow: auto; background: #f6f8fa; font-size: 13px; line-height: 1.6;",
        "blockquote": "margin: 0 0 1em; padding: 0 0 0 12px; border-left: 4px solid #ddd; color: #666;",
        "ul": "margin: 0 0 1em 1.2em; padding: 0;",
        "ol": "margin: 0 0 1em 1.2em; padding: 0;",
        "img": "max-width: 100%; height: auto;",
    }

    def tag(name: str, content: str, extra: str = "") -> str:
        if wechat and name in styles:
            return f'<{name} style="{styles[name]}"{extra}>{content}</{name}>'
        return f"<{name}{extra}>{content}</{name}>"

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            html.append(tag("p", inline_format(" ".join(paragraph))))
            paragraph = []

    def flush_list() -> None:
        nonlocal list_type
        if list_type:
            html.append(f"</{list_type}>")
            list_type = None

    def flush_quote() -> None:
        nonlocal quote_lines
        if quote_lines:
            html.append(tag("blockquote", inline_format(" ".join(quote_lines))))
            quote_lines = []

    for line in lines:
        fence = FENCE_RE.match(line)
        if in_code:
            if fence:
                code = escape("\n".join(code_lines))
                lang_attr = f' class="language-{escape(code_lang)}"' if code_lang else ""
                html.append(tag("pre", f"<code{lang_attr}>{code}</code>"))
                in_code = False
                code_lang = ""
                code_lines = []
            else:
                code_lines.append(line)
            continue
        if fence:
            flush_paragraph()
            flush_list()
            flush_quote()
            in_code = True
            code_lang = fence.group(1).strip()
            continue
        if not line.strip():
            flush_paragraph()
            flush_list()
            flush_quote()
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", line)
        if heading:
            flush_paragraph()
            flush_list()
            flush_quote()
            level = len(heading.group(1))
            html.append(tag(f"h{level}", inline_format(heading.group(2).strip())))
            continue
        if line.startswith("> "):
            flush_paragraph()
            flush_list()
            quote_lines.append(line[2:].strip())
            continue
        unordered = re.match(r"^[-*]\s+(.*)$", line)
        ordered = re.match(r"^\d+\.\s+(.*)$", line)
        if unordered or ordered:
            flush_paragraph()
            flush_quote()
            wanted = "ul" if unordered else "ol"
            if list_type != wanted:
                flush_list()
                style = f' style="{styles[wanted]}"' if wechat else ""
                html.append(f"<{wanted}{style}>")
                list_type = wanted
            item = unordered.group(1) if unordered else ordered.group(1)
            html.append(f"<li>{inline_format(item)}</li>")
            continue
        flush_list()
        flush_quote()
        paragraph.append(line.strip())

    if in_code:
        raise ArticleError("Markdown 代码块未闭合。")
    flush_paragraph()
    flush_list()
    flush_quote()
    rendered = "\n".join(html)
    if wechat:
        rendered = rendered.replace("<img ", f'<img style="{styles["img"]}" ')
    return rendered


def wrap_html_document(title: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(title)}</title>
  <style>
    body {{ font-family: "Segoe UI", "PingFang SC", sans-serif; max-width: 760px; margin: 40px auto; padding: 0 20px; color: #222; }}
    pre {{ background: #f6f8fa; padding: 12px; overflow: auto; }}
    img {{ max-width: 100%; }}
    blockquote {{ border-left: 4px solid #ddd; margin-left: 0; padding-left: 12px; color: #555; }}
  </style>
</head>
<body>
{body_html}
</body>
</html>
"""


def local_image_paths(article_dir: Path, markdown: str) -> list[Path]:
    paths: list[Path] = []
    for _, raw in IMAGE_RE.findall(markdown):
        target = raw.strip().split()[0]
        if re.match(r"^[a-z]+://", target, re.I) or target.startswith("data:"):
            continue
        paths.append((article_dir / target).resolve())
    return paths
