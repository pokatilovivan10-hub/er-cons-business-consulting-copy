#!/usr/bin/env python3
"""Build a self-contained static archive from the captured public HTML pages."""

from __future__ import annotations

import hashlib
import html
import json
import mimetypes
import os
import re
from collections import deque
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "source-pages"
SITE_DIR = ROOT / "site"
MANIFEST_PATH = ROOT / "archive-manifest.json"

PAGE_SOURCES = {
    "index.html": SOURCE_DIR / "index.html",
    "page209499009.html": SOURCE_DIR / "page209499009.html",
    "privacy.html": SOURCE_DIR / "privacy.html",
    "consent.html": SOURCE_DIR / "consent.html",
}

ASSET_HOST_RE = (
    r"(?:static|optim|thb|neo|ws)\.tildacdn\.com"
    r"|neo\.tildaapi\.com"
    r"|fonts\.googleapis\.com"
    r"|fonts\.gstatic\.com"
)
URL_RE = re.compile(
    rf"https://(?:{ASSET_HOST_RE})/[^\s\"'<>\\)]+",
    re.IGNORECASE,
)


def normalize_url(value: str) -> str:
    value = html.unescape(value.replace(r"\/", "/"))
    return value.rstrip("',;]}>")


def extract_urls(text: str) -> set[str]:
    return {normalize_url(match.group(0)) for match in URL_RE.finditer(text)}


def asset_path(url: str, content_type: str = "") -> Path:
    parsed = urlparse(url)
    raw_path = unquote(parsed.path).lstrip("/") or "index"
    safe_parts = [part.replace("..", "_") for part in raw_path.split("/")]
    rel = Path("assets") / parsed.netloc / Path(*safe_parts)

    if rel.suffix == "" and content_type:
        guessed = mimetypes.guess_extension(content_type.split(";", 1)[0].strip())
        if guessed:
            rel = rel.with_suffix(guessed)

    if parsed.query:
        digest = hashlib.sha256(parsed.query.encode("utf-8")).hexdigest()[:10]
        rel = rel.with_name(f"{rel.stem}__q_{digest}{rel.suffix}")
    return rel


def rewrite_text(text: str, current_file: Path, url_to_path: dict[str, Path]) -> str:
    for url in sorted(url_to_path, key=len, reverse=True):
        target = url_to_path[url]
        relative = os.path.relpath(SITE_DIR / target, (SITE_DIR / current_file).parent)
        relative = relative.replace(os.sep, "/")
        text = text.replace(url, relative)
        text = text.replace(html.escape(url, quote=True), html.escape(relative, quote=True))
        text = text.replace(url.replace("/", r"\/"), relative.replace("/", r"\/"))
    return text


def main() -> None:
    missing_sources = [str(path) for path in PAGE_SOURCES.values() if not path.exists()]
    if missing_sources:
        raise SystemExit("Missing captured HTML source pages:\n" + "\n".join(missing_sources))

    SITE_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
            )
        }
    )

    page_texts = {
        name: path.read_text(encoding="utf-8", errors="replace")
        for name, path in PAGE_SOURCES.items()
    }
    queue = deque(sorted(set().union(*(extract_urls(text) for text in page_texts.values()))))
    queued = set(queue)
    url_to_path: dict[str, Path] = {}
    records: list[dict[str, object]] = []

    while queue:
        url = queue.popleft()
        try:
            response = session.get(url, timeout=30, allow_redirects=True)
            response.raise_for_status()
            content_type = response.headers.get("content-type", "")
            rel = asset_path(url, content_type)
            target = SITE_DIR / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(response.content)
            url_to_path[url] = rel
            records.append(
                {
                    "url": url,
                    "final_url": response.url,
                    "path": rel.as_posix(),
                    "status": response.status_code,
                    "content_type": content_type,
                    "bytes": len(response.content),
                    "sha256": hashlib.sha256(response.content).hexdigest(),
                }
            )

            if any(kind in content_type.lower() for kind in ("css", "javascript", "html")):
                nested_text = response.text
                for nested in sorted(extract_urls(nested_text)):
                    if nested not in queued:
                        queued.add(nested)
                        queue.append(nested)
        except Exception as exc:  # noqa: BLE001 - archive must record every failure
            records.append({"url": url, "error": f"{type(exc).__name__}: {exc}"})

    for record in records:
        if "path" not in record:
            continue
        rel = Path(str(record["path"]))
        target = SITE_DIR / rel
        content_type = str(record.get("content_type", "")).lower()
        if any(kind in content_type for kind in ("css", "javascript", "html")):
            text = target.read_text(encoding="utf-8", errors="replace")
            target.write_text(rewrite_text(text, rel, url_to_path), encoding="utf-8")

    for page_name, text in page_texts.items():
        text = rewrite_text(text, Path(page_name), url_to_path)
        internal_replacements = {
            "https://er-cons.ru/page209499009.html": "page209499009.html",
            "https://er-cons.ru/privacy": "privacy.html",
            "https://er-cons.ru/consent": "consent.html",
            "https://er-cons.ru/": "index.html",
        }
        for source, replacement in internal_replacements.items():
            text = text.replace(source, replacement)
        (SITE_DIR / page_name).write_text(text, encoding="utf-8")

    manifest = {
        "source": "https://er-cons.ru/",
        "captured_pages": sorted(PAGE_SOURCES),
        "asset_count": sum(1 for item in records if "path" in item),
        "failed_count": sum(1 for item in records if "error" in item),
        "records": records,
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: manifest[key] for key in ("asset_count", "failed_count")}))


if __name__ == "__main__":
    main()
