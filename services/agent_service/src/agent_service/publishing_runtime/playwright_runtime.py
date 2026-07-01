from __future__ import annotations

import re
import time
import uuid
from pathlib import Path
from typing import Any, Iterable, Protocol

from agent_service.models.content_package import BodyBlock
from agent_service.publishing_runtime.selectors import (
    DEFAULT_SELECTORS,
    WeChatSelectors,
)


_TOKEN_RE = re.compile(r"[?&]token=(\d+)")


class _PageLike(Protocol):
    def goto(self, url: str, **kwargs: Any) -> Any: ...
    def fill(self, selector: str, value: str, **kwargs: Any) -> Any: ...
    def click(self, selector: str, **kwargs: Any) -> Any: ...
    def is_visible(self, selector: str, **kwargs: Any) -> bool: ...
    def inner_text(self, selector: str, **kwargs: Any) -> str: ...
    def screenshot(self, path: str, **kwargs: Any) -> Any: ...
    def set_input_files(self, selector: str, files: str, **kwargs: Any) -> Any: ...
    def eval_on_selector(self, selector: str, script: str, *args: Any, **kwargs: Any) -> Any: ...
    def url(self) -> str: ...  # type: ignore[override]


class PlaywrightPublishingRuntime:
    """Real WeChat editor automation built on top of Playwright.

    The runtime keeps the same surface as the in-process simulator so the
    publish loop in `api/tasks.py` can swap between them transparently.

    Key invariants:
    - never auto-confirms the final publish button
    - never logs cookies, only stores them in the user-data-dir
    - every step takes a screenshot into the run's artifact dir
    - missing login is reported as `needs_human_login` instead of being
      papered over by retries
    """

    def __init__(
        self,
        user_data_dir: Path,
        selectors: WeChatSelectors = DEFAULT_SELECTORS,
        headless: bool = False,
        page: _PageLike | None = None,
    ) -> None:
        self._user_data_dir = Path(user_data_dir)
        self._selectors = selectors
        self._headless = headless
        self._injected_page = page
        self._page: _PageLike | None = page
        self._playwright = None
        self._browser_context = None
        self._history: list[dict[str, Any]] = []
        self._run_id: str | None = None
        self._artifact_dir: Path | None = None
        self._uploaded_images: dict[str, dict[str, Any]] = {}
        self._screenshot_counter = 0
        self._draft_saved = False
        self._title: str | None = None
        self._summary: str | None = None
        self._body_blocks: list[dict[str, Any]] = []
        self._cover_path: str | None = None

    # lifecycle --------------------------------------------------------------

    def start(self) -> None:
        if self._injected_page is not None:
            self._page = self._injected_page
            return
        from playwright.sync_api import sync_playwright

        self._user_data_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = sync_playwright().start()
        self._browser_context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(self._user_data_dir),
            headless=self._headless,
            viewport={"width": 1280, "height": 900},
        )
        pages = self._browser_context.pages
        self._page = pages[0] if pages else self._browser_context.new_page()

    def stop(self) -> None:
        if self._injected_page is not None:
            self._page = None
            return
        if self._browser_context is not None:
            self._browser_context.close()
            self._browser_context = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None
        self._page = None

    def set_run_context(self, run_id: str, artifact_dir: Path | None = None) -> None:
        self._run_id = run_id
        self._artifact_dir = artifact_dir
        if artifact_dir is not None:
            artifact_dir.mkdir(parents=True, exist_ok=True)

    # actions ----------------------------------------------------------------

    def open_wechat_editor(self) -> dict[str, Any]:
        page = self._require_page()
        page.goto(self._selectors.home_url, wait_until="domcontentloaded")
        if self._is_login_required():
            return self._record(action="open_wechat_editor", status="needs_human_login")
        token = self._extract_token()
        if not token:
            return self._record(action="open_wechat_editor", status="needs_human_login")
        editor_url = self._selectors.editor_url_template.format(token=token)
        page.goto(editor_url, wait_until="domcontentloaded")
        return self._record(action="open_wechat_editor", status="ok", token=token)

    def fill_title(self, title: str) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="fill_title", status="needs_editor")
        page = self._require_page()
        overlay = self._selectors.title_editor_overlay
        try:
            page.click(overlay)
            page.fill(overlay, title)
        except Exception:
            page.fill(self._selectors.title_input_hidden, title)
        self._title = title
        return self._record(action="fill_title", status="ok", title=title)

    def fill_summary(self, summary: str) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="fill_summary", status="needs_editor")
        page = self._require_page()
        page.fill(self._selectors.summary_input, summary)
        self._summary = summary
        return self._record(action="fill_summary", status="ok", summary=summary)

    def fill_body_blocks(self, blocks: Iterable[BodyBlock]) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="fill_body_blocks", status="needs_editor")
        page = self._require_page()
        serialized = [self._serialize_block(block) for block in blocks]
        html = self._render_blocks_html(serialized)
        plain = self._blocks_plain_text(serialized)
        selector = self._selectors.body_editor_content

        strategies_tried: list[str] = []
        success_strategy: str | None = None

        # Strategy 1: ProseMirror-friendly path. Focus the editor, select all
        # existing content, then paste HTML through the browser's own paste
        # pipeline. This produces a real ProseMirror transaction so the
        # rendered output survives autosave and later edits, unlike direct
        # innerHTML clobbering.
        strategies_tried.append("execCommand_insertHTML")
        if hasattr(page, "eval_on_selector"):
            try:
                page.eval_on_selector(
                    selector,
                    """
                    (el, html) => {
                      el.focus();
                      const sel = window.getSelection();
                      const range = document.createRange();
                      range.selectNodeContents(el);
                      sel.removeAllRanges();
                      sel.addRange(range);
                      const ok = document.execCommand('insertHTML', false, html);
                      if (!ok) throw new Error('execCommand_returned_false');
                      el.dispatchEvent(new InputEvent('input', {bubbles: true}));
                    }
                    """,
                    html,
                )
                if self._body_has_text(page, selector):
                    success_strategy = "execCommand_insertHTML"
            except Exception:
                pass

        # Strategy 2: legacy innerHTML assignment + input event. Some builds
        # of the WeChat editor still accept a raw DOM swap.
        if not success_strategy and hasattr(page, "eval_on_selector"):
            strategies_tried.append("innerHTML_assign")
            try:
                page.eval_on_selector(
                    selector,
                    "(el, html) => {"
                    "  el.focus();"
                    "  el.innerHTML = html;"
                    "  el.dispatchEvent(new InputEvent('input', {bubbles: true}));"
                    "}",
                    html,
                )
                if self._body_has_text(page, selector):
                    success_strategy = "innerHTML_assign"
            except Exception:
                pass

        # Strategy 3: last resort — Playwright's `fill` on a plain-text
        # projection. This loses formatting but is better than a blank body.
        if not success_strategy:
            strategies_tried.append("fill_plain_text")
            try:
                page.fill(selector, plain)
                if self._body_has_text(page, selector):
                    success_strategy = "fill_plain_text"
            except Exception:
                pass

        self._body_blocks = serialized

        if success_strategy is None:
            return self._record(
                action="fill_body_blocks",
                status="retry",
                block_count=len(serialized),
                strategies_tried=strategies_tried,
            )
        return self._record(
            action="fill_body_blocks",
            status="ok",
            block_count=len(serialized),
            strategy=success_strategy,
            strategies_tried=strategies_tried,
        )

    def _body_has_text(self, page: _PageLike, selector: str) -> bool:
        """Return True if the body editor contains any non-whitespace text.

        Used as a post-injection guard so a silent "innerHTML did nothing"
        surfaces as a real retry instead of a false success.
        """
        try:
            text = page.inner_text(selector)
        except Exception:
            return False
        return bool(text and text.strip())

    def upload_image(self, path: str) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="upload_image", status="needs_editor")
        page = self._require_page()

        # Stage 1: open the image modal by clicking the toolbar button.
        # Fresh editor sessions do not expose the `<input type=file>` until
        # this modal is opened. Missing the button is not fatal — some
        # editor versions ship the input directly in the DOM — so we
        # swallow the error and try the file inputs anyway.
        try:
            page.click(self._selectors.image_toolbar_button)
        except Exception:
            pass

        # Stage 2: try each known file input in order. The first one that
        # accepts `set_input_files` wins.
        selectors_tried: list[str] = []
        matched_selector: str | None = None
        for candidate in self._selectors.image_uploader_candidates:
            selectors_tried.append(candidate)
            try:
                page.set_input_files(candidate, path)
                matched_selector = candidate
                break
            except Exception:
                continue

        if matched_selector is None:
            return self._record(
                action="upload_image",
                status="uploader_not_found",
                selectors_tried=selectors_tried,
                path=path,
            )

        uploaded = {
            "asset_id": f"upl_{uuid.uuid4().hex[:8]}",
            "path": path,
            "selector": matched_selector,
        }
        self._uploaded_images[uploaded["asset_id"]] = uploaded
        return self._record(
            action="upload_image",
            status="ok",
            uploaded_image=uploaded,
            selector=matched_selector,
        )

    def insert_image(
        self,
        uploaded_image: dict[str, Any],
        position_ref: str | None = None,
    ) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="insert_image", status="needs_editor")
        asset_id = uploaded_image.get("asset_id")
        if asset_id not in self._uploaded_images:
            return self._record(action="insert_image", status="unknown_image")

        page = self._require_page()
        confirm_result = self._confirm_image_modal(page)
        clicked = bool(confirm_result.get("clicked"))
        status = "ok" if clicked else "insert_pending"
        return self._record(
            action="insert_image",
            status=status,
            asset_id=asset_id,
            position_ref=position_ref,
            confirmed=clicked,
            confirm_selector=confirm_result.get("confirm_selector"),
            thumbnail_selector=confirm_result.get("thumbnail_selector"),
            confirm_tried=confirm_result.get("confirm_tried"),
        )

    def _confirm_image_modal(self, page: _PageLike) -> dict[str, Any]:
        """Best-effort selection + confirm on the image-picker modal.

        The personal-subscription editor renders an image-picker modal
        after upload. Two things must happen before the image lands in the
        article:

        1. A thumbnail must be selected. Some editor builds auto-select
           the freshly-uploaded item, others require an explicit click.
        2. The confirm button ("确定" / "下一步" / "插入") must be clicked;
           the exact class/text varies across editor versions.

        The method polls up to `image_modal_wait_seconds` for a visible
        thumbnail, clicks it (best-effort), then iterates through
        `image_modal_confirm_candidates` and clicks the first one that
        succeeds. Returns a diagnostic dict — `{"clicked": bool,
        "confirm_selector": str | None, "thumbnail_selector": str | None,
        "confirm_tried": list[str]}` — so the action event surfaces the
        winning selector or every attempted candidate on failure.
        """
        thumb_candidates = self._selectors.image_modal_thumbnail_candidates
        confirm_candidates = self._selectors.image_modal_confirm_candidates
        deadline = time.time() + self._selectors.image_modal_wait_seconds

        thumb_selector: str | None = None
        while time.time() < deadline:
            for candidate in thumb_candidates:
                try:
                    if page.is_visible(candidate):
                        thumb_selector = candidate
                        break
                except Exception:
                    continue
            if thumb_selector is not None:
                break
            # No thumbnail yet — the confirm button might already be live
            # on editor builds that auto-select. Bail out early if it is.
            for candidate in confirm_candidates:
                try:
                    if page.is_visible(candidate):
                        thumb_selector = None
                        deadline = time.time()
                        break
                except Exception:
                    continue
            time.sleep(0.3)

        if thumb_selector is not None:
            try:
                page.click(thumb_selector)
            except Exception:
                pass

        confirm_tried: list[str] = []
        for candidate in confirm_candidates:
            confirm_tried.append(candidate)
            try:
                if not page.is_visible(candidate):
                    continue
            except Exception:
                continue
            try:
                page.click(candidate)
                return {
                    "clicked": True,
                    "confirm_selector": candidate,
                    "thumbnail_selector": thumb_selector,
                    "confirm_tried": confirm_tried,
                }
            except Exception:
                continue

        return {
            "clicked": False,
            "confirm_selector": None,
            "thumbnail_selector": thumb_selector,
            "confirm_tried": confirm_tried,
        }

    def set_cover(self, path: str) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="set_cover", status="needs_editor")
        page = self._require_page()
        page.set_input_files(self._selectors.cover_uploader, path)
        self._cover_path = path
        return self._record(action="set_cover", status="ok", cover_path=path)

    def save_draft(self) -> dict[str, Any]:
        if not self._editor_open():
            return self._record(action="save_draft", status="needs_editor")
        missing = self._missing_required_fields()
        if missing:
            return self._record(
                action="save_draft",
                status="incomplete_draft",
                missing=missing,
            )
        page = self._require_page()
        page.click(self._selectors.save_draft_button)
        signal = self._wait_for_save_success(page)
        if signal is None:
            return self._record(action="save_draft", status="retry")
        self._draft_saved = True
        return self._record(action="save_draft", status="ok", success_signal=signal)

    def wait(self, seconds: float) -> dict[str, Any]:
        time.sleep(seconds)
        return self._record(action="wait", status="ok", seconds=seconds)

    # observation ------------------------------------------------------------

    def capture_observation(self) -> dict[str, Any]:
        page = self._page
        if page is None:
            return {
                "page_state": "unknown",
                "page_url": None,
                "screenshot_path": None,
                "ocr_text": "",
            }
        screenshot_path = self._take_screenshot(page)
        return {
            "page_state": self._page_state(),
            "page_url": _safe_url(page),
            "screenshot_path": screenshot_path,
            "ocr_text": self._render_ocr_text(),
        }

    def action_history(self) -> list[dict[str, Any]]:
        return list(self._history)

    # internals --------------------------------------------------------------

    def _require_page(self) -> _PageLike:
        if self._page is None:
            raise RuntimeError("playwright runtime is not started")
        return self._page

    def _editor_open(self) -> bool:
        page = self._page
        if page is None:
            return False
        url = _safe_url(page)
        return bool(url) and "mp.weixin.qq.com" in url and "appmsg" in url

    def _is_login_required(self) -> bool:
        page = self._page
        if page is None:
            return True
        return bool(page.is_visible(self._selectors.login_indicator))

    def _extract_token(self, timeout_s: float = 15.0) -> str | None:
        page = self._page
        if page is None:
            return None
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            url = _safe_url(page)
            match = _TOKEN_RE.search(url)
            if match:
                return match.group(1)
            try:
                content = page.content() if hasattr(page, "content") else ""
            except Exception:
                content = ""
            match = _TOKEN_RE.search(content or "")
            if match:
                return match.group(1)
            time.sleep(0.3)
        return None

    def _wait_for_save_success(self, page: _PageLike) -> str | None:
        """Poll several success signals after clicking the save-draft button.

        WeChat's editor renders the success toast on a short delay and the
        exact selector changes across account types. We accept any one of:
        - the classic toast id (`#js_save_success`)
        - a visible localized success text ("保存成功" / "已保存" / ...)
        - the URL gaining `appmsgid=` (server assigned a draft id, which is
          the most reliable signal on personal subscription accounts)

        Returns the name of the signal that fired, or None on timeout.
        """
        deadline = time.time() + self._selectors.save_draft_wait_seconds
        while time.time() < deadline:
            try:
                if page.is_visible(self._selectors.save_draft_success_toast):
                    return "toast"
            except Exception:
                pass
            try:
                if page.is_visible(self._selectors.save_draft_success_text):
                    return "text"
            except Exception:
                pass
            if self._selectors.save_draft_url_marker in _safe_url(page):
                return "url"
            time.sleep(0.3)
        return None

    def _missing_required_fields(self) -> list[str]:
        missing: list[str] = []
        if not self._title:
            missing.append("title")
        if not self._body_blocks:
            missing.append("body_blocks")
        return missing

    def _page_state(self) -> str:
        if self._draft_saved:
            return "draft_saved"
        if self._editor_open():
            return "editor_opened"
        return "unknown"

    def _render_ocr_text(self) -> str:
        fragments: list[str] = []
        if self._title:
            fragments.append(self._title)
        if self._summary:
            fragments.append(self._summary)
        for block in self._body_blocks:
            text = block.get("text")
            if text:
                fragments.append(text)
        return "\n".join(fragments)

    def _take_screenshot(self, page: _PageLike) -> str | None:
        if self._artifact_dir is None:
            return None
        self._screenshot_counter += 1
        filename = f"step_{self._screenshot_counter:03d}.png"
        screenshot_path = self._artifact_dir / filename
        try:
            page.screenshot(path=str(screenshot_path))
        except Exception:
            return None
        return str(screenshot_path)

    @staticmethod
    def _render_blocks_html(blocks: list[dict[str, Any]]) -> str:
        parts: list[str] = []
        for block in blocks:
            block_type = block.get("type")
            text = block.get("text") or ""
            if block_type == "heading":
                parts.append(f"<h2>{text}</h2>")
            elif block_type == "summary":
                parts.append(f"<blockquote>{text}</blockquote>")
            elif block_type == "image":
                ref = block.get("image_ref") or ""
                parts.append(f"<p data-image-ref='{ref}'></p>")
            else:
                parts.append(f"<p>{text}</p>")
        return "".join(parts)

    @staticmethod
    def _blocks_plain_text(blocks: list[dict[str, Any]]) -> str:
        return "\n".join(str(block.get("text") or "") for block in blocks)

    @staticmethod
    def _serialize_block(block: BodyBlock | dict[str, Any]) -> dict[str, Any]:
        if isinstance(block, BodyBlock):
            return block.model_dump()
        return dict(block)

    def _record(self, *, action: str, status: str, **extra: Any) -> dict[str, Any]:
        event = {"action": action, "status": status, **extra}
        self._history.append(event)
        return event


def _safe_url(page: _PageLike) -> str:
    url_attr = getattr(page, "url", None)
    if callable(url_attr):
        try:
            return url_attr()
        except Exception:
            return ""
    if isinstance(url_attr, str):
        return url_attr
    return ""
