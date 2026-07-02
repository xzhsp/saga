# Memory

## Purpose

Memory is a lightweight capability borrowed from open-source agent frameworks (Claude Code, Helixent): persist "stable, cross-session user preferences and domain constraints" to disk and inject them into the prompt at runtime.

For this project, Memory is a **shallow memory**:

- persists stable preferences and key constraints only, not conversation history
- storage location: `~/.saga/memory.json` (overridable via the `SAGA_MEMORY_PATH` env var)
- each entry is a short sentence with a category tag, e.g.
  - `{"category": "voice", "content": "titles must not use question marks"}`
  - `{"category": "safety", "content": "content involving company stock price needs human review"}`
- `MemoryStore` exposes load / append / query APIs
- Phase 2 injects the matched entries into the LLM prompt via middleware

Memory is not a knowledge base and does not do RAG. It is a "prompt-layer user profile".

## Current Decision

- Storage format: a JSON file shaped like:
  ```json
  {
    "version": 1,
    "entries": [
      {"id": "mem_xxx", "category": "voice", "content": "titles must not use question marks", "created_at": "..."}
    ]
  }
  ```
- Each entry is at most 200 characters; longer content is rejected. Categories are free strings, but `voice / safety / template / channel` are the recommended set.
- If the file does not exist on first run, `MemoryStore.load()` returns an empty list. Writes auto-create the parent directory.
- `MemoryStore.match(raw)` currently matches by category only; semantic retrieval is not part of Phase 1.
- Initial per-request injection cap: 5 entries. Phase 2 will thread this through middleware.

## Rationale

- The project already has SQLite, but memory and "replayable runtime evidence" are different concerns: memory is prompt corpus, SQLite is audit evidence. Keeping them separate is cleaner.
- A JSON file is directly hand-editable and portable across environments.
- The `version` field keeps future schema migration straightforward.
- Phase 1 ships CRUD + `match` only; no vector database, no premature abstraction.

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

- User preferences may conflict with [publishing-safety.md](./publishing-safety.md). Memory can only constrain *how to write*; it cannot loosen the Safety whitelist. Entries with `category == "safety_override"` are dropped at load time.
- JSON files can be corrupted by concurrent writes. Writes go through `tempfile` + `os.replace` for atomicity.
- Memory bloat inflates the prompt. Enforce `limit=5`, truncating by `created_at desc`.

## Open Questions

- Should we expire entries? Deferred until we see how it is actually used.
- Should the desktop app expose a "memory manager" page? Revisit in Phase 3.

## Next Updates

- Phase 2 introduces `MemoryInjectMiddleware`, or has `LLMContentBrain` consume it directly.
- Add CLI commands `saga memory add / list / rm` (Phase 3).
