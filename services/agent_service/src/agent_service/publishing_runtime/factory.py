from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

from agent_service.publishing_runtime.playwright_runtime import (
    PlaywrightPublishingRuntime,
)
from agent_service.publishing_runtime.runtime import PublishingRuntime


RuntimeFactory = Callable[[], "PublishingRuntimeProtocol"]


def build_default_factory(
    runtime_kind: str | None = None,
    user_data_dir: Path | None = None,
    headless: bool | None = None,
) -> RuntimeFactory:
    """Return a factory that creates a publishing runtime instance.

    Selection precedence:
    1. explicit `runtime_kind` argument
    2. `SAGA_PUBLISHING_RUNTIME` env var (`simulator` | `playwright`)
    3. default `simulator`
    """

    kind = (runtime_kind or os.environ.get("SAGA_PUBLISHING_RUNTIME", "simulator")).lower()
    if kind == "playwright":
        env_dir = os.environ.get("SAGA_PLAYWRIGHT_USER_DATA")
        if user_data_dir is not None:
            resolved_dir = Path(user_data_dir).expanduser()
        elif env_dir:
            resolved_dir = Path(env_dir).expanduser()
        else:
            resolved_dir = Path.home() / ".saga" / "playwright-user-data"
        resolved_headless = (
            headless
            if headless is not None
            else os.environ.get("SAGA_PLAYWRIGHT_HEADLESS", "0") == "1"
        )

        def _make_playwright() -> PlaywrightPublishingRuntime:
            return PlaywrightPublishingRuntime(
                user_data_dir=resolved_dir,
                headless=resolved_headless,
            )

        return _make_playwright

    def _make_simulator() -> PublishingRuntime:
        return PublishingRuntime()

    return _make_simulator


PublishingRuntimeProtocol = PublishingRuntime
