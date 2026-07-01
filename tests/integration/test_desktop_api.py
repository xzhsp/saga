from fastapi.testclient import TestClient

from agent_service.app import create_app


def _client(tmp_path):
    app = create_app(db_path=tmp_path / "app.db", artifact_root=tmp_path / "runs")
    return TestClient(app)


def test_list_tasks_returns_newest_first(tmp_path):
    client = _client(tmp_path)
    a = client.post(
        "/tasks",
        json={"input_type": "article_text", "title_hint": "A", "content": "a", "source_url": None},
    ).json()
    b = client.post(
        "/tasks",
        json={"input_type": "article_text", "title_hint": "B", "content": "b", "source_url": None},
    ).json()

    payload = client.get("/tasks").json()

    ids = [task["task_id"] for task in payload["tasks"]]
    assert ids[0] == b["task_id"]
    assert a["task_id"] in ids


def test_task_detail_includes_runs_and_image_assets(tmp_path):
    client = _client(tmp_path)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": None,
        },
    ).json()
    client.post(f"/tasks/{created['task_id']}/publish")

    detail = client.get(f"/tasks/{created['task_id']}").json()

    assert detail["task_id"] == created["task_id"]
    assert isinstance(detail["runs"], list)
    assert len(detail["runs"]) == 1
    assert isinstance(detail["image_assets"], list)


def test_run_detail_returns_full_evidence(tmp_path):
    client = _client(tmp_path)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": None,
        },
    ).json()
    publish = client.post(f"/tasks/{created['task_id']}/publish").json()

    run = client.get(f"/runs/{publish['run_id']}").json()

    assert run["run_id"] == publish["run_id"]
    assert run["steps"]
    assert run["action_events"]
    assert run["observations"]
    assert run["verifications"]


def test_confirm_endpoint_marks_task_human_confirmed(tmp_path):
    client = _client(tmp_path)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": None,
        },
    ).json()
    client.post(f"/tasks/{created['task_id']}/publish")

    response = client.post(f"/tasks/{created['task_id']}/confirm")
    assert response.status_code == 200
    assert response.json()["status"] == "human_confirmed"

    detail = client.get(f"/tasks/{created['task_id']}").json()
    assert detail["status"] == "human_confirmed"


def test_confirm_endpoint_rejects_uneligible_task(tmp_path):
    client = _client(tmp_path)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body.",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/confirm")
    assert response.status_code == 409


def test_index_page_serves_html(tmp_path):
    client = _client(tmp_path)
    response = client.get("/")

    assert response.status_code == 200
    assert "Saga" in response.text
    assert "<html" in response.text.lower()
