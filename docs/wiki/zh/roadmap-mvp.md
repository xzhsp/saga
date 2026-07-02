# MVP 路线

本页定义 MVP 阶段的范围与推进顺序。

## Purpose

防止项目从一开始滑向“全平台全自动发布代理”。

## 当前决定

MVP 只服务于 `macOS` 上的微信公众号 Web 草稿发布任务，并优先建立单渠道稳定闭环。

## MVP 目标

用户能够：

- 输入文章、标题或链接
- 得到一份待发公众号草稿包
- 让系统自动打开公众号 Web 编辑页并填充内容
- 在失败或高风险时接管
- 在正式发布前人工确认
- 查看任务历史和执行证据

## 首批演示任务

- 输入一篇文章，生成公众号标题、摘要、正文与配图建议
- 从文章链接中抽取可用图片并组装成待发草稿
- 基于模板生成封面图并落到公众号 Web 编辑页
- 自动保存公众号草稿并停在待人工确认状态

## MVP 不做事项

- Windows 支持
- 多平台同步发布
- 自动正式发布
- 全自动登录与风控绕过
- 无监督长时间自治

## 推荐推进顺序

1. 明确内容输入入口和任务状态流
2. 建立统一内容包模型
3. 建立图片与封面资产处理流程
4. 建立微信公众号 Web 发布动作 schema
5. 建立 observation 与 verification 闭环
6. 建立 SQLite + artifact 持久化
7. 接入 DeerFlow 作为内容编排层
8. 打通公众号草稿落地闭环

## 成功标准

MVP 成功不是“支持很多平台”，而是：

- 能稳定生成可用草稿包
- 能稳定落到公众号编辑页
- 有明确失败边界
- 有可追溯执行证据
- 能支持后续扩展到更多渠道

## 延后待办：DeerFlow 可借鉴抽象清单

DeerFlow 直接集成已放弃，harness 自研已落地。以下是从 DeerFlow 里抽出的其他抽象，等**当前主链路稳定、无明显 bug** 后再回来评估。此清单不是承诺，而是候选池。

优先级排序：

1. **Plan 一等对象**（★）：把 pipeline 从「硬编码步骤序列」升级成结构化 `PublishPlan { steps: [...] }`，供 UI/中间件消费。
2. **Streaming Event Bus**（★）：`EventBusMiddleware` + SSE endpoint，前端左侧实时显示当前步骤（贴合驻留桌面 agent 产品形态）。
3. **Prompt Template Registry**（★）：把 `SkillRegistry` 升级为「主模板 + skill 片段 + 变量注入」的 PromptRegistry，模板独立版本化。
4. **Plan Review Gate**（★）：在 `final_publish` 之外新增可选 `plan_review` 确认关，让用户在执行前看/改草稿。
5. **Checkpoint / Resume**（★）：新增 `checkpoints` 表，`retry_step` 从最近 checkpoint 恢复而不是从头重跑。
6. **Role 拆分**（◐）：把 Brain 拆成 Analyzer / Rewriter / Assembler，每个 role 独立模型/评估。Phase 3 及之后再评估。
7. **Reflection / Re-plan Node**（◐）：verifier 判 retryable_failure 时给 Brain 一次「看观测重写」的机会。等真实失败样本足够后再决策。
8. **Tool Binding per Role**（◐）：不同 role 绑定不同 tool 集合。依赖 role 拆分先落地。
9. RAG Provider 配置（✗）：本项目无检索需求。
10. MCP 外部工具接入（✗）：tool 集合固定，暂无必要。

触发回顾条件：

- 当前 pipeline 在真实微信 Web 场景里稳定运行 ≥ 1 周无高频回归
- 用户交互出现「看不到进度」「无法在执行前干预」等明确诉求
- 或有 3+ 起因缺失 checkpoint 造成的重复劳动
