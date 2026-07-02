# Memory

## Purpose

Memory 是本项目从开源 Agent 框架（Claude Code、Helixent 等）借鉴的一项轻量能力：把「跨任务、跨会话稳定的用户偏好和领域约束」持久化到磁盘，运行时读进来作为 prompt 的一部分。

对本项目来说，Memory 是 **一份浅记忆**：

- 只做「稳定偏好 + 关键约束」的持久化，不做对话历史缓存
- 存放位置：`~/.saga/memory.json`（`SAGA_MEMORY_PATH` 环境变量可覆盖）
- 每条记忆是一段短句 + 分类标签，例如
  - `{"category": "voice", "content": "标题不用问号"}`
  - `{"category": "safety", "content": "涉及公司股价的内容需要人工确认"}`
- 由 `MemoryStore` 提供加载、追加、查询接口
- 在 Phase 2 通过 middleware 把当前用户命中的记忆项注入 LLM prompt

Memory 不是知识库，不承担 RAG；它是「一个提示词层面的用户档案」。

## Current Decision

- 存储格式：JSON 文件，形如
  ```json
  {
    "version": 1,
    "entries": [
      {"id": "mem_xxx", "category": "voice", "content": "标题不用问号", "created_at": "..."}
    ]
  }
  ```
- 每条记忆最长 200 字符，超过报错。类别是自由字符串，但建议在 `voice / safety / template / channel` 中选择。
- 首次运行文件不存在时，`MemoryStore.load()` 返回空列表；写入时会自动创建父目录。
- `MemoryStore.match(raw)` 目前只按类别命中，Phase 1 阶段不做语义检索。
- 每次注入的条目数上限初始设为 5，Phase 2 通过 middleware 落地。

## Rationale

- 项目里已经有 SQLite，但 memory 与「运行时可回放证据」是两码事：memory 是提示语料，SQLite 是审计证据。分开更清晰。
- JSON 文件用户可以直接手编，也可用来跨环境同步。
- 保留 `version` 字段方便后续升级 schema。
- Phase 1 只暴露 CRUD + `match`，不引入向量库，避免过度设计。

## Interfaces

```python
class MemoryEntry(BaseModel):
    id: str
    category: str
    content: str
    created_at: datetime

class MemoryStore:
    def __init__(self, path: Path) -> None: ...
    def load(self) -> list[MemoryEntry]: ...
    def add(self, category: str, content: str) -> MemoryEntry: ...
    def all(self) -> list[MemoryEntry]: ...
    def match(self, raw: RawInput, limit: int = 5) -> list[MemoryEntry]: ...
```

## Risks

- 用户偏好可能与 [publishing-safety.md](./publishing-safety.md) 冲突：Memory 只能约束「怎么写」，不能放宽 Safety 的白名单。加载阶段做基本校验，`category == "safety_override"` 的记忆项直接丢弃。
- JSON 文件可能被并发写坏 → 写入使用 `tempfile + os.replace` 原子替换。
- 记忆膨胀会导致 prompt 过长 → 限定 `limit=5`，超过时按 `created_at desc` 截断。

## Open Questions

- 是否需要一个「记忆过期」机制？暂缓，等实际用起来看。
- 桌面端是否要给一个「记忆管理」页面？Phase 3 再看。

## Next Updates

- Phase 2 引入 `MemoryInjectMiddleware` 或直接由 `LLMContentBrain` 消费
- 补充 CLI 命令 `saga memory add / list / rm`（Phase 3）
