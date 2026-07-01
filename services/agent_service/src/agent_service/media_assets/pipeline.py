from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from agent_service.media_assets.archive import ArchivedImage, ImageArchive
from agent_service.media_assets.cover import CoverImage, generate_cover_from_template
from agent_service.media_assets.extractor import (
    ExtractedImage,
    extract_images_from_url,
)
from agent_service.media_assets.normalizer import (
    NormalizedImage,
    normalize_user_images,
)


@dataclass
class MediaAssets:
    """Output of the media pipeline.

    `body_images` is the de-duplicated, ordered list of images that should be
    surfaced inside the article. `cover` is what the runtime will use as the
    article cover (may be None if cover generation was disabled).
    """

    body_images: list[ArchivedImage] = field(default_factory=list)
    cover: CoverImage | None = None


@dataclass
class MediaAssetsPipeline:
    """Compose extraction, archival, and template cover generation.

    Priorities (matches `docs/wiki/zh/media-assets.md`):
    1. user-supplied images
    2. images extracted from a source URL
    3. template cover fallback for the cover slot

    The pipeline is intentionally tolerant: any single source can return
    nothing without breaking the publish flow.
    """

    archive: ImageArchive
    cover_output_dir: Path
    extract_from_url: Callable[[str], list[ExtractedImage]] = field(
        default=extract_images_from_url
    )
    max_extracted_images: int = 6
    enable_template_cover: bool = True

    def assemble(
        self,
        *,
        title: str,
        user_images,
        source_url: str | None,
    ) -> MediaAssets:
        body: list[ArchivedImage] = []

        for normalized in normalize_user_images(user_images):
            archived = self.archive.store_local(
                normalized.path,
                source=normalized.source,
                role=normalized.role,
            )
            if archived:
                body.append(archived)

        if source_url:
            for candidate in self.extract_from_url(source_url)[: self.max_extracted_images]:
                archived = self.archive.store_remote(candidate.source_url, role="body")
                if archived:
                    body.append(archived)

        body = _dedupe(body)
        cover = self._pick_cover(body, title)
        return MediaAssets(body_images=body, cover=cover)

    def _pick_cover(
        self,
        body: list[ArchivedImage],
        title: str,
    ) -> CoverImage | None:
        for image in body:
            if image.role == "cover":
                return CoverImage(
                    asset_id=image.asset_id,
                    path=image.path,
                    source=image.source,
                    width=0,
                    height=0,
                )
        if not self.enable_template_cover:
            return None
        return generate_cover_from_template(
            title=title,
            output_dir=self.cover_output_dir,
        )


def _dedupe(images: list[ArchivedImage]) -> list[ArchivedImage]:
    seen: set[str] = set()
    result: list[ArchivedImage] = []
    for image in images:
        if image.content_hash in seen:
            continue
        seen.add(image.content_hash)
        result.append(image)
    return result


def build_default_media_pipeline(
    artifact_root: str | Path,
    *,
    enable_template_cover: bool | None = None,
) -> MediaAssetsPipeline:
    """Default factory used by `app.py`.

    Template cover generation is opt-in: set `SAGA_TEMPLATE_COVER=1` (or pass
    `enable_template_cover=True`) to fall back to a generated cover when the
    user provides none. Default off so the cover slot stays empty and is
    surfaced as a human-review point instead of a silently auto-generated
    image.
    """

    root = Path(artifact_root)
    archive = ImageArchive(root / "images")
    cover_dir = root / "covers"
    env_enabled = os.getenv("SAGA_TEMPLATE_COVER", "0") == "1"
    enabled = (
        enable_template_cover
        if enable_template_cover is not None
        else env_enabled
    )
    return MediaAssetsPipeline(
        archive=archive,
        cover_output_dir=cover_dir,
        enable_template_cover=enabled,
    )
