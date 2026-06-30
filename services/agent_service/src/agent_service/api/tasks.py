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
