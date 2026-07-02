"""Skills / prompt-tip management layer.

See docs/wiki/{zh,en}/skills-system.md for the design contract.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from pydantic import BaseModel, ValidationError

from agent_service.content_pipeline.brain import RawInput


logger = logging.getLogger(__name__)

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


class Skill(BaseModel):
    name: str
    description: str
    triggers: list[str]
    body: str
    path: Path


class _SkillFront(BaseModel):
    name: str
    description: str
    triggers: list[str]


class SkillRegistry:
    """Scans a directory of SKILL.md files and matches them against RawInput."""

    def __init__(self, root: Path, injection_limit: int = 3) -> None:
        self._root = Path(root)
        self._injection_limit = injection_limit
        self._skills: list[Skill] = []
        self._loaded = False

    def load(self) -> None:
        self._skills = []
        self._loaded = True
        if not self._root.exists():
            return
        for skill_file in sorted(self._root.glob("*/SKILL.md")):
            skill = self._parse(skill_file)
            if skill is not None:
                self._skills.append(skill)

    def all(self) -> list[Skill]:
        if not self._loaded:
            self.load()
        return list(self._skills)

    def match(self, raw: RawInput) -> list[Skill]:
        if not self._loaded:
            self.load()
        hits: list[Skill] = []
        haystack = f"{raw.input_type}\n{raw.content}"
        for skill in self._skills:
            if any(trigger and trigger in haystack for trigger in skill.triggers):
                hits.append(skill)
        return hits[: self._injection_limit]

    def render_prompt_section(self, skills: list[Skill]) -> str:
        if not skills:
            return ""
        parts = ["以下是与本任务相关的编辑技巧，请参考执行："]
        for skill in skills:
            parts.append(f"\n### {skill.name}\n{skill.body.strip()}")
        return "\n".join(parts) + "\n"

    def _parse(self, path: Path) -> Skill | None:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            logger.warning("skill_read_failed path=%s reason=%s", path, exc)
            return None
        match = _FRONTMATTER_RE.match(text)
        if match is None:
            logger.warning("skill_missing_frontmatter path=%s", path)
            return None
        front_raw, body = match.group(1), match.group(2)
        front_data = _parse_yaml_frontmatter(front_raw)
        try:
            front = _SkillFront.model_validate(front_data)
        except ValidationError as exc:
            logger.warning("skill_invalid_frontmatter path=%s reason=%s", path, exc)
            return None
        return Skill(
            name=front.name,
            description=front.description,
            triggers=front.triggers,
            body=body.strip(),
            path=path,
        )


def _parse_yaml_frontmatter(text: str) -> dict[str, object]:
    """Minimal YAML subset parser: `key: value` and `- item` list entries.

    We avoid pulling in PyYAML for a single-purpose reader. SKILL.md files
    only need scalar strings and one flat list.
    """

    result: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        stripped = line.lstrip()
        if stripped.startswith("- ") and current_list_key is not None:
            item = stripped[2:].strip().strip('"').strip("'")
            result.setdefault(current_list_key, [])
            assert isinstance(result[current_list_key], list)
            result[current_list_key].append(item)  # type: ignore[union-attr]
            continue
        if ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()
        if not value:
            result[key] = []
            current_list_key = key
        else:
            result[key] = value.strip('"').strip("'")
            current_list_key = None
    return result
