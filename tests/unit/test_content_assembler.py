from agent_service.content_pipeline.assembler import build_content_package
from agent_service.media_assets.archive import ImageArchive
from agent_service.media_assets.extractor import ExtractedImage
from agent_service.media_assets.pipeline import MediaAssetsPipeline


class _FakeBytesFetcher:
    def __init__(self, payloads):
        self.payloads = payloads

    def fetch(self, url):
        return self.payloads[url]


def test_build_content_package_creates_minimal_package():
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": "Hint title",
            "content": "First paragraph.\n\nSecond paragraph.",
            "source_url": None,
        }
    )

    assert package.title == "Hint title"
    assert package.summary == "First paragraph."
    paragraph_blocks = [b for b in package.body_blocks if b.type == "paragraph"]
    assert len(paragraph_blocks) == 2
    assert package.body_blocks[0].type == "paragraph"
    assert package.publishing_meta.draft_status == "created"


def test_build_content_package_detects_headings():
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": None,
            "content": "# Big Idea\n\nIntro paragraph.\n\n## Section A\n\nDetails here.",
            "source_url": None,
        }
    )

    assert package.title == "Big Idea"
    types = [block.type for block in package.body_blocks]
    assert "heading" in types
    headings = [b for b in package.body_blocks if b.type == "heading"]
    assert headings[0].text == "Big Idea"
    assert any(b.type == "heading" and b.text == "Section A" for b in package.body_blocks)


def test_build_content_package_appends_summary_tail_block():
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Lead paragraph.\n\nBody paragraph.",
            "source_url": None,
        }
    )

    assert package.body_blocks[-1].type == "summary"
    assert package.body_blocks[-1].text == package.summary


def test_build_content_package_clips_long_summary():
    long_paragraph = "A" * 400
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": long_paragraph,
            "source_url": None,
        }
    )

    assert len(package.summary) <= 160
    assert package.summary.endswith("…")


def test_build_content_package_normalizes_supplied_images():
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body paragraph.",
            "source_url": None,
            "images": [
                {"path": "/tmp/a.png", "role": "body"},
                {"path": "/tmp/b.png"},
            ],
        }
    )

    assert len(package.images) == 2
    assert package.images[0].path == "/tmp/a.png"
    assert package.images[0].role == "body"
    assert package.images[0].source == "user_supplied"
    assert package.images[0].asset_id.startswith("img_")
    assert package.images[1].role == "body"


def test_build_content_package_falls_back_to_first_line_title():
    package = build_content_package(
        {
            "input_type": "article_text",
            "title_hint": None,
            "content": "Short intro line.\n\nFollow up paragraph.",
            "source_url": None,
        }
    )

    assert package.title == "Short intro line."


def test_build_content_package_uses_media_pipeline_for_cover_and_images(tmp_path):
    user_image = tmp_path / "user.png"
    user_image.write_bytes(b"USER-BYTES")
    pipeline = MediaAssetsPipeline(
        archive=ImageArchive(
            tmp_path / "archive",
            fetcher=_FakeBytesFetcher(
                {"https://cdn.example.com/a.png": (b"REMOTE", "image/png")}
            ),
        ),
        cover_output_dir=tmp_path / "covers",
        extract_from_url=lambda url: [
            ExtractedImage(
                source_url="https://cdn.example.com/a.png",
                alt=None,
                origin_url=url,
            )
        ],
        enable_template_cover=True,
    )

    package = build_content_package(
        {
            "input_type": "article_link",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": "https://example.com/article",
            "images": [{"path": str(user_image), "role": "body"}],
        },
        media_pipeline=pipeline,
    )

    sources = {image.source for image in package.images}
    assert "user_supplied" in sources
    assert "extracted" in sources
    assert package.cover_image is not None
    assert package.cover_image.source == "template_generated"
