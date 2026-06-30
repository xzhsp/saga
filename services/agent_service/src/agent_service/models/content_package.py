from typing import Literal

from pydantic import BaseModel


class BodyBlock(BaseModel):
    type: Literal["paragraph", "heading", "image", "summary"]
    text: str | None = None
    image_ref: str | None = None


class ImageAsset(BaseModel):
    asset_id: str
    path: str
    role: str
    source: str


class CoverImage(BaseModel):
    path: str
    source: str


class SourceMeta(BaseModel):
    input_type: str
    source_url: str | None = None
    original_title: str | None = None


class PublishingMeta(BaseModel):
    channel: str
    draft_status: str
    human_confirmation_required: bool = True


class ContentPackage(BaseModel):
    title: str
    summary: str
    body_blocks: list[BodyBlock]
    images: list[ImageAsset]
    cover_image: CoverImage | None = None
    source_meta: SourceMeta
    publishing_meta: PublishingMeta
