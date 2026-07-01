from agent_service.media_assets.extractor import (
    ExtractedImage,
    extract_images_from_html,
    extract_images_from_url,
)


SAMPLE_HTML = """
<html>
  <body>
    <p>intro</p>
    <img src="/static/hero.jpg" alt="Hero" width="800" height="400">
    <img data-src="https://cdn.example.com/photo.png" alt="Photo">
    <img src="data:image/png;base64,AAA" alt="inline">
    <img src="/spacer.gif" width="1" height="1">
    <img src="/static/hero.jpg" alt="dup">
  </body>
</html>
"""


def test_extract_images_resolves_relative_urls_and_dedupes():
    images = extract_images_from_html(SAMPLE_HTML, "https://example.com/article")

    urls = [img.source_url for img in images]
    assert "https://example.com/static/hero.jpg" in urls
    assert "https://cdn.example.com/photo.png" in urls
    assert urls.count("https://example.com/static/hero.jpg") == 1


def test_extract_images_skips_inline_and_placeholders():
    images = extract_images_from_html(SAMPLE_HTML, "https://example.com/article")

    assert all(not img.source_url.startswith("data:") for img in images)
    assert all("spacer.gif" not in img.source_url for img in images)


def test_extract_images_keeps_alt_and_origin():
    images = extract_images_from_html(SAMPLE_HTML, "https://example.com/article")

    by_url = {img.source_url: img for img in images}
    hero = by_url["https://example.com/static/hero.jpg"]
    assert hero.alt == "Hero"
    assert hero.origin_url == "https://example.com/article"


def test_extract_images_from_url_uses_injected_fetcher():
    class FakeFetcher:
        def fetch(self, url):
            return SAMPLE_HTML

    images = extract_images_from_url(
        "https://example.com/article",
        fetcher=FakeFetcher(),
    )

    assert isinstance(images[0], ExtractedImage)
    assert images[0].origin_url == "https://example.com/article"


def test_extract_images_from_url_returns_empty_on_fetch_failure():
    class BrokenFetcher:
        def fetch(self, url):
            raise RuntimeError("network down")

    assert extract_images_from_url("https://example.com/x", fetcher=BrokenFetcher()) == []
