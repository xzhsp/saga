from agent_service.models.content_package import BodyBlock
from agent_service.publishing_runtime.runtime import PublishingRuntime


def test_publishing_runtime_open_editor_changes_observation_state():
    runtime = PublishingRuntime()

    result = runtime.open_wechat_editor()

    assert result["action"] == "open_wechat_editor"
    assert result["status"] == "ok"
    assert runtime.capture_observation()["page_state"] == "editor_opened"


def test_publishing_runtime_capture_observation_before_open_is_unknown():
    runtime = PublishingRuntime()

    observation = runtime.capture_observation()

    assert observation["page_state"] == "unknown"
    assert observation["page_url"] is None


def test_publishing_runtime_fill_title_requires_editor():
    runtime = PublishingRuntime()

    result = runtime.fill_title("A title")

    assert result["status"] == "needs_editor"


def test_publishing_runtime_fill_summary_records_value():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()

    result = runtime.fill_summary("Hello world")

    assert result["status"] == "ok"
    assert runtime.state["summary"] == "Hello world"


def test_publishing_runtime_fill_body_blocks_records_blocks_and_image_refs():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()
    uploaded = runtime.upload_image("/tmp/image.png")
    runtime.insert_image(uploaded["uploaded_image"], position_ref="after_intro")

    blocks = [
        BodyBlock(type="heading", text="Section"),
        BodyBlock(type="paragraph", text="Body text"),
        BodyBlock(type="image", image_ref=uploaded["uploaded_image"]["asset_id"]),
    ]
    result = runtime.fill_body_blocks(blocks)

    assert result["status"] == "ok"
    assert len(runtime.state["body_blocks"]) == 3
    assert runtime.state["body_blocks"][2]["type"] == "image"


def test_publishing_runtime_upload_image_returns_uploaded_image():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()

    result = runtime.upload_image("/tmp/a.png")

    assert result["status"] == "ok"
    assert result["uploaded_image"]["path"] == "/tmp/a.png"
    assert result["uploaded_image"]["asset_id"].startswith("upl_")


def test_publishing_runtime_set_cover_records_cover():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()

    result = runtime.set_cover("/tmp/cover.png")

    assert result["status"] == "ok"
    assert runtime.state["cover_path"] == "/tmp/cover.png"


def test_publishing_runtime_save_draft_requires_title_and_body():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()

    result = runtime.save_draft()

    assert result["status"] == "incomplete_draft"
    assert "title" in result["missing"]


def test_publishing_runtime_save_draft_marks_draft_saved_when_complete():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()
    runtime.fill_title("A title")
    runtime.fill_summary("A summary")
    runtime.fill_body_blocks([BodyBlock(type="paragraph", text="Body text")])

    result = runtime.save_draft()

    assert result["status"] == "ok"
    observation = runtime.capture_observation()
    assert observation["page_state"] == "draft_saved"
    assert "A title" in observation["ocr_text"]


def test_publishing_runtime_records_action_history():
    runtime = PublishingRuntime()
    runtime.open_wechat_editor()
    runtime.fill_title("Hi")

    history = runtime.action_history()
    actions = [event["action"] for event in history]

    assert actions == ["open_wechat_editor", "fill_title"]
