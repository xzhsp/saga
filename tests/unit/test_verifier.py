from agent_service.observation.verifier import Verifier


def test_verifier_success_when_action_ok_and_state_matches():
    verifier = Verifier()

    result = verifier.verify(
        action_name="open_wechat_editor",
        before={"page_state": "unknown"},
        after={"page_state": "editor_opened"},
        action_result={"status": "ok"},
    )

    assert result.status == "success"
    assert result.retryable is False


def test_verifier_retryable_when_page_state_mismatched():
    verifier = Verifier()

    result = verifier.verify(
        action_name="save_draft",
        before={"page_state": "editor_opened"},
        after={"page_state": "editor_opened"},
        action_result={"status": "ok"},
    )

    assert result.status == "retryable_failure"
    assert result.retryable is True


def test_verifier_hard_failure_when_editor_missing():
    verifier = Verifier()

    result = verifier.verify(
        action_name="fill_title",
        before=None,
        after={"page_state": "unknown"},
        action_result={"status": "needs_editor"},
    )

    assert result.status == "hard_failure"


def test_verifier_needs_human_confirmation_on_incomplete_draft():
    verifier = Verifier()

    result = verifier.verify(
        action_name="save_draft",
        before={"page_state": "editor_opened"},
        after={"page_state": "editor_opened"},
        action_result={"status": "incomplete_draft", "missing": ["title"]},
    )

    assert result.status == "needs_human_confirmation"
    assert "title" in result.reason
