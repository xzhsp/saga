from __future__ import annotations

import hashlib
import mimetypes
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class ArchivedImage:
    """A locally archived image asset.

    `path` is the on-disk path the runtime uploads from. `source_url` and
    `content_hash` form the dedupe key so the archive does not refetch the
    same external image twice.
    """

    asset_id: str
    path: str
    source: str
    role: str
    source_url: str | None
    content_hash: str
    mime_type: str | None


class BytesFetcher(Protocol):
    def fetch(self, url: str) -> tuple[bytes, str | None]: ...


class ImageArchive:
    """On-disk archive for downloaded and user-supplied images.

    The archive is keyed by content hash so repeated runs on the same source
    do not redownload. It deliberately does not parse or rewrite images; it
    just owns the bytes and the filesystem layout the runtime uploads from.
    """

    def __init__(self, root: str | Path, fetcher: BytesFetcher | None = None) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._fetcher = fetcher or _DefaultBytesFetcher()

    def store_remote(
        self,
        source_url: str,
        *,
        role: str = "body",
    ) -> ArchivedImage | None:
        try:
            data, content_type = self._fetcher.fetch(source_url)
        except Exception:
            return None
        if not data:
            return None
        return self._write(
            data=data,
            content_type=content_type,
            source_url=source_url,
            source="extracted",
            role=role,
        )

    def store_local(
        self,
        local_path: str | Path,
        *,
        source: str = "user_supplied",
        role: str = "body",
    ) -> ArchivedImage | None:
        path = Path(local_path)
        if not path.is_file():
            return None
        data = path.read_bytes()
        mime, _ = mimetypes.guess_type(str(path))
        return self._write(
            data=data,
            content_type=mime,
            source_url=None,
            source=source,
            role=role,
            preferred_suffix=path.suffix,
        )

    def _write(
        self,
        *,
        data: bytes,
        content_type: str | None,
        source_url: str | None,
        source: str,
        role: str,
        preferred_suffix: str | None = None,
    ) -> ArchivedImage:
        digest = hashlib.sha1(data).hexdigest()
        suffix = preferred_suffix or _suffix_for_mime(content_type) or ".bin"
        target = self.root / f"{digest}{suffix}"
        if not target.exists():
            target.write_bytes(data)
        return ArchivedImage(
            asset_id=f"img_{uuid.uuid4().hex[:8]}",
            path=str(target),
            source=source,
            role=role,
            source_url=source_url,
            content_hash=digest,
            mime_type=content_type,
        )


class _DefaultBytesFetcher:
    def fetch(self, url: str) -> tuple[bytes, str | None]:
        try:
            import httpx
        except ImportError:
            return _stdlib_fetch_bytes(url)
        with httpx.Client(follow_redirects=True, timeout=15.0) as client:
            response = client.get(url, headers={"User-Agent": _USER_AGENT})
            response.raise_for_status()
            return response.content, response.headers.get("content-type")


def _stdlib_fetch_bytes(url: str) -> tuple[bytes, str | None]:
    from urllib.request import Request, urlopen

    request = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=15) as response:
        return response.read(), response.headers.get("content-type")


def _suffix_for_mime(mime: str | None) -> str | None:
    if not mime:
        return None
    mime = mime.split(";", 1)[0].strip().lower()
    if mime in {"image/jpeg", "image/jpg"}:
        return ".jpg"
    if mime == "image/png":
        return ".png"
    if mime == "image/webp":
        return ".webp"
    if mime == "image/gif":
        return ".gif"
    return None


_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36 saga-agent/0.1"
)
