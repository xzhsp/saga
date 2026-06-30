from agent_service.models.content_package import ContentPackage


def test_content_package_requires_minimal_fields():
    package = ContentPackage(
        title="A title",
        summary="A summary",
        body_blocks=[{"type": "paragraph", "text": "Hello"}],
        images=[],
        cover_image=None,
        source_meta={"input_type": "article_text"},
        publishing_meta={"channel": "wechat_official_account", "draft_status": "created"},
    )

    assert package.title == "A title"
    assert package.body_blocks[0].type == "paragraph"
    assert package.publishing_meta.channel == "wechat_official_account"
