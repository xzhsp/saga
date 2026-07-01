from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ValidationError

from agent_service.content_pipeline.assembler import build_content_package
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
    final_run_status = "completed"
    final_task_status = "publish_requested"

    try:
        for step_order, (action_name, executor, details) in enumerate(pipeline, start=1):
            decision = guard.evaluate(action_name)
            if decision["decision"] != "allow":
                repo.update_run_status(run["run_id"], "blocked")
                final_run_status = "blocked"
                final_task_status = "blocked"
                break

            before_observation = runtime.capture_observation()
            step = repo.create_step(run["run_id"], action_name, step_order)
            result = executor()
            after_observation = runtime.capture_observation()

            repo.create_action_event(
                run_id=run["run_id"],
                step_id=step["step_id"],
                action_name=action_name,
                status=result["status"],
                details=details,
            )
            repo.create_observation(
                run_id=run["run_id"],
                step_id=step["step_id"],
                **after_observation,
            )
            verification = verifier.verify(
                action_name=action_name,
                before=before_observation,
                after=after_observation,
                action_result=result,
            )
            repo.create_verification(
                run_id=run["run_id"],
                step_id=step["step_id"],
                status=verification.status,
                reason=verification.reason,
                retryable=verification.retryable,
            )

            if verification.status == "success":
                repo.update_step_status(step["step_id"], "completed")
                guard.record_success()
                continue

            repo.update_step_status(step["step_id"], verification.status)
            guard.record_failure()
            final_run_status = _run_status_from_verification(verification.status)
            final_task_status = _task_status_from_verification(verification.status)
            break
    finally:
        runtime.stop()

    repo.update_run_status(run["run_id"], final_run_status)
    repo.update_task_status(task_id, final_task_status)

    steps = repo.list_steps(run["run_id"])
    action_events = repo.list_action_events(run["run_id"])
    observations = repo.list_observations(run["run_id"])
    verifications = repo.list_verifications(run["run_id"])
    run_record = repo.get_task_run(run["run_id"])
    return {
        "task_id": task_id,
        "run_id": run["run_id"],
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
