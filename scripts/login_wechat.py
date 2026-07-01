"""First-time WeChat Official Account login helper.

What it does:
  Opens a real Chromium window via Playwright, navigates to the WeChat
  Official Account login page, and waits for you to scan the QR code with
  your phone. The session is persisted to a user-data directory so future
  publish runs can reuse it without re-logging-in.

Usage:
  PYTHONPATH=services/agent_service/src \
    python scripts/login_wechat.py [--user-data-dir DIR] [--timeout 600]

After it completes:
  Run the agent service with:
    SAGA_PUBLISHING_RUNTIME=playwright \
      SAGA_PLAYWRIGHT_USER_DATA=<same dir> \
      uvicorn agent_service.app:create_app --factory

Notes:
  - Default user-data-dir is ~/.saga/playwright-user-data (also the runtime
    default), keep it consistent between this script and the running service.
  - We never auto-confirm the final publish button. This script only
    establishes a session.
  - When WeChat invalidates the session, just re-run this script.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path


_LOGIN_URL = "https://mp.weixin.qq.com/"
_LOGGED_IN_INDICATOR_TEXTS = [
    "新的创作",
    "写文章",
    "草稿箱",
    "图文消息",
    "已发表",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--user-data-dir",
        default=str(Path.home() / ".saga" / "playwright-user-data"),
        help="Directory where the Chromium profile (including cookies) is persisted.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=600,
        help="Seconds to wait for QR-code scan to complete (default 600).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run headless (only useful if a valid session already exists).",
    )
    args = parser.parse_args()

    user_data_dir = Path(args.user_data_dir).expanduser()
    user_data_dir.mkdir(parents=True, exist_ok=True)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "Playwright is not installed. Install it first:\n"
            "  pip install playwright\n"
            "  playwright install chromium",
            file=sys.stderr,
        )
        return 2

    print(f"[saga] using user-data-dir: {user_data_dir}")
    print(f"[saga] opening {_LOGIN_URL} — please scan the QR code on your phone.")

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=args.headless,
            viewport={"width": 1280, "height": 900},
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(_LOGIN_URL, wait_until="domcontentloaded")

        deadline = time.time() + args.timeout
        logged_in = False
        while time.time() < deadline:
            if _is_logged_in(page):
                logged_in = True
                break
            time.sleep(2.0)

        if logged_in:
            print("[saga] login succeeded — session persisted.")
            print(
                "[saga] next step: start the service with\n"
                f"  SAGA_PUBLISHING_RUNTIME=playwright "
                f"SAGA_PLAYWRIGHT_USER_DATA={user_data_dir} \\\n"
                f"  .venv/bin/uvicorn agent_service.app:create_app --factory"
            )
            context.close()
            return 0

        print(
            "[saga] timed out waiting for login. Re-run this script and try again.",
            file=sys.stderr,
        )
        context.close()
        return 1


def _is_logged_in(page) -> bool:
    for indicator in _LOGGED_IN_INDICATOR_TEXTS:
        try:
            if page.is_visible(f"text={indicator}"):
                return True
        except Exception:
            continue
    return False


if __name__ == "__main__":
    raise SystemExit(main())
