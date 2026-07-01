from pathlib import Path

from fastapi.testclient import TestClient

from agent_service.app import create_app
from agent_service.media_assets.archive import ImageArchive
from agent_service.media_assets.pipeline import MediaAssetsPipeline


def _build_pipeline(tmp_path: Path) -> MediaAssetsPipeline:
    return MediaAssetsPipeline(
        archive=ImageArchive(tmp_path / "archive"),
        cover_output_dir=tmp_path / "covers",
        extract_from_url=lambda url: [],
        enable_template_cover=True,
    )


def test_publish_pipeline_uploads_user_images_and_sets_cover(tmp_path: Path):
    user_img = tmp_path / "user.png"
    user_img.write_bytes(b"USER-BYTES")

    app = create_app(
        db_path=tmp_path / "app.db",
        media_pipeline_factory=lambda: _build_pipeline(tmp_path),
        artifact_root=tmp_path / "runs",
    )
    client = TestClient(app)

    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint title",
            "content": "First paragraph.\n\nSecond paragraph.",
            "source_url": None,
            "images": [{"path": str(user_img), "role": "body"}],
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")
    payload = response.json()

    action_names = [event["action_name"] for event in payload["action_events"]]
    assert "upload_image" in action_names
    assert "insert_image" in action_names
    assert "set_cover" in action_names
    assert action_names[-1] == "save_draft"
    assert all(step["status"] == "completed" for step in payload["steps"])
    assert payload["run_status"] == "completed"


def test_create_task_persists_image_assets(tmp_path: Path):
    user_img = tmp_path / "user.png"
    user_img.write_bytes(b"USER-BYTES")

    app = create_app(
        db_path=tmp_path / "app.db",
        media_pipeline_factory=lambda: _build_pipeline(tmp_path),
        artifact_root=tmp_path / "runs",
    )
    client = TestClient(app)

    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": None,
            "images": [{"path": str(user_img), "role": "body"}],
        },
    ).json()

    repo = app.state.repository
    assets = repo.list_image_assets(created["task_id"])
    assert len(assets) == 1
    assert assets[0]["source"] == "user_supplied"
    assert Path(assets[0]["path"]).read_bytes() == b"USER-BYTES"


def test_default_publish_pipeline_keeps_legacy_step_order(tmp_path: Path):
    app = create_app(db_path=tmp_path / "app.db", artifact_root=tmp_path / "runs")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint title",
            "content": "First paragraph.\n\nSecond paragraph.",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")
    payload = response.json()
    step_names = [step["step_name"] for step in payload["steps"]]

    assert step_names == [
        "open_wechat_editor",
        "fill_title",
        "fill_summary",
        "fill_body_blocks",
        "save_draft",
    ]
