# Middleware

## Purpose

Middleware 是本项目从 Helixent、Claude Code 等开源 Agent 框架借鉴的第二项能力：把「任务生命周期上的横切逻辑」（日志埋点、耗时统计、审计、扰动注入、软限流……）从 `_execute_pipeline` 主链路里拆出来，做成一条可插拔的钩子链，按需组合。

对本项目来说，Middleware 是 **一条同步的钩子链**，围绕内容装配和发布运行时展开：

- 让 SafetyGuard 的 drift / consecutive failure 汇报有统一的入口
- 让所有 Brain 调用、Runtime 动作都能被观测（时长、成功率、异常类别）
- 未来接入 langfuse / OpenTelemetry / 本地审计文件时只加一个 middleware，不动主链路

Middleware 不是并发框架，不做重试或熔断的决策；它只是「让每个阶段的前后有地方挂东西」。真正的策略仍在 SafetyGuard、Verifier、Repository 层。

## Current Decision

- Middleware 以纯 Python `Protocol` 定义，5 个可选钩子：
  - `before_pipeline(ctx)` / `after_pipeline(ctx)`
  - `before_brain(ctx)` / `after_brain(ctx, outline)`
  - `before_action(ctx, action)` / `after_action(ctx, action, observation)`
  - `on_error(ctx, exc)`
- 每个钩子都是同步方法，默认实现是 no-op；具体的 middleware 只重写关心的方法。
- 一条 `MiddlewareChain` 按注册顺序调用所有 middleware。`before_*` 顺序执行，`after_*` 反向执行（洋葱模型），`on_error` 顺序执行、异常互相隔离，一个抛错不影响其他。
- 主链路 `_execute_pipeline` 在 Phase 2 会替换成：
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
- 初始注册的 middleware：
  - `LoggingMiddleware`：写结构化日志
  - `TimingMiddleware`：往 `ctx.metrics` 里塞每个阶段的耗时
  - `SafetyBridgeMiddleware`：把 pipeline 事件转发到 `SafetyGuard.report_drift` / `record_failure`
- 未注册任何 middleware 时，行为等同于当前 pipeline，不影响回归。

## Rationale

- 主链路只保留业务语义（analyze → assemble → run action → verify），观测和安全钩子外置。
- 每个 middleware 单独可测；不用启动整个 pipeline 也能验证「超过 N 秒会触发 warning」这类断言。
- 与 Helixent 的 `beforeAgentStep / afterToolUse` 心智一致，未来对齐社区经验成本低。
- 全部是同步 Python，不引入 async 框架，不改数据库层。

## Interfaces

```python
@dataclass
class PipelineContext:
    task_id: str
    run_id: str
    raw: RawInput
    metrics: dict[str, float]  # 供 middleware 累加
    extras: dict[str, Any]     # 供 middleware 之间传参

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

- 钩子里抛异常会污染主链路 → 除 `on_error` 外，其他钩子的异常被捕获后写 warning，不向上冒泡。
- 钩子顺序可能被无意打乱 → 注册顺序是构造函数参数的顺序，测试里断言执行序列。
- 观测数据落到 `ctx.metrics` 后没人消费 → Phase 2 会把 `after_pipeline` 里的指标一并落到 `steps` 表的 metadata。

## Open Questions

- 是否需要 async middleware？目前 pipeline 全同步，暂不需要。
- Middleware 是否要暴露给外部插件？MVP 阶段仅内部使用，不做插件协议。

## Next Updates

- Phase 2 把 `_execute_pipeline` 改造成通过 `MiddlewareChain` 调度。
- 后续把 `SafetyGuard.report_drift` 通过 `SafetyBridgeMiddleware` 真正接入。
- 补一份 `docs/wiki/*/observation.md`，把 middleware / verifier / step 记录一起说清楚。
