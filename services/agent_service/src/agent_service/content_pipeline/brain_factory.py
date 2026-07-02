from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from agent_service.content_pipeline.brain import ContentBrain
from agent_service.content_pipeline.llm_brain import LLMContentBrain
from agent_service.content_pipeline.rule_brain import RuleBasedContentBrain
from agent_service.content_pipeline.skills import SkillRegistry


BrainFactory = Callable[[], ContentBrain]


_DEFAULT_SKILLS_DIR = (
    Path(__file__).resolve().parents[3] / "skills"
)


def build_default_brain_factory(
    brain_kind: str | None = None,
    llm_provider: str | None = None,
    skills_dir: Path | None = None,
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

    Skills:
    - `skills_dir` arg overrides
    - `SAGA_SKILLS_DIR` env var
    - defaults to `services/agent_service/skills` (relative to this file)
    - LLM brain gets a `SkillRegistry` pointing at that dir; if the dir
      is missing or empty the registry silently produces no injection
    """

    kind = (brain_kind or os.environ.get("SAGA_CONTENT_BRAIN", "rule")).lower()
    if kind == "llm":
        provider = (
            llm_provider or os.environ.get("SAGA_LLM_PROVIDER", "openai")
        ).lower()
        resolved_skills_dir = _resolve_skills_dir(skills_dir)

        def _make_llm() -> ContentBrain:
            client = _resolve_llm_client(provider)
            registry = SkillRegistry(resolved_skills_dir)
            registry.load()
            return LLMContentBrain(client=client, skills=registry)

        return _make_llm

    return RuleBasedContentBrain


def _resolve_skills_dir(skills_dir: Path | None) -> Path:
    if skills_dir is not None:
        return Path(skills_dir)
    env = os.environ.get("SAGA_SKILLS_DIR")
    if env:
        return Path(env)
    return _DEFAULT_SKILLS_DIR


def _resolve_llm_client(provider: str):
    if provider == "openai":
        from agent_service.content_pipeline.llm_clients.openai_client import (
            OpenAIClient,
        )

        return OpenAIClient()
    raise ValueError(f"unknown_llm_provider={provider}")
