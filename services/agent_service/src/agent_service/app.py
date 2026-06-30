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
