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
