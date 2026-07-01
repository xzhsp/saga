from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse


router = APIRouter()


_UI_DIR = Path(__file__).parent / "static"


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def index() -> HTMLResponse:
    return HTMLResponse((_UI_DIR / "index.html").read_text(encoding="utf-8"))
