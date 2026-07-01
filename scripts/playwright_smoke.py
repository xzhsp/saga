"""Manual smoke entry for the Playwright publishing runtime.

Usage:

    PYTHONPATH=services/agent_service/src \\
        python scripts/playwright_smoke.py "标题" "摘要" "正文段一\\n\\n正文段二"

What it does:

1. spawns a real chromium with a persistent profile at `artifacts/playwright_profile/`
2. navigates to the WeChat editor
3. if not logged in, it pauses and asks you to finish login in the open window
4. when login is detected, it fills title/summary/body and saves a draft
5. always stops before clicking the real publish button

This script is intentionally not part of the test suite; it is a developer
tool for verifying that the runtime hits the real DOM.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from agent_service.models.content_package import BodyBlock
from agent_service.publishing_runtime.playwright_runtime import (
    PlaywrightPublishingRuntime,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Saga publishing runtime smoke test")
    parser.add_argument("title")
    parser.add_argument("summary")
    parser.add_argument("body", help="Use \\n\\n as paragraph separator")
    parser.add_argument(
        "--user-data-dir",
        default="artifacts/playwright_profile",
        help="Persistent chromium profile directory",
    )
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()

    artifact_dir = Path("artifacts/runs/smoke")
    runtime = PlaywrightPublishingRuntime(
        user_data_dir=Path(args.user_data_dir),
        headless=args.headless,
    )
    runtime.set_run_context("smoke", artifact_dir)
    runtime.start()
    try:
        result = runtime.open_wechat_editor()
        if result["status"] == "needs_human_login":
            print("[smoke] login required, please finish login in the opened window")
            for attempt in range(60):
                time.sleep(5)
                retry = runtime.open_wechat_editor()
                if retry["status"] == "ok":
                    print("[smoke] login detected, continuing")
                    break
            else:
                print("[smoke] login not detected after 5 minutes, aborting")
                return 1

        paragraphs = [p.strip() for p in args.body.split("\n\n") if p.strip()]
        blocks = [BodyBlock(type="paragraph", text=p) for p in paragraphs]

        for step in (
            lambda: runtime.fill_title(args.title),
            lambda: runtime.fill_summary(args.summary),
            lambda: runtime.fill_body_blocks(blocks),
            runtime.save_draft,
        ):
            outcome = step()
            print("[smoke]", outcome)
            if outcome["status"] != "ok":
                return 1
        print("[smoke] draft saved, stopping before publish button")
        return 0
    finally:
        runtime.stop()


if __name__ == "__main__":
    sys.exit(main())
