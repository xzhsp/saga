# Skills System

## Purpose

Skills 系统是本项目从开源 Agent 框架（DeerFlow、Helixent、Claude Code 等）借鉴的一项能力：把「可复用的领域知识 / 操作技巧 / 提示片段」从代码里解耦出来，用一份份 `SKILL.md` 文件描述，运行时按需注入到 LLM Brain 的 prompt 里。

对本项目来说，Skills 不是一个可执行的 Agent 框架，而是一个 **提示模板管理层**：

- 让「怎么写微信公众号标题」「摘要风格」「封面文案套路」这类领域约束和代码解耦
- 让人工可以直接改 markdown 文件迭代产品语气，不用改 Python
- 为后续引入更多 Brain（DeepSeek、Claude、豆包……）提供统一的技巧注入接口

Skills 只影响内容装配环节。Publishing Runtime 的白名单和 Safety Guard 的策略仍然由代码硬编码，不受 Skills 影响。

## Current Decision

- Skills 文件放在仓库内 `services/agent_service/skills/` 目录，纳入 Git 版本管理
- 每个技能是一个子目录，内含 `SKILL.md`（必需）+ 可选 `examples/` / `templates/`
- `SKILL.md` 使用 YAML frontmatter + Markdown 正文：
  - `name`：唯一标识，短横线格式
  - `description`：一句话说明何时使用
  - `triggers`：一组关键词或输入类型标签，供 registry 匹配
  - 正文即注入到 prompt 的说明性文本
- 运行时由 `SkillRegistry` 在启动时扫描目录、解析 frontmatter，得到内存中的 `Skill` 列表
- `LLMContentBrain` 在构造 prompt 前，先请 registry 根据 `RawInput` 选出命中的 skills，把它们的正文串成一段「参考技巧」附加到 prompt 前部
- 未命中或目录为空时，行为等同于旧的 prompt，不影响回归

## Rationale

- 与 Helixent / Claude Code 的 SKILL.md 生态兼容：以后引入他们的社区技能包不需要转格式
- Markdown + frontmatter 门槛低，非工程角色也能贡献
- 通过 `triggers` 做粗匹配，避免每次都往 prompt 里塞所有技能，控制 token 开销
- 不引入新依赖，`SkillRegistry` 只用标准库 + `pydantic`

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

`LLMContentBrain` 接收一个可选的 `SkillRegistry`，如果传入且命中非空，就在原 prompt 前插入一段：

```
以下是与本任务相关的编辑技巧，请参考执行：

### <skill.name>
<skill.body>
```

## Risks

- Skills 数量增长后 prompt 会膨胀 → 通过 `triggers` 精确匹配 + 每次注入的技能数量上限（初始 3）来约束
- 领域技巧和 Safety 规则混淆 → 明确 Skills 只做「怎么写」，不做「能不能做」；能不能做仍由 [publishing-safety.md](./publishing-safety.md) 决定
- Skills 目录可能被误编辑 → 通过 pydantic 校验 frontmatter；缺字段的 Skill 在加载阶段被丢弃并 warning

## Open Questions

- 是否需要一个 CLI 或桌面页面来列出当前加载了哪些 skills？暂缓，先看默认目录是否够用
- 是否允许在任务粒度传入自定义 skills？暂不支持，先靠全局目录

## Next Updates

- Phase 2 把 `LLMContentBrain` 改造成通过 `SkillRegistry` 装配 prompt
- 后续引入更多微信编辑相关技能包（标题、摘要、开场白、结尾 CTA）
