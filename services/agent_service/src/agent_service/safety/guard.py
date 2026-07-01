_WHITELIST = frozenset(
    {
        "open_wechat_editor",
        "fill_title",
        "fill_summary",
        "fill_body_blocks",
        "upload_image",
        "insert_image",
        "set_cover",
        "save_draft",
        "wait",
    }
)


class SafetyGuard:
    """Lightweight policy engine for the publishing runtime.

    Encapsulates the MVP rules from the wiki: action whitelist, mandatory
    human confirmation for final publish, drift pause, and a consecutive
    failure circuit breaker.
    """

    def __init__(self, consecutive_failure_limit: int = 3) -> None:
        self._consecutive_failures = 0
        self._failure_limit = consecutive_failure_limit
        self._drift_reason: str | None = None

    def evaluate(self, action: str) -> dict:
        if self._drift_reason is not None:
            return {
                "action": action,
                "decision": "pause",
                "reason": "drift_detected",
                "detail": self._drift_reason,
            }
        if self._consecutive_failures >= self._failure_limit:
            return {
                "action": action,
                "decision": "block",
                "reason": "circuit_breaker",
            }
        if action == "final_publish":
            return {
                "action": action,
                "decision": "needs_human_confirmation",
                "reason": "final_publish_requires_human",
            }
        if action not in _WHITELIST:
            return {
                "action": action,
                "decision": "block",
                "reason": "not_in_whitelist",
            }
        return {
            "action": action,
            "decision": "allow",
        }

    def record_failure(self) -> None:
        self._consecutive_failures += 1

    def record_success(self) -> None:
        self._consecutive_failures = 0

    def report_drift(self, reason: str) -> None:
        self._drift_reason = reason

    def clear_drift(self) -> None:
        self._drift_reason = None
