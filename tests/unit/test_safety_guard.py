from agent_service.safety.guard import SafetyGuard


def test_safety_guard_allows_open_wechat_editor():
    guard = SafetyGuard()

    decision = guard.evaluate("open_wechat_editor")

    assert decision["action"] == "open_wechat_editor"
    assert decision["decision"] == "allow"


def test_safety_guard_requires_confirmation_for_final_publish():
    guard = SafetyGuard()

    decision = guard.evaluate("final_publish")

    assert decision["action"] == "final_publish"
    assert decision["decision"] == "needs_human_confirmation"


def test_safety_guard_blocks_actions_outside_whitelist():
    guard = SafetyGuard()

    decision = guard.evaluate("run_shell")

    assert decision["decision"] == "block"
    assert decision["reason"] == "not_in_whitelist"


def test_safety_guard_blocks_after_consecutive_failures():
    guard = SafetyGuard(consecutive_failure_limit=2)

    guard.record_failure()
    guard.record_failure()

    decision = guard.evaluate("fill_title")

    assert decision["decision"] == "block"
    assert decision["reason"] == "circuit_breaker"


def test_safety_guard_reset_failure_counter_on_success():
    guard = SafetyGuard(consecutive_failure_limit=2)

    guard.record_failure()
    guard.record_success()
    guard.record_failure()

    decision = guard.evaluate("fill_title")

    assert decision["decision"] == "allow"


def test_safety_guard_pause_after_drift_signal():
    guard = SafetyGuard()

    guard.report_drift("editor_dom_changed")

    decision = guard.evaluate("fill_title")

    assert decision["decision"] == "pause"
    assert decision["reason"] == "drift_detected"
