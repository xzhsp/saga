from __future__ import annotations

import re

from agent_service.content_pipeline.brain import Outline, OutlineBlock, RawInput


_SUMMARY_LIMIT = 160
_TITLE_FALLBACK = "Untitled Draft"


class RuleBasedContentBrain:
    """Deterministic offline brain used as default and as LLM fallback.

    Behavior is identical to the original `build_content_package` shape so
    older tests stay green when no LLM is configured.
    """

    def analyze(self, raw: RawInput) -> Outline:
        content = raw.content.strip()
        title_hint = raw.title_hint
        raw_segments = [part.strip() for part in content.split("\n\n") if part.strip()]
        blocks = [_classify_segment(segment) for segment in raw_segments]
        title = _resolve_title(title_hint, blocks)
        summary = _build_summary(blocks)
        return Outline(title=title, summary=summary, blocks=blocks)


def _classify_segment(segment: str) -> OutlineBlock:
    heading_match = re.match(r"^(#{1,6})\s+(.+)", segment)
    if heading_match:
        return OutlineBlock(type="heading", text=heading_match.group(2).strip())
    if len(segment) <= 40 and segment.endswith(("：", ":")):
        return OutlineBlock(type="heading", text=segment.rstrip("：:"))
    return OutlineBlock(type="paragraph", text=segment)


def _resolve_title(title_hint: str | None, blocks: list[OutlineBlock]) -> str:
    if title_hint:
        return title_hint
    for block in blocks:
        if block.type == "heading" and block.text:
            return block.text
    for block in blocks:
        if block.type == "paragraph" and block.text:
            first_line = block.text.splitlines()[0].strip()
            if first_line:
                return first_line
    return _TITLE_FALLBACK


def _build_summary(blocks: list[OutlineBlock]) -> str:
    for block in blocks:
        if block.type == "paragraph" and block.text:
            text = block.text.strip()
            if len(text) <= _SUMMARY_LIMIT:
                return text
            return text[: _SUMMARY_LIMIT - 1].rstrip() + "…"
    return ""
