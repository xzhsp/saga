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
