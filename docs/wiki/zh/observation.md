# Observation

## Purpose

Observation 页面统一说明本项目的三个观测点及其分工，避免 Phase 2 落实 middleware 时出现术语漂移。

三层观测互不重叠：

- `steps` 表 —— 结构化「计划 / 执行」证据，仅记录每个步骤 **是否发生 / 输入 / 输出**。
- `verifier` —— 语义化「效果」证据，判定每个步骤 **是否达成期望页面状态**。
- `middleware` —— 横切「时序 / 上下文」证据，负责 **时长、汇报、埋点转发**。

三者的关系是：`middleware` 观测 → `steps` 落库 → `verifier` 结论进 `verifications`。它们的边界不能相互侵占，否则会重复记录、结论互相打架。

## Current Decision

### `steps`：计划 + 执行 = 事实

- 主键 `step_id`，同 run 内 `step_order` 单调递增
- 一次执行对应一条 `action_events` + 一条 `observations`（如果有 before/after 就两条）
- 只落「发生了什么、传入了什么、返回了什么状态字符串」，不做判定
- 由 `api/tasks.py:_execute_pipeline` 负责写入，middleware 不写

### `verifier`：动作层面的语义判定

- 4 个可能状态：`success / retryable_failure / hard_failure / needs_human_confirmation`
- 每一步动作结束后立刻调用，把结果落到 `verifications` 表
- 只看「本次 action 的 after 状态 vs 期望 page_state」，不看跨步骤趋势
- 对应表：见 [storage-model.md](./storage-model.md)

### `middleware`：跨步骤 + 横切

- 由 `MiddlewareChain` 驱动，钩子见 [middleware.md](./middleware.md)
- 三个初始 middleware 的分工：
  - `LoggingMiddleware`：结构化日志，落 stdout，不落库
  - `TimingMiddleware`：把每个阶段的耗时累加到 `ctx.metrics`，`after_pipeline` 时批量写入 `steps.metadata`（或独立 `metrics` 列，Phase 2 决定）
  - `SafetyBridgeMiddleware`：负责把 pipeline 事件转发到 `SafetyGuard`
    - `after_action` 里 verifier 结论是 `success` → `guard.record_success()`
    - `after_action` 里 verifier 结论是 `retryable_failure` 或 `hard_failure` → `guard.record_failure()`
    - **连续 N 次 `retryable_failure`** 时 → `guard.report_drift(reason)`（N 由 `SAGA_DRIFT_THRESHOLD` 控制，默认 3）
    - `on_error` → `guard.record_failure()` 并 `guard.report_drift("pipeline_exception")`

### 责任边界（Phase 2 起跑线）

- middleware **不判断** verifier 结论是否合法，它只 **转发** 事件给 SafetyGuard。
- SafetyGuard **不写库**，它只维护「当前 drift / failure 计数」的内存状态。
- `_execute_pipeline` **不知道** SafetyGuard 状态改变了；每次动作前它照常 `guard.evaluate(action)`，如果结果不是 `allow` 就中断，写 `needs_human_confirmation` 或 `blocked` 状态到 `steps`。

## Rationale

- 分三层后，回放（Replay）任务变简单：`steps` 是最小可回放证据集，`verifications` 是「当时判定」，`ctx.metrics` 是「当时耗时」，`log.md` 是「后续人工审阅」。
- middleware 只做「事件转发 + 时长累加」，不做业务决策，Phase 2 才有把握把它挂进主链路而不担心引入回归。
- verifier 保留「本次动作层面」的单点视角；「连续失败 / drift」的跨步骤语义交给 SafetyGuard 通过 middleware 事件累积，代码就不会两处判断。

## Interfaces

`SafetyBridgeMiddleware`（Phase 2 落地）建议签名：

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

`after_action` 读取 `obs.verification.status` 决定 record_success / record_failure / report_drift。verifier 的结论从 `ExecutedAction`（Phase 2 起草的一个小 dataclass，把 action / result / verification 打包在一起）里取，`_execute_pipeline` 负责把这个包传给 `chain.after_action`。

## Risks

- middleware 里读到的 verifier 结论如果 Phase 2 迁移期间字段名变了，`after_action` 会静默失联 → 通过 `verifier.py` 的 `VerificationStatus` `Literal` 保持强类型；MiddlewareChain 里对 `getattr` 的部分保持严格键名。
- `report_drift` 会永久暂停后续动作，直到 `guard.clear_drift()` 被调用。目前没有恢复入口 → Phase 2 新增 `POST /tasks/{id}/resume`，同时把 `clear_drift` 挂到「人工确认继续」按钮。
- `TimingMiddleware` 累加的指标可能被 Phase 2 后续 middleware 无意覆盖 → 约定 `ctx.metrics` 只允许 middleware 追加自己命名空间的 key（`timing.brain_ms`、`safety.drift_hits`），避免顶层冲突。

## Open Questions

- 是否把 `ctx.metrics` 写进独立的 `run_metrics` 表？Phase 2 会决定。当前倾向合并进 `steps.metadata` 里，减少一次迁移。
- `SafetyBridgeMiddleware` 是否应该在 `report_drift` 时抛异常以立刻中断 `_execute_pipeline`？倾向不抛：让 `guard.evaluate` 在下一个动作前自然拦截，行为可预测。

## Next Updates

- Phase 2 落地 `SafetyBridgeMiddleware` + `TimingMiddleware` 时，把「metrics 落表」的最终决定回填到本页。
- 首次 drift 事件被真正观测到后，补一份「drift 到恢复」的示例时序图到本页。
