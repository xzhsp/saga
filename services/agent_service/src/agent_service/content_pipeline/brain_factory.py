from __future__ import annotations

import os
from typing import Callable

from agent_service.content_pipeline.brain import ContentBrain
from agent_service.content_pipeline.llm_brain import LLMContentBrain
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain


BrainFactory = Callable[[], ContentBrain]


def build_default_brain_factory(
    brain_kind: str | None = None,
    llm_provider: str | None = None,
) -> BrainFactory:
    """Return a factory that creates a ContentBrain instance.

    Selection precedence:
    1. explicit `brain_kind` argument
    2. `SAGA_CONTENT_BRAIN` env var (`rule` | `llm`)
    3. default `rule`

    LLM provider selection:
    - `llm_provider` arg overrides
    - `SAGA_LLM_PROVIDER` env var (`openai` | ...; defaults to `openai`)
    - the actual provider client is built lazily so missing credentials
      only matter when the LLM brain is selected
    """

    kind = (brain_kind or os.environ.get("SAGA_CONTENT_BRAIN", "rule")).lower()
    if kind == "llm":
        provider = (
            llm_provider or os.environ.get("SAGA_LLM_PROVIDER", "openai")
        ).lower()

        def _make_llm() -> ContentBrain:
            client = _resolve_llm_client(provider)
            return LLMContentBrain(client=client)

        return _make_llm

    return RuleBasedContentBrain


def _resolve_llm_client(provider: str):
    if provider == "openai":
        from agent_service.content_pipeline.llm_clients.openai_client import (
            OpenAIClient,
        )

        return OpenAIClient()
    raise ValueError(f"unknown_llm_provider={provider}")
