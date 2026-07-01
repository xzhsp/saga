from pathlib import Path

import pytest

from agent_service.models.content_package import BodyBlock
from agent_service.publishing_runtime.playwright_runtime import (
    PlaywrightPublishingRuntime,
)


class FakePage:
    def __init__(self, *, login_required: bool = False, save_succeeds: bool = True):
        self._url = ""
        self.login_required = login_required
        self.save_succeeds = save_succeeds
        self.calls: list[tuple[str, tuple, dict]] = []
        self.filled: dict[str, str] = {}
        self.uploaded_files: dict[str, str] = {}
        self.screenshots: list[str] = []
        self._save_clicked = False

    def goto(self, url, **kwargs):
        self._url = url
        self.calls.append(("goto", (url,), kwargs))

    def url(self):
        return self._url

    def content(self):
        return f'<a href="/cgi-bin/home?token=1234567890&lang=zh_CN"></a>'

    def fill(self, selector, value, **kwargs):
        self.filled[selector] = value
        self.calls.append(("fill", (selector, value), kwargs))

    def click(self, selector, **kwargs):
        self.calls.append(("click", (selector,), kwargs))
        if "js_submit" in selector or "保存为草稿" in selector:
            self._save_clicked = True

    def is_visible(self, selector, **kwargs):
        if "请重新登录" in selector:
            return self.login_required
        if "保存成功" in selector or "js_save_success" in selector or "已保存" in selector:
            return self._save_clicked and self.save_succeeds
        # The image-picker modal is considered live once at least one file
        # has been uploaded through the fake page; the first confirm
        # candidate wins so tests observe a clicked modal.
        if self.uploaded_files and (
            "weui-desktop-btn_primary" in selector or "js_dialog_confirm" in selector
        ):
            return True
        return False

    def inner_text(self, selector, **kwargs):
        return self.filled.get(selector, "")

    def screenshot(self, path, **kwargs):
        Path(path).write_bytes(b"")
        self.screenshots.append(path)

    def set_input_files(self, selector, files, **kwargs):
        self.uploaded_files[selector] = files
        self.calls.append(("set_input_files", (selector, files), kwargs))

    def eval_on_selector(self, selector, script, *args, **kwargs):
        self.calls.append(("eval_on_selector", (selector, script, args), kwargs))
        if args:
            self.filled[selector] = args[0]
        return None


def _runtime(tmp_path, **page_kwargs):
    page = FakePage(**page_kwargs)
    rt = PlaywrightPublishingRuntime(
        user_data_dir=tmp_path / "profile",
        page=page,
    )
    rt.set_run_context("run_test", tmp_path / "artifacts")
    rt.start()
    return rt, page


def test_open_editor_marks_observation_editor_opened(tmp_path):
    rt, page = _runtime(tmp_path)

    result = rt.open_wechat_editor()

    assert result["status"] == "ok"
    assert rt.capture_observation()["page_state"] == "editor_opened"
    assert "appmsg" in page.url()


def test_open_editor_returns_needs_human_login_when_login_indicator_visible(tmp_path):
    rt, _ = _runtime(tmp_path, login_required=True)

    result = rt.open_wechat_editor()

    assert result["status"] == "needs_human_login"


def test_fill_title_requires_editor(tmp_path):
    rt, _ = _runtime(tmp_path)

    result = rt.fill_title("hello")

    assert result["status"] == "needs_editor"


def test_full_minimal_draft_round_trip(tmp_path):
    rt, page = _runtime(tmp_path)
    rt.open_wechat_editor()
    rt.fill_title("Hi")
    rt.fill_summary("Summary text")
    rt.fill_body_blocks([BodyBlock(type="paragraph", text="Body")])

    result = rt.save_draft()

    assert result["status"] == "ok"
    assert rt.capture_observation()["page_state"] == "draft_saved"
    assert any("js_submit" in c[1][0] for c in page.calls if c[0] == "click")


def test_save_draft_incomplete_when_title_missing(tmp_path):
    rt, _ = _runtime(tmp_path)
    rt.open_wechat_editor()
    rt.fill_body_blocks([BodyBlock(type="paragraph", text="Body")])

    result = rt.save_draft()

    assert result["status"] == "incomplete_draft"
    assert "title" in result["missing"]


def test_save_draft_returns_retry_when_no_success_toast(tmp_path):
    rt, _ = _runtime(tmp_path, save_succeeds=False)
    rt.open_wechat_editor()
    rt.fill_title("Hi")
    rt.fill_body_blocks([BodyBlock(type="paragraph", text="Body")])

    result = rt.save_draft()

    assert result["status"] == "retry"


def test_upload_then_insert_image_paths_uploader(tmp_path):
    rt, page = _runtime(tmp_path)
    rt.open_wechat_editor()

    uploaded = rt.upload_image("/tmp/image.png")
    inserted = rt.insert_image(uploaded["uploaded_image"], position_ref="hero")

    assert uploaded["status"] == "ok"
    # The uploader now walks a candidate list, so record which selector won.
    assert uploaded["selector"] in page.uploaded_files
    assert inserted["status"] == "ok"
    assert page.uploaded_files


def test_capture_observation_writes_screenshot(tmp_path):
    rt, page = _runtime(tmp_path)
    rt.open_wechat_editor()

    observation = rt.capture_observation()

    assert observation["screenshot_path"] is not None
    assert Path(observation["screenshot_path"]).exists()


def test_stop_clears_injected_page(tmp_path):
    rt, _ = _runtime(tmp_path)

    rt.stop()

    with pytest.raises(RuntimeError):
        rt.open_wechat_editor()


def test_fill_body_blocks_reports_strategy_on_success(tmp_path):
    rt, _ = _runtime(tmp_path)
    rt.open_wechat_editor()

    result = rt.fill_body_blocks([BodyBlock(type="paragraph", text="Body")])

    assert result["status"] == "ok"
    # Strategy 1 always wins on FakePage because eval_on_selector writes
    # html into filled[selector] and inner_text reads it back.
    assert result["strategy"] == "execCommand_insertHTML"
    assert "execCommand_insertHTML" in result["strategies_tried"]


def test_fill_body_blocks_retry_when_no_strategy_lands(tmp_path):
    class MutePage(FakePage):
        def eval_on_selector(self, selector, script, *args, **kwargs):
            # simulate a WeChat build that swallows innerHTML writes
            self.calls.append(("eval_on_selector", (selector, script, args), kwargs))
            return None

        def fill(self, selector, value, **kwargs):
            self.calls.append(("fill", (selector, value), kwargs))
            # do NOT persist into self.filled — text never lands

    page = MutePage()
    rt = PlaywrightPublishingRuntime(
        user_data_dir=tmp_path / "profile",
        page=page,
    )
    rt.set_run_context("run_test", tmp_path / "artifacts")
    rt.start()
    rt.open_wechat_editor()

    result = rt.fill_body_blocks([BodyBlock(type="paragraph", text="Body")])

    assert result["status"] == "retry"
    assert result["strategies_tried"] == [
        "execCommand_insertHTML",
        "innerHTML_assign",
        "fill_plain_text",
    ]
