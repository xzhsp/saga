from pathlib import Path
from typing import Any, Callable
import os
import shutil

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ValidationError

from agent_service.content_pipeline.assembler import build_content_package
from agent_service.content_pipeline.brain import RawInput
from agent_service.content_pipeline.middleware import (
    MiddlewareChain,
    PipelineContext,
)
from agent_service.content_pipeline.middlewares import (
    LoggingMiddleware,
    SafetyBridgeMiddleware,
    TimingMiddleware,
)
from agent_service.models.content_package import ContentPackage
from agent_service.observation.verifier import Verifier
from agent_service.safety.guard import SafetyGuard


router = APIRouter()


class ImageInput(BaseModel):
    path: str
    role: str | None = None
    source: str | None = None
    asset_id: str | None = None


class CreateTaskRequest(BaseModel):
    input_type: str
    title_hint: str | None = None
    content: str
    source_url: str | None = None
    images: list[ImageInput] | None = None


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(payload: CreateTaskRequest, request: Request):
    repo = request.app.state.repository
    task = repo.create_task(
        input_type=payload.input_type,
        content=payload.content,
        title_hint=payload.title_hint,
        source_url=payload.source_url,
    )
    content_package = build_content_package(
        payload.model_dump(),
        brain=request.app.state.brain_factory(),
        media_pipeline=request.app.state.media_pipeline_factory(),
    )
    repo.save_content_package(task["task_id"], content_package)
    repo.save_image_assets(
        task["task_id"],
        [image.model_dump() for image in content_package.images],
    )
    return task


@router.get("/tasks")
def list_tasks(request: Request, limit: int = 50):
    repo = request.app.state.repository
    return {"tasks": repo.list_tasks(limit=limit)}


@router.get("/tasks/{task_id}")
def get_task(task_id: str, request: Request):
    repo = request.app.state.repository
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    runs = repo.list_task_runs(task_id)
    images = repo.list_image_assets(task_id)
    return {**task, "runs": runs, "image_assets": images}


@router.delete("/tasks/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(task_id: str, request: Request):
    """Delete a task, all of its runs, and their on-disk artifacts.

    Only touches artifact directories under `artifact_root`; the login
    session under `SAGA_PLAYWRIGHT_USER_DATA` is untouched.
    """
    repo = request.app.state.repository
    result = repo.delete_task(task_id)
    if not result["deleted"]:
        raise HTTPException(status_code=404, detail="task_not_found")

    artifact_root: Path = request.app.state.artifact_root
    removed_dirs: list[str] = []
    for run_id in result["run_ids"]:
        run_dir = (artifact_root / run_id).resolve()
        # Defense-in-depth: only rmtree paths that are actually children
        # of artifact_root, in case a run_id ever contains path traversal.
        try:
            run_dir.relative_to(artifact_root.resolve())
        except ValueError:
            continue
        if run_dir.exists() and run_dir.is_dir():
            shutil.rmtree(run_dir, ignore_errors=True)
            removed_dirs.append(str(run_dir))
    return {
        "task_id": task_id,
        "deleted": True,
        "run_ids": result["run_ids"],
        "removed_dirs": removed_dirs,
    }


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request):
    repo = request.app.state.repository
    run = repo.get_task_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run_not_found")
    return {
        **run,
        "steps": repo.list_steps(run_id),
        "action_events": repo.list_action_events(run_id),
        "observations": repo.list_observations(run_id),
        "verifications": repo.list_verifications(run_id),
    }


@router.get("/runs/{run_id}/artifacts/{filename}")
def get_run_artifact(run_id: str, filename: str, request: Request) -> FileResponse:
    if "/" in filename or "\\" in filename or filename in {"", ".", ".."}:
        raise HTTPException(status_code=400, detail="invalid_filename")
    artifact_root: Path = request.app.state.artifact_root
    run_dir = (artifact_root / run_id).resolve()
    target = (run_dir / filename).resolve()
    if not str(target).startswith(str(run_dir) + "/") and target != run_dir:
        raise HTTPException(status_code=400, detail="path_escape")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="artifact_not_found")
    return FileResponse(str(target))


@router.post("/tasks/{task_id}/confirm", status_code=status.HTTP_200_OK)
def confirm_task(task_id: str, request: Request):
    repo = request.app.state.repository
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    if task["status"] not in {"publish_requested", "needs_human_confirmation"}:
        raise HTTPException(status_code=409, detail="task_not_awaiting_confirmation")
    repo.update_task_status(task_id, "human_confirmed")
    return {"task_id": task_id, "status": "human_confirmed"}


@router.post("/tasks/{task_id}/publish", status_code=status.HTTP_202_ACCEPTED)
def publish_task(task_id: str, request: Request):
    repo = request.app.state.repository
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")

    content_package_json = task.get("content_package_json")
    if not content_package_json:
        raise HTTPException(status_code=409, detail="content_package_missing")
    try:
        content_package = ContentPackage.model_validate_json(content_package_json)
    except ValidationError as exc:
        raise HTTPException(status_code=409, detail="content_package_invalid") from exc

    guard = SafetyGuard()
    runtime_factory = request.app.state.runtime_factory
    runtime = runtime_factory()
    verifier = Verifier()
    run = repo.create_task_run(task_id)
    repo.update_run_status(run["run_id"], "running")

    artifact_root: Path = request.app.state.artifact_root
    run_artifact_dir = artifact_root / run["run_id"]
    runtime.set_run_context(run["run_id"], run_artifact_dir)
    runtime.start()

    pipeline = _build_pipeline(runtime, content_package)
    chain = _build_default_chain(guard)
    ctx = _build_pipeline_context(task_id, run["run_id"], task)

    final_run_status, final_task_status = _execute_pipeline(
        repo=repo,
        run_id=run["run_id"],
        pipeline=pipeline,
        guard=guard,
        runtime=runtime,
        verifier=verifier,
        start_step_order=1,
        chain=chain,
        ctx=ctx,
    )

    repo.update_run_status(run["run_id"], final_run_status)
    repo.update_task_status(task_id, final_task_status)

    return _run_snapshot(repo, task_id, run["run_id"], final_task_status)


@router.post(
    "/runs/{run_id}/steps/{step_id}/retry", status_code=status.HTTP_202_ACCEPTED
)
def retry_step(run_id: str, step_id: str, request: Request):
    """Re-execute the entire pipeline for `run_id`, preserving step_ids.

    Even though the endpoint is named per-step (so the UI can offer a
    button next to a failing step), the actual semantics is "resume this
    run from the beginning". Pipeline steps have real dependencies —
    e.g. save_draft requires the editor to be open — so running just the
    failed step in a fresh runtime would fail with needs_editor. Reusing
    existing step_ids keeps the run's history linear while the runtime
    state is rebuilt end-to-end.
    """
    repo = request.app.state.repository
    run = repo.get_task_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run_not_found")
    steps = repo.list_steps(run_id)
    target = next((s for s in steps if s["step_id"] == step_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="step_not_found")
    if target["status"] == "completed":
        raise HTTPException(status_code=409, detail="step_already_completed")

    task = repo.get_task(run["task_id"])
    if task is None:
        raise HTTPException(status_code=404, detail="task_not_found")
    content_package_json = task.get("content_package_json")
    if not content_package_json:
        raise HTTPException(status_code=409, detail="content_package_missing")
    try:
        content_package = ContentPackage.model_validate_json(content_package_json)
    except ValidationError as exc:
        raise HTTPException(status_code=409, detail="content_package_invalid") from exc

    guard = SafetyGuard()
    runtime_factory = request.app.state.runtime_factory
    runtime = runtime_factory()
    verifier = Verifier()

    artifact_root: Path = request.app.state.artifact_root
    run_artifact_dir = artifact_root / run_id
    runtime.set_run_context(run_id, run_artifact_dir)
    runtime.start()

    pipeline = _build_pipeline(runtime, content_package)
    if target["step_order"] > len(pipeline):
        runtime.stop()
        raise HTTPException(status_code=409, detail="step_order_out_of_range")

    repo.update_run_status(run_id, "running")

    existing_by_order = {s["step_order"]: s for s in steps}

    chain = _build_default_chain(guard)
    ctx = _build_pipeline_context(run["task_id"], run_id, task)

    final_run_status, final_task_status = _execute_pipeline(
        repo=repo,
        run_id=run_id,
        pipeline=pipeline,
        guard=guard,
        runtime=runtime,
        verifier=verifier,
        start_step_order=1,
        existing_steps_by_order=existing_by_order,
        chain=chain,
        ctx=ctx,
    )

    repo.update_run_status(run_id, final_run_status)
    repo.update_task_status(run["task_id"], final_task_status)

    return _run_snapshot(repo, run["task_id"], run_id, final_task_status)


def _execute_pipeline(
    *,
    repo,
    run_id: str,
    pipeline: list[tuple[str, Callable[[], dict[str, Any]], dict[str, Any] | None]],
    guard: SafetyGuard,
    runtime: Any,
    verifier: Verifier,
    start_step_order: int,
    existing_steps_by_order: dict[int, dict[str, Any]] | None = None,
    chain: MiddlewareChain | None = None,
    ctx: PipelineContext | None = None,
) -> tuple[str, str]:
    """Run the pipeline from `start_step_order` and return final statuses.

    Splits out of `publish_task` so `retry_step` can reuse the same loop
    on an existing run. When `existing_steps_by_order` is provided, we
    reuse the previously-created step row (same step_id) instead of
    inserting a duplicate — this keeps the run history linear.

    Middleware (`chain` + `ctx`) is optional; a `None` chain behaves as
    the empty chain, keeping any historical callers working.
    """
    active_chain = chain if chain is not None else MiddlewareChain([])
    active_ctx = ctx if ctx is not None else _fallback_pipeline_context(run_id)

    final_run_status = "completed"
    final_task_status = "publish_requested"
    active_chain.before_pipeline(active_ctx)
    try:
        for step_order, (action_name, executor, details) in enumerate(
            pipeline, start=1
        ):
            if step_order < start_step_order:
                continue

            decision = guard.evaluate(action_name)
            if decision["decision"] != "allow":
                final_run_status = "blocked"
                final_task_status = "blocked"
                break

            active_chain.before_action(active_ctx, action_name)
            before_observation = runtime.capture_observation()
            step_record = (existing_steps_by_order or {}).get(step_order)
            if step_record is None:
                step_record = repo.create_step(run_id, action_name, step_order)
            else:
                # Re-executing an existing row; drop it back to pending so
                # the UI reflects the retry immediately.
                repo.update_step_status(step_record["step_id"], "pending")
            step_id = step_record["step_id"]

            result = executor()
            after_observation = runtime.capture_observation()

            repo.create_action_event(
                run_id=run_id,
                step_id=step_id,
                action_name=action_name,
                status=result["status"],
                details=details,
            )
            repo.create_observation(
                run_id=run_id,
                step_id=step_id,
                **after_observation,
            )
            verification = verifier.verify(
                action_name=action_name,
                before=before_observation,
                after=after_observation,
                action_result=result,
            )
            repo.create_verification(
                run_id=run_id,
                step_id=step_id,
                status=verification.status,
                reason=verification.reason,
                retryable=verification.retryable,
            )

            action_bundle = {
                "action": action_name,
                "result": result,
                "verification": verification,
            }
            active_chain.after_action(active_ctx, action_name, action_bundle)

            if verification.status == "success":
                repo.update_step_status(step_id, "completed")
                continue

            repo.update_step_status(step_id, verification.status)
            final_run_status = _run_status_from_verification(verification.status)
            final_task_status = _task_status_from_verification(verification.status)
            break
    except BaseException as exc:
        active_chain.on_error(active_ctx, exc)
        raise
    finally:
        runtime.stop()
        active_chain.after_pipeline(active_ctx)
    return final_run_status, final_task_status


def _run_snapshot(
    repo, task_id: str, run_id: str, final_task_status: str
) -> dict[str, Any]:
    steps = repo.list_steps(run_id)
    action_events = repo.list_action_events(run_id)
    observations = repo.list_observations(run_id)
    verifications = repo.list_verifications(run_id)
    run_record = repo.get_task_run(run_id)
    return {
        "task_id": task_id,
        "run_id": run_id,
        "status": final_task_status,
        "run_status": run_record["status"],
        "steps": steps,
        "action_events": action_events,
        "observations": observations,
        "verifications": verifications,
    }


def _build_pipeline(
    runtime: Any, content_package: ContentPackage
) -> list[tuple[str, Callable[[], dict[str, Any]], dict[str, Any] | None]]:
    pipeline: list[tuple[str, Callable[[], dict[str, Any]], dict[str, Any] | None]] = [
        ("open_wechat_editor", lambda: runtime.open_wechat_editor(), None),
        (
            "fill_title",
            lambda: runtime.fill_title(content_package.title),
            {"title": content_package.title},
        ),
        (
            "fill_summary",
            lambda: runtime.fill_summary(content_package.summary),
            {"summary": content_package.summary},
        ),
        (
            "fill_body_blocks",
            lambda: runtime.fill_body_blocks(content_package.body_blocks),
            {"block_count": len(content_package.body_blocks)},
        ),
    ]

    upload_box: dict[str, dict[str, Any]] = {}
    for image in content_package.images:
        asset_id = image.asset_id
        path = image.path
        pipeline.append(
            (
                "upload_image",
                _make_upload_step(runtime, upload_box, asset_id, path),
                {"asset_id": asset_id, "path": path},
            )
        )
        pipeline.append(
            (
                "insert_image",
                _make_insert_step(runtime, upload_box, asset_id),
                {"asset_id": asset_id},
            )
        )

    if content_package.cover_image is not None:
        cover_path = content_package.cover_image.path
        pipeline.append(
            (
                "set_cover",
                lambda path=cover_path: runtime.set_cover(path),
                {"cover_path": cover_path, "source": content_package.cover_image.source},
            )
        )

    pipeline.append(("save_draft", lambda: runtime.save_draft(), None))
    return pipeline


def _make_upload_step(
    runtime: Any,
    upload_box: dict[str, dict[str, Any]],
    asset_id: str,
    path: str,
) -> Callable[[], dict[str, Any]]:
    def _run() -> dict[str, Any]:
        result = runtime.upload_image(path)
        uploaded = result.get("uploaded_image")
        if uploaded:
            upload_box[asset_id] = uploaded
        return result

    return _run


def _make_insert_step(
    runtime: Any,
    upload_box: dict[str, dict[str, Any]],
    asset_id: str,
) -> Callable[[], dict[str, Any]]:
    def _run() -> dict[str, Any]:
        uploaded = upload_box.get(asset_id)
        if not uploaded:
            return {"action": "insert_image", "status": "missing_upload"}
        return runtime.insert_image(uploaded)

    return _run


def _run_status_from_verification(status: str) -> str:
    if status == "needs_human_confirmation":
        return "needs_human_confirmation"
    if status == "retryable_failure":
        return "retryable_failure"
    return "failed"


def _task_status_from_verification(status: str) -> str:
    if status == "needs_human_confirmation":
        return "needs_human_confirmation"
    return "publish_failed"


def _build_default_chain(guard: SafetyGuard) -> MiddlewareChain:
    try:
        drift_threshold = int(os.environ.get("SAGA_DRIFT_THRESHOLD", "3"))
    except ValueError:
        drift_threshold = 3
    return MiddlewareChain(
        [
            LoggingMiddleware(),
            TimingMiddleware(),
            SafetyBridgeMiddleware(guard, drift_threshold=drift_threshold),
        ]
    )


def _build_pipeline_context(
    task_id: str, run_id: str, task: dict[str, Any]
) -> PipelineContext:
    raw = RawInput(
        input_type=task.get("input_type", "text"),
        content=task.get("content", ""),
        title_hint=task.get("title_hint"),
        source_url=task.get("source_url"),
    )
    return PipelineContext(task_id=task_id, run_id=run_id, raw=raw)


def _fallback_pipeline_context(run_id: str) -> PipelineContext:
    raw = RawInput(input_type="text", content="")
    return PipelineContext(task_id="", run_id=run_id, raw=raw)
