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


def test_repository_creates_run_and_step_for_publish_flow(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )

    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "save_draft", 1)

    loaded_run = repo.get_task_run(run["run_id"])
    loaded_steps = repo.list_steps(run["run_id"])

    assert loaded_run is not None
    assert loaded_run["task_id"] == task["task_id"]
    assert loaded_run["status"] == "created"
    assert loaded_steps[0]["step_name"] == "save_draft"
    assert loaded_steps[0]["status"] == "pending"


def test_repository_persists_action_events_and_observations(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "open_wechat_editor", 1)

    action = repo.create_action_event(
        run_id=run["run_id"],
        step_id=step["step_id"],
        action_name="open_wechat_editor",
        status="executed",
    )
    observation = repo.create_observation(
        run_id=run["run_id"],
        step_id=step["step_id"],
        page_state="unknown",
        page_url=None,
        screenshot_path=None,
        ocr_text="",
    )

    actions = repo.list_action_events(run["run_id"])
    observations = repo.list_observations(run["run_id"])

    assert action["action_name"] == "open_wechat_editor"
    assert actions[0]["status"] == "executed"
    assert observation["page_state"] == "unknown"
    assert observations[0]["step_id"] == step["step_id"]


def test_repository_updates_step_status(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "fill_title", 1)

    repo.update_step_status(step["step_id"], "completed")
    steps = repo.list_steps(run["run_id"])

    assert steps[0]["status"] == "completed"


def test_repository_updates_run_status(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])

    repo.update_run_status(run["run_id"], "running")
    after_running = repo.get_task_run(run["run_id"])
    repo.update_run_status(run["run_id"], "completed")
    after_completed = repo.get_task_run(run["run_id"])

    assert after_running["status"] == "running"
    assert after_completed["status"] == "completed"


def test_repository_persists_action_event_details(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "fill_title", 1)

    repo.create_action_event(
        run_id=run["run_id"],
        step_id=step["step_id"],
        action_name="fill_title",
        status="not_implemented",
        details={"title": "A title"},
    )

    events = repo.list_action_events(run["run_id"])

    assert events[0]["details"] == {"title": "A title"}


def test_repository_persists_verifications(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "save_draft", 1)

    repo.create_verification(
        run_id=run["run_id"],
        step_id=step["step_id"],
        status="success",
        reason="action_completed",
        retryable=False,
    )

    verifications = repo.list_verifications(run["run_id"])

    assert verifications[0]["status"] == "success"
    assert verifications[0]["retryable"] is False


def test_repository_persists_image_assets(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello",
        title_hint=None,
        source_url=None,
    )

    repo.save_image_assets(
        task["task_id"],
        [
            {
                "asset_id": "img_one",
                "role": "body",
                "source": "user_supplied",
                "path": "/tmp/a.png",
            },
            {
                "asset_id": "img_two",
                "role": "body",
                "source": "extracted",
                "path": "/tmp/b.png",
                "source_url": "https://example.com/b.png",
                "content_hash": "abc123",
                "mime_type": "image/png",
            },
        ],
    )

    assets = repo.list_image_assets(task["task_id"])
    assert [a["asset_id"] for a in assets] == ["img_one", "img_two"]
    assert assets[1]["source_url"] == "https://example.com/b.png"
    assert assets[1]["content_hash"] == "abc123"


def test_repository_delete_task_cascades(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    task = repo.create_task(
        input_type="article_text",
        content="hello",
        title_hint=None,
        source_url=None,
    )
    other = repo.create_task(
        input_type="article_text",
        content="stay",
        title_hint=None,
        source_url=None,
    )
    run = repo.create_task_run(task["task_id"])
    step = repo.create_step(run["run_id"], "fill_title", 1)
    repo.create_action_event(
        run_id=run["run_id"],
        step_id=step["step_id"],
        action_name="fill_title",
        status="ok",
        details={"title": "T"},
    )
    repo.create_observation(
        run_id=run["run_id"],
        step_id=step["step_id"],
        page_state="editor_opened",
        page_url=None,
        screenshot_path=None,
        ocr_text="",
    )
    repo.create_verification(
        run_id=run["run_id"],
        step_id=step["step_id"],
        status="success",
        reason="ok",
        retryable=False,
    )
    repo.save_image_assets(
        task["task_id"],
        [{"asset_id": "img_x", "role": "body", "source": "user_supplied", "path": "/tmp/x.png"}],
    )

    result = repo.delete_task(task["task_id"])

    assert result == {"deleted": True, "run_ids": [run["run_id"]]}
    assert repo.get_task(task["task_id"]) is None
    assert repo.list_task_runs(task["task_id"]) == []
    assert repo.list_steps(run["run_id"]) == []
    assert repo.list_action_events(run["run_id"]) == []
    assert repo.list_observations(run["run_id"]) == []
    assert repo.list_verifications(run["run_id"]) == []
    assert repo.list_image_assets(task["task_id"]) == []
    # Untouched siblings survive.
    assert repo.get_task(other["task_id"]) is not None


def test_repository_delete_task_missing_returns_false(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    result = repo.delete_task("task_missing")
    assert result == {"deleted": False, "run_ids": []}
