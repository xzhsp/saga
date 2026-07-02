# Middleware

## Purpose

Middleware is the second capability we borrow from open-source agent frameworks (Helixent, Claude Code): pull cross-cutting concerns (logging, timing, auditing, drift reporting, soft rate limits, ...) out of the main `_execute_pipeline` path and expose them as a pluggable hook chain that can be composed on demand.

For this project, Middleware is a **synchronous hook chain** that wraps the content assembly and publishing runtime:

- gives SafetyGuard's drift / consecutive-failure reporting a single ingress
- makes every brain call and every runtime action observable (duration, success rate, error class)
- makes future integration of langfuse / OpenTelemetry / local audit files a matter of adding one middleware, not touching the main path

Middleware is not a concurrency framework and does not decide retries or circuit breaks; it just gives every stage a place to hang hooks. The actual policies still live in SafetyGuard, Verifier, and Repository.

## Current Decision

- Middleware is defined as a pure-Python `Protocol` with 5 optional hook groups:
  - `before_pipeline(ctx)` / `after_pipeline(ctx)`
  - `before_brain(ctx)` / `after_brain(ctx, outline)`
  - `before_action(ctx, action)` / `after_action(ctx, action, observation)`
  - `on_error(ctx, exc)`
- Every hook is synchronous; the default implementation is a no-op. A concrete middleware only overrides the ones it cares about.
- A single `MiddlewareChain` invokes all registered middlewares. `before_*` hooks run in registration order; `after_*` hooks run in reverse order (onion model). `on_error` runs in order and exceptions are isolated per middleware — one failing hook does not affect the others.
- In Phase 2, `_execute_pipeline` becomes:
  ```python
  chain.before_pipeline(ctx)
  try:
      chain.before_brain(ctx)
      outline = brain.analyze(raw)
      chain.after_brain(ctx, outline)
      ...
  except Exception as exc:
      chain.on_error(ctx, exc)
      raise
  finally:
      chain.after_pipeline(ctx)
  ```
- Initially registered middlewares:
  - `LoggingMiddleware`: writes structured logs
  - `TimingMiddleware`: pushes per-stage duration into `ctx.metrics`
  - `SafetyBridgeMiddleware`: forwards pipeline events to `SafetyGuard.report_drift` / `record_failure`
- With no middleware registered, behaviour equals the current pipeline — no regression.

## Rationale

- The main path only carries business semantics (analyze → assemble → run action → verify); observability and safety hooks live outside.
- Each middleware is unit-testable in isolation without booting the full pipeline.
- Semantically aligned with Helixent's `beforeAgentStep / afterToolUse`, so future community patterns transfer cheaply.
- Pure synchronous Python — no async framework, no schema changes.

## Interfaces

```python
@dataclass
class PipelineContext:
    task_id: str
    run_id: str
    raw: RawInput
    metrics: dict[str, float]  # accumulated by middlewares
    extras: dict[str, Any]     # passed between middlewares

class Middleware(Protocol):
    def before_pipeline(self, ctx: PipelineContext) -> None: ...
    def after_pipeline(self, ctx: PipelineContext) -> None: ...
    def before_brain(self, ctx: PipelineContext) -> None: ...
    def after_brain(self, ctx: PipelineContext, outline: Outline) -> None: ...
    def before_action(self, ctx: PipelineContext, action: PlannedAction) -> None: ...
    def after_action(self, ctx: PipelineContext, action: PlannedAction, obs: Observation) -> None: ...
    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None: ...

class MiddlewareChain:
    def __init__(self, middlewares: Sequence[Middleware]) -> None: ...
    def before_pipeline(self, ctx: PipelineContext) -> None: ...
    def after_pipeline(self, ctx: PipelineContext) -> None: ...
    ...
```

## Risks

- An exception inside a hook could poison the main path. Except for `on_error`, hook exceptions are caught and logged as warnings, never re-raised.
- Hook order could get accidentally reshuffled. Registration order is the constructor argument order and is asserted in tests.
- Metrics captured in `ctx.metrics` might have no consumer. Phase 2 also drops these into the `steps` metadata column at `after_pipeline`.

## Open Questions

- Do we need async middleware? The pipeline is fully synchronous today, so not yet.
- Should middleware be exposed to external plugins? MVP keeps it internal.

## Next Updates

- Phase 2 refactors `_execute_pipeline` to be driven by `MiddlewareChain`.
- Wire `SafetyGuard.report_drift` in via `SafetyBridgeMiddleware`.
- Add `docs/wiki/*/observation.md` to describe middleware / verifier / step-record together.
