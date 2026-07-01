from agent_service.content_pipeline import brain_factory as brain_factory_module
from agent_service.content_pipeline.brain_factory import build_default_brain_factory
from agent_service.content_pipeline.llm_brain import LLMContentBrain
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain


class _FakeClient:
    def complete_json(self, prompt: str) -> str:
        return "{}"


def test_brain_factory_defaults_to_rule():
    factory = build_default_brain_factory()

    instance = factory()

    assert isinstance(instance, RuleBasedContentBrain)


def test_brain_factory_reads_env(monkeypatch):
    monkeypatch.setenv("SAGA_CONTENT_BRAIN", "llm")
    monkeypatch.setenv("SAGA_LLM_PROVIDER", "openai")
    monkeypatch.setattr(
        brain_factory_module, "_resolve_llm_client", lambda provider: _FakeClient()
    )

    factory = build_default_brain_factory()
    instance = factory()

    assert isinstance(instance, LLMContentBrain)


def test_brain_factory_explicit_kind_overrides_env(monkeypatch):
    monkeypatch.setenv("SAGA_CONTENT_BRAIN", "llm")

    factory = build_default_brain_factory(brain_kind="rule")
    instance = factory()

    assert isinstance(instance, RuleBasedContentBrain)
