"""Pipeline middleware hook chain.

See docs/wiki/{zh,en}/middleware.md for the design contract.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Protocol, Sequence, runtime_checkable

from agent_service.content_pipeline.brain import Outline, RawInput


logger = logging.getLogger(__name__)


@dataclass
class PipelineContext:
    task_id: str
    run_id: str
    raw: RawInput
    metrics: dict[str, float] = field(default_factory=dict)
    extras: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Middleware(Protocol):
    def before_pipeline(self, ctx: PipelineContext) -> None: ...
    def after_pipeline(self, ctx: PipelineContext) -> None: ...
    def before_brain(self, ctx: PipelineContext) -> None: ...
    def after_brain(self, ctx: PipelineContext, outline: Outline) -> None: ...
    def before_action(self, ctx: PipelineContext, action: Any) -> None: ...
    def after_action(self, ctx: PipelineContext, action: Any, obs: Any) -> None: ...
    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None: ...


class MiddlewareChain:
    """Runs registered middlewares in onion order.

    - `before_*` hooks run in registration order.
    - `after_*` hooks run in reverse registration order.
    - `on_error` runs in registration order and each middleware is isolated:
      one middleware raising does not skip the others.
    - Any exception from `before_*` / `after_*` is swallowed and logged so a
      broken observability hook cannot poison the main pipeline.
    """

    def __init__(self, middlewares: Sequence[Any]) -> None:
        self._mws: list[Any] = list(middlewares)

    def before_pipeline(self, ctx: PipelineContext) -> None:
        self._forward(ctx, "before_pipeline")

    def after_pipeline(self, ctx: PipelineContext) -> None:
        self._reverse(ctx, "after_pipeline")

    def before_brain(self, ctx: PipelineContext) -> None:
        self._forward(ctx, "before_brain")

    def after_brain(self, ctx: PipelineContext, outline: Outline) -> None:
        for mw in reversed(self._mws):
            _safe_call(mw, "after_brain", ctx, outline)

    def before_action(self, ctx: PipelineContext, action: Any) -> None:
        for mw in self._mws:
            _safe_call(mw, "before_action", ctx, action)

    def after_action(self, ctx: PipelineContext, action: Any, obs: Any) -> None:
        for mw in reversed(self._mws):
            _safe_call(mw, "after_action", ctx, action, obs)

    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None:
        for mw in self._mws:
            hook = getattr(mw, "on_error", None)
            if hook is None:
                continue
            try:
                hook(ctx, exc)
            except Exception as inner:  # noqa: BLE001 - each middleware is isolated
                logger.warning(
                    "middleware_on_error_failed mw=%s inner=%s",
                    type(mw).__name__,
                    inner,
                )

    def _forward(self, ctx: PipelineContext, name: str) -> None:
        for mw in self._mws:
            _safe_call(mw, name, ctx)

    def _reverse(self, ctx: PipelineContext, name: str) -> None:
        for mw in reversed(self._mws):
            _safe_call(mw, name, ctx)


def _safe_call(mw: Any, name: str, *args: Any) -> None:
    hook = getattr(mw, name, None)
    if hook is None:
        return
    try:
        hook(*args)
    except Exception as exc:  # noqa: BLE001 - observability must not poison main path
        logger.warning(
            "middleware_hook_failed mw=%s hook=%s reason=%s",
            type(mw).__name__,
            name,
            exc,
        )
