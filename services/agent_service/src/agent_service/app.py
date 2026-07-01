from pathlib import Path
from typing import Callable

from fastapi import FastAPI

from agent_service.api.tasks import router as tasks_router
from agent_service.content_pipeline.brain_factory import (
    BrainFactory,
    build_default_brain_factory,
)
from agent_service.desktop import router as desktop_router
from agent_service.media_assets.pipeline import (
    MediaAssetsPipeline,
    build_default_media_pipeline,
)
from agent_service.publishing_runtime.factory import (
    RuntimeFactory,
    build_default_factory,
)
from agent_service.storage.repository import Repository


MediaPipelineFactory = Callable[[], MediaAssetsPipeline]


def create_app(
    db_path: Path | None = None,
    runtime_factory: RuntimeFactory | None = None,
    brain_factory: BrainFactory | None = None,
    media_pipeline_factory: MediaPipelineFactory | None = None,
    artifact_root: Path | None = None,
) -> FastAPI:
    app = FastAPI(title="Saga Agent Service")
    repository = Repository(db_path or Path("artifacts/app.db"))
    repository.init_db()
    resolved_artifact_root = Path(artifact_root or "artifacts/runs")
    app.state.repository = repository
    app.state.runtime_factory = runtime_factory or build_default_factory()
    app.state.brain_factory = brain_factory or build_default_brain_factory()
    app.state.media_pipeline_factory = (
        media_pipeline_factory
        or (lambda: build_default_media_pipeline(resolved_artifact_root))
    )
    app.state.artifact_root = resolved_artifact_root
    app.include_router(tasks_router)
    app.include_router(desktop_router)
    return app
