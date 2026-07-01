from agent_service.content_pipeline.brain import RawInput
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain


def test_rule_brain_classifies_markdown_heading():
    outline = RuleBasedContentBrain().analyze(
        RawInput(
            input_type="article_text",
            content="# Big Idea\n\nIntro paragraph.\n\n## Section A\n\nDetails.",
        )
    )

    assert outline.title == "Big Idea"
    types = [block.type for block in outline.blocks]
    assert "heading" in types


def test_rule_brain_clips_long_summary():
    outline = RuleBasedContentBrain().analyze(
        RawInput(
            input_type="article_text",
            content="A" * 400,
        )
    )

    assert len(outline.summary) <= 160
    assert outline.summary.endswith("…")


def test_rule_brain_falls_back_to_first_line_title():
    outline = RuleBasedContentBrain().analyze(
        RawInput(
            input_type="article_text",
            content="Short intro line.\n\nFollow up paragraph.",
        )
    )

    assert outline.title == "Short intro line."
