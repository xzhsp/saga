# Observation

## Purpose

This page unifies the three observation surfaces in the project and their responsibilities, so Phase 2 middleware work does not drift on terminology.

The three layers do not overlap:

- The `steps` table records structured "plan / execute" evidence — only whether a step happened, what its inputs were, and what status string came back.
- The `verifier` records semantic "outcome" evidence — whether the step reached its expected page state.
- Middleware records cross-cutting "timing / context" evidence — duration, reporting, telemetry forwarding.

The flow is: `middleware` observes → `steps` persists → `verifier` judgement lands in `verifications`. Their boundaries must not overlap, or we would double-record and get conflicting conclusions.

## Current Decision

### `steps`: plan + execution = facts

- Primary key `step_id`, monotonic `step_order` per run
- Each execution corresponds to one `action_events` row plus one `observations` row (or two if before/after are captured)
- Records only "what happened, what was passed in, what status string came back" — no judgement
- Written by `api/tasks.py:_execute_pipeline`; middleware does not write here

### `verifier`: per-action semantic judgement

- Four possible states: `success / retryable_failure / hard_failure / needs_human_confirmation`
- Called immediately after each action; result lands in the `verifications` table
- Only looks at "this action's after-state vs expected page_state"; no cross-step trends
- Reference table: see [storage-model.md](./storage-model.md)

### `middleware`: cross-step + cross-cutting

- Driven by `MiddlewareChain`; hooks are documented in [middleware.md](./middleware.md)
- Initial middleware responsibilities:
  - `LoggingMiddleware`: structured logs to stdout; does not persist
  - `TimingMiddleware`: accumulates per-stage duration in `ctx.metrics`; at `after_pipeline`, flushes into `steps.metadata` (or a dedicated `metrics` column — Phase 2 decides)
  - `SafetyBridgeMiddleware`: forwards pipeline events to `SafetyGuard`
    - `after_action` with verifier `success` → `guard.record_success()`
    - `after_action` with `retryable_failure` or `hard_failure` → `guard.record_failure()`
    - **N consecutive `retryable_failure` events** → `guard.report_drift(reason)` (N controlled by `SAGA_DRIFT_THRESHOLD`, default 3)
    - `on_error` → `guard.record_failure()` and `guard.report_drift("pipeline_exception")`

### Responsibility boundaries (Phase 2 starting line)

- Middleware does **not** judge whether verifier conclusions are valid; it only **forwards** events to SafetyGuard.
- SafetyGuard does **not** write to the database; it only maintains in-memory drift / failure counters.
- `_execute_pipeline` does **not** know SafetyGuard state changed; before each action it still calls `guard.evaluate(action)`, and if the result is not `allow` it interrupts and writes `needs_human_confirmation` or `blocked` to `steps`.

## Rationale

- Three layers make replay simple: `steps` is the minimal replayable evidence set, `verifications` captures "the judgement at that time", `ctx.metrics` captures "the timing at that time", and `log.md` captures "human review afterward".
- Middleware only forwards events and accumulates timing. It does not make business decisions, which is why Phase 2 can wire it into the main pipeline without regression risk.
- The verifier stays scoped to a single action. Cross-step semantics like "consecutive failures / drift" go through SafetyGuard via middleware events — a single decision path, no duplicated logic.

## Interfaces

Proposed signature for `SafetyBridgeMiddleware` (Phase 2):

```python
class SafetyBridgeMiddleware:
    def __init__(self, guard: SafetyGuard, drift_threshold: int = 3) -> None: ...
    def after_action(
        self,
        ctx: PipelineContext,
        action: PlannedAction,
        obs: ExecutedAction,
    ) -> None: ...
    def on_error(self, ctx: PipelineContext, exc: BaseException) -> None: ...
```

`after_action` reads `obs.verification.status` and decides record_success / record_failure / report_drift. The verifier result comes from `ExecutedAction` — a small dataclass introduced in Phase 2 that bundles action / result / verification. `_execute_pipeline` passes this bundle to `chain.after_action`.

## Risks

- If Phase 2 renames verifier fields mid-migration, `after_action` could silently disconnect. Mitigation: keep the `VerificationStatus` `Literal` in `verifier.py`; be strict about key names inside MiddlewareChain.
- `report_drift` pauses subsequent actions until `guard.clear_drift()` is called, and today there is no resume endpoint. Phase 2 will add `POST /tasks/{id}/resume` and wire `clear_drift` to the "confirm and continue" button in the console.
- Metrics accumulated by `TimingMiddleware` could be overwritten by a later middleware. Convention: each middleware appends only to its own namespaced key (`timing.brain_ms`, `safety.drift_hits`) to avoid top-level clashes.

## Open Questions

- Should `ctx.metrics` land in a dedicated `run_metrics` table? Phase 2 decides. Current preference: fold them into `steps.metadata` to save a migration.
- Should `SafetyBridgeMiddleware` raise on `report_drift` to interrupt `_execute_pipeline` immediately? Preference: no — let `guard.evaluate` naturally block the next action for predictable behaviour.

## Next Updates

- When Phase 2 lands `SafetyBridgeMiddleware` + `TimingMiddleware`, fold the final "metrics on which table" decision back into this page.
- Once a real drift event is observed, add a "drift to recovery" sequence example to this page.
