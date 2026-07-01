from fastapi.testclient import TestClient

from agent_service.app import create_app
from agent_service.content_pipeline.brain import Outline, OutlineBlock


class _StubBrain:
    def analyze(self, raw):
        return Outline(
            title="LLM Title",
            summary="LLM summary text.",
            blocks=[
                OutlineBlock(type="heading", text="LLM Heading"),
                OutlineBlock(type="paragraph", text="LLM body paragraph."),
            ],
        )


def test_create_task_uses_injected_brain(tmp_path):
    app = create_app(
        db_path=tmp_path / "app.db",
        brain_factory=lambda: _StubBrain(),
    )
    client = TestClient(app)

    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "raw content",
            "source_url": None,
        },
    ).json()

    fetched = client.get(f"/tasks/{created['task_id']}").json()
    assert fetched["content_package_title"] == "LLM Title"
