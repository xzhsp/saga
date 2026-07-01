from __future__ import annotations

from agent_service.content_pipeline.brain import ContentBrain, RawInput
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain
from agent_service.media_assets.archive import ArchivedImage
from agent_service.media_assets.cover import CoverImage as GeneratedCover
from agent_service.media_assets.normalizer import normalize_user_images
from agent_service.media_assets.pipeline import MediaAssets, MediaAssetsPipeline
from agent_service.models.content_package import ContentPackage


def build_content_package(
    input_payload: dict,
    brain: ContentBrain | None = None,
    media_pipeline: MediaAssetsPipeline | None = None,
) -> ContentPackage:
    """Assemble a ContentPackage from raw input.

    The brain produces title / summary / blocks; the media pipeline (when
    provided) extracts/archives images and generates a template cover; the
    assembler then merges everything with channel metadata.
    """

    resolved_brain = brain or RuleBasedContentBrain()
    raw = RawInput(
        input_type=input_payload["input_type"],
        content=input_payload["content"],
        title_hint=input_payload.get("title_hint"),
        source_url=input_payload.get("source_url"),
    )
    outline = resolved_brain.analyze(raw)
    body_blocks = [block.model_dump() for block in outline.blocks]
    body_blocks = _attach_summary_tail(body_blocks, outline.summary)

    if media_pipeline is not None:
        media = media_pipeline.assemble(
            title=outline.title,
            user_images=input_payload.get("images"),
            source_url=raw.source_url,
        )
        images = [_archived_to_dict(item) for item in media.body_images]
        cover = _cover_to_dict(media.cover)
    else:
        images = _legacy_normalize(input_payload.get("images"))
        cover = None

    return ContentPackage(
        title=outline.title,
        summary=outline.summary,
        body_blocks=body_blocks,
        images=images,
        cover_image=cover,
        source_meta={
            "input_type": raw.input_type,
            "source_url": raw.source_url,
            "original_title": raw.title_hint,
        },
        publishing_meta={
            "channel": "wechat_official_account",
            "draft_status": "created",
        },
    )


def _attach_summary_tail(blocks: list[dict], summary: str) -> list[dict]:
    if not summary:
        return blocks
    return blocks + [{"type": "summary", "text": summary}]


def _archived_to_dict(item: ArchivedImage) -> dict:
    return {
        "asset_id": item.asset_id,
        "path": item.path,
        "role": item.role,
        "source": item.source,
    }


def _cover_to_dict(cover: GeneratedCover | None) -> dict | None:
    if cover is None:
        return None
    return {"path": cover.path, "source": cover.source}


def _legacy_normalize(raw_images) -> list[dict]:
    normalized = normalize_user_images(raw_images)
    return [
        {
            "asset_id": item.asset_id,
            "path": item.path,
            "role": item.role,
            "source": item.source,
        }
        for item in normalized
    ]
