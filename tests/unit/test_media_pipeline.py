from pathlib import Path

from agent_service.media_assets.archive import ImageArchive
from agent_service.media_assets.extractor import ExtractedImage
from agent_service.media_assets.pipeline import (
    MediaAssetsPipeline,
    build_default_media_pipeline,
)


class _FakeBytesFetcher:
    def __init__(self, payloads: dict):
        self.payloads = payloads

    def fetch(self, url: str):
        return self.payloads[url]


def _build_pipeline(tmp_path: Path, *, payloads: dict, extracted, enable_cover=False):
    archive = ImageArchive(
        tmp_path / "archive",
        fetcher=_FakeBytesFetcher(payloads),
    )
    return MediaAssetsPipeline(
        archive=archive,
        cover_output_dir=tmp_path / "covers",
        extract_from_url=lambda url: extracted,
        enable_template_cover=enable_cover,
    )


def test_pipeline_archives_user_and_extracted_images(tmp_path: Path):
    user_img = tmp_path / "user.png"
    user_img.write_bytes(b"USER-BYTES")

    pipeline = _build_pipeline(
        tmp_path,
        payloads={"https://example.com/a.png": (b"REMOTE-A", "image/png")},
        extracted=[
            ExtractedImage(
                source_url="https://example.com/a.png",
                alt="A",
                origin_url="https://example.com/article",
            )
        ],
    )

    media = pipeline.assemble(
        title="Saga",
        user_images=[{"path": str(user_img), "role": "body"}],
        source_url="https://example.com/article",
    )

    sources = [img.source for img in media.body_images]
    assert "user_supplied" in sources
    assert "extracted" in sources
    assert media.cover is None


def test_pipeline_dedupes_identical_content(tmp_path: Path):
    user_img = tmp_path / "user.png"
    user_img.write_bytes(b"SAME-BYTES")

    pipeline = _build_pipeline(
        tmp_path,
        payloads={"https://example.com/x.png": (b"SAME-BYTES", "image/png")},
        extracted=[
            ExtractedImage(
                source_url="https://example.com/x.png",
                alt=None,
                origin_url="https://example.com/article",
            )
        ],
    )

    media = pipeline.assemble(
        title="t",
        user_images=[{"path": str(user_img)}],
        source_url="https://example.com/article",
    )

    assert len(media.body_images) == 1


def test_pipeline_generates_template_cover_when_no_user_cover(tmp_path: Path):
    pipeline = _build_pipeline(
        tmp_path,
        payloads={},
        extracted=[],
        enable_cover=True,
    )

    media = pipeline.assemble(title="Title", user_images=None, source_url=None)

    assert media.cover is not None
    assert Path(media.cover.path).exists()
    assert media.cover.source == "template_generated"


def test_pipeline_prefers_user_cover_over_template(tmp_path: Path):
    user_cover = tmp_path / "cover.png"
    user_cover.write_bytes(b"COVER-BYTES")

    pipeline = _build_pipeline(
        tmp_path,
        payloads={},
        extracted=[],
        enable_cover=True,
    )

    media = pipeline.assemble(
        title="Title",
        user_images=[{"path": str(user_cover), "role": "cover"}],
        source_url=None,
    )

    assert media.cover is not None
    assert media.cover.source == "user_supplied"
    assert media.cover.path == media.body_images[0].path


def test_build_default_media_pipeline_respects_template_cover_env(
    tmp_path: Path, monkeypatch
):
    monkeypatch.setenv("SAGA_TEMPLATE_COVER", "1")
    pipeline = build_default_media_pipeline(tmp_path)
    assert pipeline.enable_template_cover is True

    monkeypatch.setenv("SAGA_TEMPLATE_COVER", "0")
    pipeline = build_default_media_pipeline(tmp_path)
    assert pipeline.enable_template_cover is False
