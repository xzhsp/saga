from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class NormalizedImage:
    """A user-supplied image after lightweight normalization.

    The MVP scope is filename/role/source bookkeeping. Actual binary
    re-encoding (resize, format conversion) is intentionally out of scope.
    """

    asset_id: str
    path: str
    role: str
    source: str


def normalize_user_images(raw_images) -> list[NormalizedImage]:
    """Filter and normalize user-supplied image entries.

    Drops entries without a `path`; fills defaults so downstream callers can
    rely on the four fields being present.
    """

    if not raw_images:
        return []
    normalized: list[NormalizedImage] = []
    for entry in raw_images:
        if not isinstance(entry, dict):
            continue
        path = entry.get("path")
        if not path:
            continue
        normalized.append(
            NormalizedImage(
                asset_id=entry.get("asset_id") or f"img_{uuid.uuid4().hex[:8]}",
                path=path,
                role=entry.get("role") or "body",
                source=entry.get("source") or "user_supplied",
            )
        )
    return normalized
