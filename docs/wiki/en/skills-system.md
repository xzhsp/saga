# Skills System

## Purpose

The Skills System is a lightweight capability borrowed from open-source agent frameworks (DeerFlow, Helixent, Claude Code) that decouples reusable domain knowledge, editorial conventions, and prompt fragments from the codebase. Each skill is a `SKILL.md` file. At runtime a registry loads them, matches them against the incoming task, and injects the relevant ones into the LLM Brain's prompt.

For this project, Skills is not an executable agent framework — it is a **prompt-template management layer**:

- keep editorial conventions (headline style, summary tone, cover copywriting patterns) out of Python code
- let non-engineers iterate the product's voice by editing markdown
- provide a uniform way to attach domain tips to future brains (DeepSeek, Claude, Doubao, ...)

Skills only influence the content assembly stage. The Publishing Runtime whitelist and the Safety Guard policy remain hard-coded and are not affected by skills.

## Current Decision

- Skills live inside the repo at `services/agent_service/skills/` and are version-controlled.
- Each skill is a subdirectory containing `SKILL.md` (required) plus optional `examples/` / `templates/`.
- `SKILL.md` uses YAML frontmatter plus Markdown body:
  - `name`: unique kebab-case identifier
  - `description`: one-line explanation of when to use it
  - `triggers`: keyword or input-type tags used by the registry to match tasks
  - the body is the descriptive text that gets injected into the prompt
- At runtime, `SkillRegistry` scans the directory, parses frontmatter, and holds the resulting `Skill` list in memory.
- Before building its prompt, `LLMContentBrain` asks the registry to match against the current `RawInput`, and prepends the matched bodies as a "reference tips" section.
- If nothing matches or the directory is empty, behaviour equals the original prompt — no regression risk.

## Rationale

- Compatible with the Helixent / Claude Code SKILL.md ecosystem; future community skill packs can be dropped in without conversion.
- Markdown plus frontmatter has a low barrier — non-engineers can contribute.
- `triggers` provide coarse matching so we don't blindly stuff every skill into every prompt and blow the token budget.
- No new dependencies: `SkillRegistry` uses only the standard library plus `pydantic`.

## Interfaces

```python
class Skill(BaseModel):
    name: str
    description: str
    triggers: list[str]
    body: str
    path: Path

class SkillRegistry:
    def __init__(self, root: Path) -> None: ...
    def load(self) -> None: ...
    def all(self) -> list[Skill]: ...
    def match(self, raw: RawInput) -> list[Skill]: ...
    def render_prompt_section(self, skills: list[Skill]) -> str: ...
```

`LLMContentBrain` takes an optional `SkillRegistry`. When it is provided and produces a non-empty match, a section like the following is prepended to the original prompt:

```
The following editorial tips apply to this task; please follow them:

### <skill.name>
<skill.body>
```

## Risks

- As the skill count grows the prompt can bloat. Mitigation: precise `triggers`, and a per-request injection cap (initial value: 3).
- Domain tips and safety rules could get confused. Skills only describe *how to write*; whether an action is allowed remains governed by [publishing-safety.md](./publishing-safety.md).
- Skills folder can be edited by mistake. Frontmatter is validated with pydantic; skills that fail validation are dropped at load time with a warning.

## Open Questions

- Do we need a CLI or desktop page to list currently-loaded skills? Deferred until the default directory feels insufficient.
- Should tasks be able to pass ad-hoc skills at request time? Not for now — global folder only.

## Next Updates

- Phase 2 refactors `LLMContentBrain` to build prompts through `SkillRegistry`.
- Future work seeds WeChat-specific packs (headline, summary, opener, CTA).
