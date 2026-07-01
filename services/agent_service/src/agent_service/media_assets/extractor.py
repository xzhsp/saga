from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urljoin


@dataclass(frozen=True)
class ExtractedImage:
    """A candidate image found inside an article body.

    `source_url` is the resolved absolute URL of the image. `alt` may help
    downstream filtering (skip avatars / logos), `origin_url` is the article
    page so we can record provenance.
    """

    source_url: str
    alt: str | None
    origin_url: str


class HTMLFetcher(Protocol):
    def fetch(self, url: str) -> str: ...


_IMG_TAG_RE = re.compile(r"<img\b[^>]*>", re.IGNORECASE | re.DOTALL)
_ATTR_RE = re.compile(
    r"""(?P<name>[a-zA-Z_:][\w:.-]*)\s*=\s*(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<bare>[^\s>]+))""",
    re.IGNORECASE,
)


def extract_images_from_html(html: str, origin_url: str) -> list[ExtractedImage]:
    """Pull `<img>` candidates out of an HTML body without external deps.

    Resolves relative URLs against `origin_url`, dedupes, and skips inline
    data URLs and obvious 1x1 placeholders.
    """

    seen: set[str] = set()
    results: list[ExtractedImage] = []
    for match in _IMG_TAG_RE.finditer(html):
        attrs = _parse_attrs(match.group(0))
        src = (
            attrs.get("data-src")
            or attrs.get("data-original")
            or attrs.get("src")
        )
        if not src:
            continue
        src = src.strip()
        if not src or src.startswith("data:"):
            continue
        resolved = urljoin(origin_url, src)
        if resolved in seen:
            continue
        if _looks_like_placeholder(attrs):
            continue
        seen.add(resolved)
        results.append(
            ExtractedImage(
                source_url=resolved,
                alt=attrs.get("alt"),
                origin_url=origin_url,
            )
        )
    return results


def extract_images_from_url(
    url: str,
    fetcher: HTMLFetcher | None = None,
) -> list[ExtractedImage]:
    """Fetch a page and extract `<img>` candidates.

    Falls back to an empty list on any network/parse failure; the caller will
    treat it as "no extracted images" and continue with the rest of the flow.
    """

    if fetcher is None:
        fetcher = _DefaultFetcher()
    try:
        html = fetcher.fetch(url)
    except Exception:
        return []
    return extract_images_from_html(html, url)


def _parse_attrs(tag: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for match in _ATTR_RE.finditer(tag):
        name = match.group("name").lower()
        value = match.group("dq") or match.group("sq") or match.group("bare") or ""
        attrs[name] = value
    return attrs


def _looks_like_placeholder(attrs: dict[str, str]) -> bool:
    width = _to_int(attrs.get("width"))
    height = _to_int(attrs.get("height"))
    if width is not None and width <= 2:
        return True
    if height is not None and height <= 2:
        return True
    return False


def _to_int(raw: str | None) -> int | None:
    if not raw:
        return None
    try:
        return int(raw.strip().rstrip("px"))
    except ValueError:
        return None


class _DefaultFetcher:
    def fetch(self, url: str) -> str:
        try:
            import httpx
        except ImportError:
            return _stdlib_fetch(url)
        with httpx.Client(follow_redirects=True, timeout=10.0) as client:
            response = client.get(url, headers={"User-Agent": _USER_AGENT})
            response.raise_for_status()
            return response.text


def _stdlib_fetch(url: str) -> str:
    from urllib.request import Request, urlopen

    request = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=10) as response:
        raw = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36 saga-agent/0.1"
)
