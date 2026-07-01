from __future__ import annotations

from typing import Literal, Protocol

from pydantic import BaseModel


class RawInput(BaseModel):
    """Normalized input for any content brain."""

    input_type: str
    content: str
    title_hint: str | None = None
    source_url: str | None = None


class OutlineBlock(BaseModel):
    type: Literal["paragraph", "heading", "summary"]
    text: str


class Outline(BaseModel):
    """Brain output shape: title, summary, structured blocks.

    Brains return outline-level data only. The pipeline then merges this
    with user-supplied media and channel metadata to produce the final
    ContentPackage.
    """

    title: str
    summary: str
    blocks: list[OutlineBlock]


class ContentBrain(Protocol):
    """Anything that can turn RawInput into an Outline.

    Implementations:
    - RuleBasedContentBrain: deterministic, no external calls
    - LLMContentBrain: calls an LLM
    - DeerFlowAdapter: wraps DeerFlow when integrated
    """

    def analyze(self, raw: RawInput) -> Outline: ...


class LLMClient(Protocol):
    """Narrow LLM surface used by LLMContentBrain.

    Keeping it tiny means swapping providers (OpenAI / Anthropic / 国内) is
    a one-class change. Test doubles can implement this directly.
    """

    def complete_json(self, prompt: str) -> str: ...
