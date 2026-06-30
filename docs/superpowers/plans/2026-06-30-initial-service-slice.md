# Initial Service Slice Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first implementation slice: repository skeleton, canonical content-package schema, SQLite-backed persistence, and the minimal task API.

**Architecture:** The first slice uses a local Python background service as the only executable backend. It defines stable internal models first, persists tasks and content packages into SQLite, and exposes a narrow API that can create tasks, read task state, and trigger a publish placeholder flow without yet automating WeChat.

**Tech Stack:** Python 3, FastAPI, Pydantic, SQLite, pytest

## Global Constraints

- Platform: `macOS`
- Product form: `resident desktop agent app`
- Initial domain: `content assembly and WeChat Official Account web publishing`
- Initial publishing target: generate a draft and land it on the WeChat web editor page
- Final publish step: always requires explicit human confirmation
- Content assembly must produce a canonical content package before channel-specific publishing starts
- Publishing Runtime must not consume raw user input directly; it should consume the canonical content package or structured actions

---

### Task 1: Repository Skeleton And Python Service Layout

**Files:**
- Create: `/Users/bytedance/Documents/saga 2/apps/desktop/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/apps/desktop/src/main/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/apps/desktop/src/preload/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/apps/desktop/src/renderer/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/pyproject.toml`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/__init__.py`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/app.py`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/api/__init__.py`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/models/__init__.py`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/storage/__init__.py`
- Create: `/Users/bytedance/Documents/saga 2/tests/unit/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/tests/integration/.gitkeep`
- Create: `/Users/bytedance/Documents/saga 2/tests/fixtures/.gitkeep`
- Test: `/Users/bytedance/Documents/saga 2/tests/unit/test_import_app.py`

**Interfaces:**
- Consumes: none
- Produces: `agent_service.app:create_app() -> FastAPI`

- [ ] **Step 1: Write the failing test**

```python
from agent_service.app import create_app


def test_create_app_returns_fastapi_instance():
    app = create_app()

    assert app.title == "Saga Agent Service"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_import_app.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing `create_app`

- [ ] **Step 3: Write minimal implementation**

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    return FastAPI(title="Saga Agent Service")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_import_app.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add apps services tests
git commit -m "chore: scaffold initial service layout"
```

### Task 2: Canonical Content Package Schema

**Files:**
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/models/content_package.py`
- Test: `/Users/bytedance/Documents/saga 2/tests/unit/test_content_package_schema.py`

**Interfaces:**
- Consumes: none
- Produces: `ContentPackage`, `BodyBlock`, `ImageAsset`, `CoverImage`, `SourceMeta`, `PublishingMeta`

- [ ] **Step 1: Write the failing test**

```python
from agent_service.models.content_package import ContentPackage


def test_content_package_requires_minimal_fields():
    package = ContentPackage(
        title="A title",
        summary="A summary",
        body_blocks=[{"type": "paragraph", "text": "Hello"}],
        images=[],
        cover_image=None,
        source_meta={"input_type": "article_text"},
        publishing_meta={"channel": "wechat_official_account", "draft_status": "created"},
    )

    assert package.title == "A title"
    assert package.body_blocks[0].type == "paragraph"
    assert package.publishing_meta.channel == "wechat_official_account"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_content_package_schema.py -v`
Expected: FAIL with `ModuleNotFoundError` or missing model types

- [ ] **Step 3: Write minimal implementation**

```python
from typing import Literal

from pydantic import BaseModel


class BodyBlock(BaseModel):
    type: Literal["paragraph", "heading", "image", "summary"]
    text: str | None = None
    image_ref: str | None = None


class ImageAsset(BaseModel):
    asset_id: str
    path: str
    role: str
    source: str


class CoverImage(BaseModel):
    path: str
    source: str


class SourceMeta(BaseModel):
    input_type: str
    source_url: str | None = None
    original_title: str | None = None


class PublishingMeta(BaseModel):
    channel: str
    draft_status: str
    human_confirmation_required: bool = True


class ContentPackage(BaseModel):
    title: str
    summary: str
    body_blocks: list[BodyBlock]
    images: list[ImageAsset]
    cover_image: CoverImage | None
    source_meta: SourceMeta
    publishing_meta: PublishingMeta
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_content_package_schema.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add services/agent_service/src/agent_service/models/content_package.py tests/unit/test_content_package_schema.py
git commit -m "feat: add content package schema"
```

### Task 3: SQLite Persistence For Tasks And Content Packages

**Files:**
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/storage/repository.py`
- Test: `/Users/bytedance/Documents/saga 2/tests/unit/test_repository.py`

**Interfaces:**
- Consumes: `ContentPackage`
- Produces: `Repository.init_db() -> None`, `Repository.create_task(...) -> dict`, `Repository.get_task(task_id: str) -> dict | None`, `Repository.save_content_package(task_id: str, package: ContentPackage) -> None`

- [ ] **Step 1: Write the failing test**

```python
from pathlib import Path

from agent_service.models.content_package import ContentPackage
from agent_service.storage.repository import Repository


def test_repository_can_create_and_read_task(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()

    record = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint="hint",
        source_url=None,
    )

    loaded = repo.get_task(record["task_id"])

    assert loaded is not None
    assert loaded["input_type"] == "article_text"
    assert loaded["status"] == "created"


def test_repository_can_save_content_package(tmp_path: Path):
    repo = Repository(tmp_path / "app.db")
    repo.init_db()
    record = repo.create_task(
        input_type="article_text",
        content="hello world",
        title_hint=None,
        source_url=None,
    )

    package = ContentPackage(
        title="A title",
        summary="A summary",
        body_blocks=[{"type": "paragraph", "text": "Hello"}],
        images=[],
        cover_image=None,
        source_meta={"input_type": "article_text"},
        publishing_meta={"channel": "wechat_official_account", "draft_status": "created"},
    )

    repo.save_content_package(record["task_id"], package)
    loaded = repo.get_task(record["task_id"])

    assert loaded["content_package_title"] == "A title"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_repository.py -v`
Expected: FAIL with missing repository implementation

- [ ] **Step 3: Write minimal implementation**

```python
import json
import sqlite3
import uuid
from pathlib import Path

from agent_service.models.content_package import ContentPackage


class Repository:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                \"\"\"
                create table if not exists tasks (
                    task_id text primary key,
                    input_type text not null,
                    content text not null,
                    title_hint text,
                    source_url text,
                    status text not null,
                    content_package_json text,
                    content_package_title text
                )
                \"\"\"
            )

    def create_task(self, input_type: str, content: str, title_hint: str | None, source_url: str | None) -> dict:
        task_id = f"task_{uuid.uuid4().hex[:8]}"
        row = {
            "task_id": task_id,
            "input_type": input_type,
            "content": content,
            "title_hint": title_hint,
            "source_url": source_url,
            "status": "created",
        }
        with self._connect() as conn:
            conn.execute(
                \"insert into tasks (task_id, input_type, content, title_hint, source_url, status) values (?, ?, ?, ?, ?, ?)\",
                (task_id, input_type, content, title_hint, source_url, "created"),
            )
        return row

    def get_task(self, task_id: str) -> dict | None:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("select * from tasks where task_id = ?", (task_id,)).fetchone()
        return dict(row) if row else None

    def save_content_package(self, task_id: str, package: ContentPackage) -> None:
        with self._connect() as conn:
            conn.execute(
                \"update tasks set content_package_json = ?, content_package_title = ? where task_id = ?\",
                (package.model_dump_json(), package.title, task_id),
            )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=services/agent_service/src pytest tests/unit/test_repository.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add services/agent_service/src/agent_service/storage/repository.py tests/unit/test_repository.py
git commit -m "feat: add sqlite task repository"
```

### Task 4: Minimal Task API

**Files:**
- Modify: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/app.py`
- Create: `/Users/bytedance/Documents/saga 2/services/agent_service/src/agent_service/api/tasks.py`
- Test: `/Users/bytedance/Documents/saga 2/tests/integration/test_task_api.py`

**Interfaces:**
- Consumes: `Repository.create_task`, `Repository.get_task`
- Produces: `POST /tasks`, `GET /tasks/{task_id}`, `POST /tasks/{task_id}/publish`

- [ ] **Step 1: Write the failing test**

```python
from fastapi.testclient import TestClient

from agent_service.app import create_app


def test_post_tasks_creates_task(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)

    response = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": "Hint",
            "content": "Body",
            "source_url": None,
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "created"
    assert payload["task_id"].startswith("task_")


def test_get_task_returns_task_state(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.get(f"/tasks/{created['task_id']}")

    assert response.status_code == 200
    assert response.json()["task_id"] == created["task_id"]


def test_publish_endpoint_marks_publish_requested(tmp_path):
    app = create_app(tmp_path / "app.db")
    client = TestClient(app)
    created = client.post(
        "/tasks",
        json={
            "input_type": "article_text",
            "title_hint": None,
            "content": "Body",
            "source_url": None,
        },
    ).json()

    response = client.post(f"/tasks/{created['task_id']}/publish")

    assert response.status_code == 202
    assert response.json()["status"] == "publish_requested"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=services/agent_service/src pytest tests/integration/test_task_api.py -v`
Expected: FAIL with missing routes or wrong app signature

- [ ] **Step 3: Write minimal implementation**

```python
from pathlib import Path

from fastapi import FastAPI

from agent_service.api.tasks import router as tasks_router
from agent_service.storage.repository import Repository


def create_app(db_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="Saga Agent Service")
    repository = Repository(db_path or Path("artifacts/app.db"))
    repository.init_db()
    app.state.repository = repository
    app.include_router(tasks_router)
    return app
```

And routes:

```python
from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel


router = APIRouter()


class CreateTaskRequest(BaseModel):
    input_type: str
    title_hint: str | None = None
    content: str
    source_url: str | None = None


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(payload: CreateTaskRequest, request: Request):
    repo = request.app.state.repository
    return repo.create_task(
        input_type=payload.input_type,
        content=payload.content,
        title_hint=payload.title_hint,
        source_url=payload.source_url,
    )


@router.get("/tasks/{task_id}")
def get_task(task_id: str, request: Request):
    repo = request.app.state.repository
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    return task


@router.post("/tasks/{task_id}/publish", status_code=status.HTTP_202_ACCEPTED)
def publish_task(task_id: str, request: Request):
    repo = request.app.state.repository
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    return {"task_id": task_id, "status": "publish_requested"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=services/agent_service/src pytest tests/integration/test_task_api.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add services/agent_service/src/agent_service/app.py services/agent_service/src/agent_service/api/tasks.py tests/integration/test_task_api.py
git commit -m "feat: add minimal task api"
```
