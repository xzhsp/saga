from pathlib import Path

from agent_service.models.content_package import ContentPackage
from agent_service.storage.repository import Repository


def test_repository_can_create_and_read_task(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()

    record = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint="hint",
        source_url=None,
    )

    loaded = repo.get_task(record["task_id"])

    assert loaded is not None
    assert loaded["input_type"] == "article_text"
    assert loaded["status"] == "created"


def test_repository_can_save_content_package(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    record = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )

    package = ContentPackage(
        title="A title",
        summary="A summary",
        body_blocks=[{"type": "paragraph", "text": "Hello"}],
        images=[],
        cover_image=None,
        source_meta={"input_type": "article_text"},
        publishing_meta={"channel": "wechat_official_account", "draft_status": "created"},
    )

    repo.save_content_package(record["task_id"], package)
    loaded = repo.get_task(record["task_id"])

    assert loaded["content_package_title"] == "A title"
