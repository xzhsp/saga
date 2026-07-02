"""Built-in middlewares composed into the default pipeline chain.

See docs/wiki/{zh,en}/middleware.md and observation.md for the design.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from agent_service.content_pipeline.brain import Outline
from agent_service.content_pipeline.middleware import PipelineContext
from agent_service.safety.guard import SafetyGuard


logger = logging.getLogger(__name__)


class LoggingMiddleware:
    """Emits structured log lines for each pipeline event."""

    def before_pipeline(self, ctx: PipelineContext) -> None:
        logger.info(
            "pipeline_begin task=%s run=%s input_type=%s",
            ctx.task_id,
            ctx.run_id,
            ctx.raw.input_type,
        )

    def after_pipeline(self, ctx: PipelineContext) -> None:
        logger.info(
            "pipeline_end task=%s run=%s metrics=%s",
            ctx.task_id,
            ctx.run_id,
            ctx.metrics,
        )

    def before_action(self, ctx: PipelineContext, action: Any) -> None:
        logger.info("action_begin run=%s action=%s", ctx.run_id, action)

    def after_action(self, ctx: PipelineContext, action: Any, obs: Any) -> None:
        status = _verification_status(obs)
        logger.info(
            "action_end run=%s action=%s verification=%s", ctx.run_id, action, status
        )

    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None:
        logger.warning(
            "pipeline_error run=%s type=%s reason=%s",
            ctx.run_id,
            type(exc).__name__,
            exc,
        )


class TimingMiddleware:
    """Accumulates per-stage durations into `ctx.metrics`.

    All keys live under the `timing.` namespace so multiple middlewares
    can share `ctx.metrics` without stepping on each other.
    """

    _BRAIN_START = "_timing_brain_start"
    _ACTION_START = "_timing_action_start"

    def before_brain(self, ctx: PipelineContext) -> None:
        ctx.extras[self._BRAIN_START] = time.perf_counter()

    def after_brain(self, ctx: PipelineContext, outline: Outline | None) -> None:
        start = ctx.extras.pop(self._BRAIN_START, None)
        if start is None:
            return
        ctx.metrics["timing.brain_ms"] = (time.perf_counter() - start) * 1000.0

    def before_action(self, ctx: PipelineContext, action: Any) -> None:
        ctx.extras[self._ACTION_START] = (action, time.perf_counter())

    def after_action(self, ctx: PipelineContext, action: Any, obs: Any) -> None:
        record = ctx.extras.pop(self._ACTION_START, None)
        if record is None:
            return
        started_action, started_at = record
        key = f"timing.action.{started_action}_ms"
        ctx.metrics[key] = (time.perf_counter() - started_at) * 1000.0


class SafetyBridgeMiddleware:
    """Forwards pipeline events to SafetyGuard.

    Responsibility boundary — see docs/wiki/*/observation.md:
    - success        -> guard.record_success()
    - retryable      -> guard.record_failure(); increment retryable streak
    - hard failure   -> guard.record_failure()
    - N consecutive retryable_failure events -> guard.report_drift(...)
    - on_error       -> guard.record_failure() + guard.report_drift(...)

    Middleware never writes to storage and never raises to the pipeline;
    the next `guard.evaluate(action)` call decides how the drift/circuit
    breaker actually blocks progress.
    """

    def __init__(self, guard: SafetyGuard, drift_threshold: int = 3) -> None:
        self._guard = guard
        self._drift_threshold = drift_threshold
        self._retryable_streak = 0

    def after_action(self, ctx: PipelineContext, action: Any, obs: Any) -> None:
        status = _verification_status(obs)
        if status == "success":
            self._guard.record_success()
            self._retryable_streak = 0
            return
        self._guard.record_failure()
        if status == "retryable_failure":
            self._retryable_streak += 1
            if self._retryable_streak >= self._drift_threshold:
                self._guard.report_drift(
                    f"consecutive_retryable_failure>={self._drift_threshold}"
                )
                ctx.metrics["safety.drift_hits"] = (
                    ctx.metrics.get("safety.drift_hits", 0.0) + 1.0
                )
        else:
            self._retryable_streak = 0

    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None:
        self._guard.record_failure()
        self._guard.report_drift(f"pipeline_exception:{type(exc).__name__}")
        ctx.metrics["safety.drift_hits"] = (
            ctx.metrics.get("safety.drift_hits", 0.0) + 1.0
        )


def _verification_status(obs: Any) -> str | None:
    if obs is None:
        return None
    verification = None
    if isinstance(obs, dict):
        verification = obs.get("verification")
    else:
        verification = getattr(obs, "verification", None)
    if verification is None:
        return None
    if isinstance(verification, dict):
        return verification.get("status")
    return getattr(verification, "status", None)
