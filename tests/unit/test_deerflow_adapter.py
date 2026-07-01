from agent_service.content_pipeline.brain import RawInput
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain
from agent_service.deerflow_adapter import DeerFlowAdapter


def test_deerflow_adapter_forwards_to_wrapped_brain():
    adapter = DeerFlowAdapter(brain=RuleBasedContentBrain())

    outline = adapter.analyze(
        RawInput(input_type="article_text", content="Lead.\n\nBody.")
    )

    assert outline.title == "Lead."
