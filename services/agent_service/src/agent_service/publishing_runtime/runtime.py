import uuid
from pathlib import Path
from typing import Any, Iterable

from agent_service.models.content_package import BodyBlock


_WECHAT_EDITOR_URL = "https://mp.weixin.qq.com/cgi-bin/appmsg"


class PublishingRuntime:
    """In-process simulator for the WeChat publishing flow.

    MVP scope: keeps a deterministic state machine and records each action so
    higher layers can verify, observe, and replay execution. Real browser
    automation (Playwright/WebDriver) will plug into this same surface later.
    """

    def __init__(self) -> None:
        self.state: dict[str, Any] = {
            "editor_open": False,
            "title": None,
            "summary": None,
            "body_blocks": [],
            "uploaded_images": {},
            "inserted_images": [],
            "cover_path": None,
            "draft_saved": False,
        }
        self._history: list[dict[str, Any]] = []
        self._run_id: str | None = None
        self._artifact_dir: Path | None = None

    def start(self) -> None:
        return None

    def stop(self) -> None:
        return None

    def set_run_context(self, run_id: str, artifact_dir: Path | None = None) -> None:
        self._run_id = run_id
        self._artifact_dir = artifact_dir

    def open_wechat_editor(self) -> dict[str, Any]:
        self.state["editor_open"] = True
        return self._record(
            action="open_wechat_editor",
            status="ok",
        )

    def fill_title(self, title: str) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="fill_title", status="needs_editor")
        self.state["title"] = title
        return self._record(action="fill_title", status="ok", title=title)

    def fill_summary(self, summary: str) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="fill_summary", status="needs_editor")
        self.state["summary"] = summary
        return self._record(action="fill_summary", status="ok", summary=summary)

    def fill_body_blocks(self, blocks: Iterable[BodyBlock]) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="fill_body_blocks", status="needs_editor")
        serialized = [self._serialize_block(block) for block in blocks]
        self.state["body_blocks"] = serialized
        return self._record(
            action="fill_body_blocks",
            status="ok",
            block_count=len(serialized),
        )

    def upload_image(self, path: str) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="upload_image", status="needs_editor")
        uploaded = {
            "asset_id": f"upl_{uuid.uuid4().hex[:8]}",
            "path": path,
        }
        self.state["uploaded_images"][uploaded["asset_id"]] = uploaded
        return self._record(
            action="upload_image",
            status="ok",
            uploaded_image=uploaded,
        )

    def insert_image(
        self,
        uploaded_image: dict[str, Any],
        position_ref: str | None = None,
    ) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="insert_image", status="needs_editor")
        asset_id = uploaded_image.get("asset_id")
        if asset_id not in self.state["uploaded_images"]:
            return self._record(action="insert_image", status="unknown_image")
        self.state["inserted_images"].append(
            {"asset_id": asset_id, "position_ref": position_ref}
        )
        return self._record(
            action="insert_image",
            status="ok",
            asset_id=asset_id,
            position_ref=position_ref,
        )

    def set_cover(self, path: str) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="set_cover", status="needs_editor")
        self.state["cover_path"] = path
        return self._record(action="set_cover", status="ok", cover_path=path)

    def save_draft(self) -> dict[str, Any]:
        if not self.state["editor_open"]:
            return self._record(action="save_draft", status="needs_editor")
        missing = self._missing_required_fields()
        if missing:
            return self._record(
                action="save_draft",
                status="incomplete_draft",
                missing=missing,
            )
        self.state["draft_saved"] = True
        return self._record(action="save_draft", status="ok")

    def wait(self, seconds: float) -> dict[str, Any]:
        return self._record(action="wait", status="ok", seconds=seconds)

    def capture_observation(self) -> dict[str, Any]:
        return {
            "page_state": self._page_state(),
            "page_url": _WECHAT_EDITOR_URL if self.state["editor_open"] else None,
            "screenshot_path": None,
            "ocr_text": self._render_ocr_text(),
        }

    def action_history(self) -> list[dict[str, Any]]:
        return list(self._history)

    def _missing_required_fields(self) -> list[str]:
        missing: list[str] = []
        if not self.state["title"]:
            missing.append("title")
        if not self.state["body_blocks"]:
            missing.append("body_blocks")
        return missing

    def _page_state(self) -> str:
        if self.state["draft_saved"]:
            return "draft_saved"
        if self.state["editor_open"]:
            return "editor_opened"
        return "unknown"

    def _render_ocr_text(self) -> str:
        fragments: list[str] = []
        if self.state["title"]:
            fragments.append(self.state["title"])
        if self.state["summary"]:
            fragments.append(self.state["summary"])
        for block in self.state["body_blocks"]:
            text = block.get("text")
            if text:
                fragments.append(text)
        return "\n".join(fragments)

    @staticmethod
    def _serialize_block(block: BodyBlock | dict[str, Any]) -> dict[str, Any]:
        if isinstance(block, BodyBlock):
            return block.model_dump()
        return dict(block)

    def _record(self, *, action: str, status: str, **extra: Any) -> dict[str, Any]:
        event = {"action": action, "status": status, **extra}
        self._history.append(event)
        return event
