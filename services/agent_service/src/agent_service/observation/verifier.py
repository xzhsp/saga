from typing import Literal

from pydantic import BaseModel


VerificationStatus = Literal[
    "success",
    "retryable_failure",
    "hard_failure",
    "needs_human_confirmation",
]


class VerificationResult(BaseModel):
    status: VerificationStatus
    reason: str
    retryable: bool


_EXPECTED_PAGE_STATE = {
    "open_wechat_editor": "editor_opened",
    "fill_title": "editor_opened",
    "fill_summary": "editor_opened",
    "fill_body_blocks": "editor_opened",
    "upload_image": "editor_opened",
    "insert_image": "editor_opened",
    "set_cover": "editor_opened",
    "save_draft": "draft_saved",
}


class Verifier:
    """Decides whether a publishing step achieved its expected effect."""

    def verify(
        self,
        action_name: str,
        before: dict | None,
        after: dict,
        action_result: dict,
    ) -> VerificationResult:
        status = action_result.get("status")
        if status == "ok":
            expected_state = _EXPECTED_PAGE_STATE.get(action_name)
            if expected_state and after.get("page_state") != expected_state:
                return VerificationResult(
                    status="retryable_failure",
                    reason=f"expected_page_state={expected_state},got={after.get('page_state')}",
                    retryable=True,
                )
            return VerificationResult(
                status="success",
                reason="action_completed",
                retryable=False,
            )
        if status == "needs_editor":
            return VerificationResult(
                status="hard_failure",
                reason="editor_not_open",
                retryable=False,
            )
        if status == "incomplete_draft":
            return VerificationResult(
                status="needs_human_confirmation",
                reason=f"missing_fields={action_result.get('missing')}",
                retryable=False,
            )
        if status == "unknown_image":
            return VerificationResult(
                status="hard_failure",
                reason="image_not_uploaded",
                retryable=False,
            )
        if status == "uploader_not_found":
            return VerificationResult(
                status="retryable_failure",
                reason="image_uploader_selector_missing",
                retryable=True,
            )
        if status == "insert_pending":
            return VerificationResult(
                status="retryable_failure",
                reason="image_modal_confirm_not_clicked",
                retryable=True,
            )
        return VerificationResult(
            status="retryable_failure",
            reason=f"unexpected_status={status}",
            retryable=True,
        )
