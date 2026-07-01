from __future__ import annotations

import json
import logging

from pydantic import ValidationError

from agent_service.content_pipeline.brain import (
    LLMClient,
    Outline,
    RawInput,
)
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain


logger = logging.getLogger(__name__)


_PROMPT_TEMPLATE = """你是一个微信公众号编辑助手。请把下面的素材改写成发布草稿。

要求：
- 输出严格 JSON，字段为 title / summary / blocks
- title 不超过 30 字
- summary 不超过 120 字
- blocks 是数组，每项 {{"type": "heading" | "paragraph" | "summary", "text": "..."}}
- 至少包含一个 heading 和两个 paragraph
- 全部使用简体中文
- 不要输出 JSON 以外的任何字符

素材类型: {input_type}
原标题提示: {title_hint}
来源链接: {source_url}

正文素材:
---
{content}
---
"""


class LLMContentBrain:
    """ContentBrain implementation backed by an LLM.

    Design notes:
    - the LLM only sees one prompt and must return strict JSON
    - any parse / validation failure falls back to the rule-based brain
      so the publish loop never blocks on flaky LLM output
    - the prompt is intentionally short; richer planning belongs to a
      future DeerFlow adapter, not this minimal client
    """

    def __init__(
        self,
        client: LLMClient,
        fallback: RuleBasedContentBrain | None = None,
    ) -> None:
        self._client = client
        self._fallback = fallback or RuleBasedContentBrain()

    def analyze(self, raw: RawInput) -> Outline:
        prompt = _build_prompt(raw)
        try:
            response = self._client.complete_json(prompt)
            data = _extract_json(response)
            return Outline.model_validate(data)
        except (ValueError, ValidationError, json.JSONDecodeError) as exc:
            logger.warning("llm_brain_fallback reason=%s", exc)
            return self._fallback.analyze(raw)
        except Exception as exc:  # noqa: BLE001 - LLM clients are external
            logger.warning("llm_brain_unexpected_error reason=%s", exc)
            return self._fallback.analyze(raw)


def _build_prompt(raw: RawInput) -> str:
    return _PROMPT_TEMPLATE.format(
        input_type=raw.input_type,
        title_hint=raw.title_hint or "无",
        source_url=raw.source_url or "无",
        content=raw.content.strip(),
    )


def _extract_json(response: str) -> dict:
    response = response.strip()
    if not response:
        raise ValueError("empty_response")
    if response.startswith("```"):
        response = response.strip("`")
        if response.startswith("json"):
            response = response[4:]
        response = response.strip()
    return json.loads(response)
