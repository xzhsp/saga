"""Open the WeChat new-article editor using the persisted session.

Flow:
  1. Reuse the user-data-dir created by scripts/login_wechat.py
  2. Navigate to the home page and extract the login token from the URL
  3. Navigate directly to the new-article editor URL
  4. Keep the window open for DOM inspection

Usage:
  PYTHONPATH=services/agent_service/src \
    .venv/bin/python scripts/open_wechat_editor.py \
    [--user-data-dir DIR]

Press Ctrl-C in the terminal or close the browser to exit.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode


_HOME_URL = "https://mp.weixin.qq.com/"
_EDITOR_PATH = "/cgi-bin/appmsg"
_TOKEN_RE = re.compile(r"[?&]token=(\d+)")


def _build_editor_url(token: str) -> str:
    params = {
        "t": "media/appmsg_edit_v2",
        "action": "edit",
        "isNew": "1",
        "type": "77",
        "createType": "0",
        "token": token,
        "lang": "zh_CN",
    }
    return f"https://mp.weixin.qq.com{_EDITOR_PATH}?{urlencode(params)}"


def _extract_token(page, timeout_s: float = 30.0) -> str | None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        match = _TOKEN_RE.search(page.url)
        if match:
            return match.group(1)
        try:
            html = page.content()
        except Exception:
            html = ""
        match = _TOKEN_RE.search(html)
        if match:
            return match.group(1)
        time.sleep(0.5)
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--user-data-dir",
        default=str(Path.home() / ".saga" / "playwright-user-data"),
    )
    args = parser.parse_args()

    user_data_dir = Path(args.user_data_dir).expanduser()
    if not user_data_dir.exists() or not any(user_data_dir.iterdir()):
        print(
            f"[saga] no session found at {user_data_dir}. "
            "Run scripts/login_wechat.py first.",
            file=sys.stderr,
        )
        return 2

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed.", file=sys.stderr)
        return 2

    print(f"[saga] reusing session at {user_data_dir}")
    print(f"[saga] opening {_HOME_URL} to extract login token")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=False,
            viewport={"width": 1440, "height": 900},
            args=["--auto-open-devtools-for-tabs"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(_HOME_URL, wait_until="domcontentloaded")

        token = _extract_token(page)
        if not token:
            print(
                "[saga] could not find token=... in URL or HTML. "
                "Make sure the session is still valid.",
                file=sys.stderr,
            )
            context.close()
            return 1

        editor_url = _build_editor_url(token)
        print(f"[saga] token={token}")
        print(f"[saga] opening editor: {editor_url}")
        page.goto(editor_url, wait_until="domcontentloaded")

        print("[saga] Devtools: Console → copy(document.documentElement.outerHTML)")
        print("[saga] Close the browser window when done.")

        try:
            page.wait_for_event("close", timeout=0)
        except KeyboardInterrupt:
            pass
        finally:
            context.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
