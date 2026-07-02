"""Shallow prompt-layer memory.

See docs/wiki/{zh,en}/memory.md for the design contract.
"""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from agent_service.content_pipeline.brain import RawInput


logger = logging.getLogger(__name__)


_MAX_CONTENT_CHARS = 200
_STORAGE_VERSION = 1
_BLOCKED_CATEGORIES = frozenset({"safety_override"})


class MemoryEntry(BaseModel):
    id: str
    category: str
    content: str = Field(max_length=_MAX_CONTENT_CHARS)
    created_at: datetime


class MemoryStore:
    """File-backed shallow memory. Not a knowledge base; not RAG."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)
        self._entries: list[MemoryEntry] | None = None

    def load(self) -> list[MemoryEntry]:
        if self._entries is not None:
            return list(self._entries)
        if not self._path.exists():
            self._entries = []
            return []
        try:
            payload = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("memory_read_failed path=%s reason=%s", self._path, exc)
            self._entries = []
            return []
        raw_entries = payload.get("entries", []) if isinstance(payload, dict) else []
        entries: list[MemoryEntry] = []
        for raw in raw_entries:
            if not isinstance(raw, dict):
                continue
            if raw.get("category") in _BLOCKED_CATEGORIES:
                logger.warning("memory_dropped_safety_override id=%s", raw.get("id"))
                continue
            try:
                entries.append(MemoryEntry.model_validate(raw))
            except ValidationError as exc:
                logger.warning("memory_invalid_entry reason=%s", exc)
        self._entries = entries
        return list(entries)

    def all(self) -> list[MemoryEntry]:
        return self.load()

    def add(self, category: str, content: str) -> MemoryEntry:
        if len(content) > _MAX_CONTENT_CHARS:
            raise ValueError(
                f"memory_content_too_long len={len(content)} max={_MAX_CONTENT_CHARS}"
            )
        entries = self.load()
        entry = MemoryEntry(
            id=f"mem_{uuid.uuid4().hex[:12]}",
            category=category,
            content=content,
            created_at=datetime.now(tz=timezone.utc),
        )
        entries.append(entry)
        self._entries = entries
        self._write(entries)
        return entry

    def match(self, raw: RawInput, limit: int = 5) -> list[MemoryEntry]:
        entries = self.load()
        ordered = sorted(entries, key=lambda e: e.created_at, reverse=True)
        return ordered[:limit]

    def _write(self, entries: list[MemoryEntry]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": _STORAGE_VERSION,
            "entries": [json.loads(e.model_dump_json()) for e in entries],
        }
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, self._path)
        finally:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
