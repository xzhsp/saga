from fastapi.testclient import TestClient

from agent_service.app import create_app


def test_post_tasks_creates_task(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)

    response = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body",
            "source_url": None,
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "created"
    assert payload["task_id"].startswith("task_")


def test_get_task_returns_task_state(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.get(f"/tasks/{created['task_id']}")

    assert response.status_code == 200
    assert response.json()["task_id"] == created["task_id"]


def test_publish_endpoint_marks_publish_requested(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")

    assert response.status_code == 202
    assert response.json()["status"] == "publish_requested"


def test_post_tasks_builds_content_package_state(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)

    response = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint title",
            "content": "First paragraph.\n\nSecond paragraph.",
            "source_url": None,
        },
    )

    payload = response.json()
    fetched = client.get(f"/tasks/{payload['task_id']}").json()

    assert fetched["content_package_title"] == "Hint title"


def test_publish_endpoint_creates_run_and_pending_step(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")

    assert response.status_code == 202
    payload = response.json()
    assert payload["status"] == "publish_requested"
    assert payload["run_id"].startswith("run_")
    assert payload["steps"][0]["step_name"] == "open_wechat_editor"


def test_publish_endpoint_executes_first_runtime_action_and_records_evidence(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")

    payload = response.json()
    assert payload["action_events"][0]["action_name"] == "open_wechat_editor"
    assert payload["observations"][0]["page_state"] == "editor_opened"


def test_publish_endpoint_runs_minimal_draft_pipeline(tmp_path):
    app = create_app(tmp_path / "app.db")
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
    action_names = [event["action_name"] for event in payload["action_events"]]

    assert step_names == [
        "open_wechat_editor",
        "fill_title",
        "fill_summary",
        "fill_body_blocks",
        "save_draft",
    ]
    assert action_names == [
        "open_wechat_editor",
        "fill_title",
        "fill_summary",
        "fill_body_blocks",
        "save_draft",
    ]
    assert all(step["status"] == "completed" for step in payload["steps"])


def test_publish_endpoint_marks_run_completed(tmp_path):
    app = create_app(tmp_path / "app.db")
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
    assert payload["run_status"] == "completed"


def test_publish_endpoint_records_action_event_details(tmp_path):
    app = create_app(tmp_path / "app.db")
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
    events_by_action = {event["action_name"]: event for event in payload["action_events"]}

    assert events_by_action["fill_title"]["details"] == {"title": "Hint title"}
    assert events_by_action["fill_summary"]["details"] == {"summary": "First paragraph."}


def test_publish_endpoint_records_verification_per_step(tmp_path):
    app = create_app(tmp_path / "app.db")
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
    verifications = payload["verifications"]

    assert len(verifications) == len(payload["steps"])
    assert all(v["status"] == "success" for v in verifications)


def test_publish_endpoint_stops_on_incomplete_draft_when_title_missing(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")

    assert response.status_code == 202
    payload = response.json()
    statuses = [v["status"] for v in payload["verifications"]]
    assert "needs_human_confirmation" in statuses or "hard_failure" in statuses
    assert payload["run_status"] != "completed"


def test_run_artifact_endpoint_serves_screenshot(tmp_path):
    artifact_root = tmp_path / "runs"
    app = create_app(tmp_path / "app.db", artifact_root=artifact_root)
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body paragraph.",
            "source_url": None,
        },
    ).json()
    publish = client.post(f"/tasks/{created['task_id']}/publish").json()
    run_id = publish["run_id"]

    run_dir = artifact_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "step_001.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    response = client.get(f"/runs/{run_id}/artifacts/step_001.png")
    assert response.status_code == 200
    assert response.content.startswith(b"\x89PNG")


def test_run_artifact_endpoint_rejects_path_traversal(tmp_path):
    artifact_root = tmp_path / "runs"
    app = create_app(tmp_path / "app.db", artifact_root=artifact_root)
    client = TestClient(app)

    response = client.get("/runs/run_x/artifacts/..\\..\\app.db")
    assert response.status_code == 400


def test_retry_step_reruns_from_failed_step(tmp_path):
    """After a step fails we can re-run it via the retry endpoint.

    We seed a failure by publishing with an empty content (title/body
    missing), which stops the pipeline at save_draft with incomplete_draft.
    Then patch the task's content_package to a valid one and hit retry —
    the same step_id should now complete.
    """
    from agent_service.models.content_package import BodyBlock, ContentPackage

    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "",
            "source_url": None,
        },
    ).json()
    publish = client.post(f"/tasks/{created['task_id']}/publish").json()

    failed_step = next(
        (s for s in publish["steps"] if s["status"] != "completed"), None
    )
    assert failed_step is not None, "expected at least one non-completed step"

    # Rewrite the content_package so retry actually has enough material to
    # complete. This mimics the user editing title/body via a future UI.
    task_row = app.state.repository.get_task(created["task_id"])
    original = ContentPackage.model_validate_json(task_row["content_package_json"])
    repaired = original.model_copy(update={
        "title": "Fixed title",
        "summary": "Fixed summary",
        "body_blocks": [BodyBlock(type="paragraph", text="Fixed body")],
    })
    app.state.repository.save_content_package(created["task_id"], repaired)

    response = client.post(
        f"/runs/{publish['run_id']}/steps/{failed_step['step_id']}/retry"
    )
    assert response.status_code == 202
    payload = response.json()

    # Same step_id is reused; step count stays the same for this run.
    retried_step = next(
        s for s in payload["steps"] if s["step_id"] == failed_step["step_id"]
    )
    assert retried_step["step_order"] == failed_step["step_order"]
    assert retried_step["status"] == "completed"
    assert payload["run_status"] == "completed"


def test_retry_step_rejects_completed_step(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body",
            "source_url": None,
        },
    ).json()
    publish = client.post(f"/tasks/{created['task_id']}/publish").json()
    completed_step = next(s for s in publish["steps"] if s["status"] == "completed")

    response = client.post(
        f"/runs/{publish['run_id']}/steps/{completed_step['step_id']}/retry"
    )
    assert response.status_code == 409


def test_delete_task_removes_task_and_artifacts(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body",
            "source_url": None,
        },
    ).json()
    publish = client.post(f"/tasks/{created['task_id']}/publish").json()
    run_id = publish["run_id"]
    artifact_root = app.state.artifact_root
    run_dir = artifact_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "step_001.png").write_bytes(b"fake-png")
    assert run_dir.exists()

    response = client.request("DELETE", f"/tasks/{created['task_id']}")

    assert response.status_code == 200
    body = response.json()
    assert body["deleted"] is True
    assert run_id in body["run_ids"]
    assert not run_dir.exists()

    follow_up = client.get(f"/tasks/{created['task_id']}")
    assert follow_up.status_code == 404


def test_delete_task_missing_returns_404(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)

    response = client.request("DELETE", "/tasks/task_missing")

    assert response.status_code == 404
