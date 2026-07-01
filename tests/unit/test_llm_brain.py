import json

from agent_service.content_pipeline.brain import RawInput
from agent_service.content_pipeline.llm_brain import LLMContentBrain


class FakeLLMClient:
    def __init__(self, response: str, raises: Exception | None = None):
        self.response = response
        self.raises = raises
        self.last_prompt: str | None = None

    def complete_json(self, prompt: str) -> str:
        self.last_prompt = prompt
        if self.raises is not None:
            raise self.raises
        return self.response


def test_llm_brain_returns_parsed_outline():
    payload = {
        "title": "新标题",
        "summary": "摘要",
        "blocks": [
            {"type": "heading", "text": "小节"},
            {"type": "paragraph", "text": "段一"},
            {"type": "paragraph", "text": "段二"},
        ],
    }
    brain = LLMContentBrain(client=FakeLLMClient(json.dumps(payload)))

    outline = brain.analyze(
        RawInput(input_type="article_text", content="原始素材")
    )

    assert outline.title == "新标题"
    assert outline.blocks[0].type == "heading"


def test_llm_brain_strips_code_fence():
    payload = {
        "title": "Title",
        "summary": "Summary",
        "blocks": [{"type": "paragraph", "text": "P"}],
    }
    fenced = "```json\n" + json.dumps(payload) + "\n```"
    brain = LLMContentBrain(client=FakeLLMClient(fenced))

    outline = brain.analyze(
        RawInput(input_type="article_text", content="原始素材")
    )

    assert outline.title == "Title"


def test_llm_brain_falls_back_when_response_is_invalid_json():
    brain = LLMContentBrain(client=FakeLLMClient("not json"))

    outline = brain.analyze(
        RawInput(input_type="article_text", content="First line.\n\nSecond.")
    )

    assert outline.title == "First line."


def test_llm_brain_falls_back_when_client_raises():
    brain = LLMContentBrain(
        client=FakeLLMClient("", raises=RuntimeError("upstream"))
    )

    outline = brain.analyze(
        RawInput(input_type="article_text", content="Fallback content.")
    )

    assert outline.title == "Fallback content."


def test_llm_brain_falls_back_when_schema_invalid():
    brain = LLMContentBrain(
        client=FakeLLMClient(json.dumps({"title": "T", "blocks": "wrong"}))
    )

    outline = brain.analyze(
        RawInput(input_type="article_text", content="Some text.")
    )

    assert outline.title == "Some text."
