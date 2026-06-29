# 系统组件

本页细化系统各组件的职责边界。

## Purpose

让后续实现保持清晰分工，避免单个服务或单个模块同时承担内容装配、发布执行和安全治理的全部责任。

## 组件列表

### Desktop App

输入：

- 用户内容输入任务
- Agent Service 推送的状态和事件

输出：

- 任务提交
- 用户确认发布、暂停、恢复、停止等控制事件

### Session Manager

属于 `Agent Service` 内部的核心子模块。负责：

- 任务生命周期
- 内容装配与发布步骤推进
- 状态持久化
- 与 UI 的事件同步

### Planner

负责把用户输入转成有限内容装配与发布计划。

要求：

- 不输出无限制长期计划
- 计划要可观测、可校验、可暂停

### Action Selector

负责在单个步骤内根据 observation 选择下一内容动作或发布动作。

要求：

- 输出必须匹配内部动作 schema
- 不得直接输出原始脚本或 shell

### Content Assembler

负责：

- 标题生成与改写
- 摘要生成
- 正文结构化
- 草稿包组装

要求：

- 结果必须进入统一内容包
- 不直接耦合具体渠道页面字段

### Verifier

负责根据执行前后 observation 判断该步是否达成预期。

要求：

- 结论至少包括：`success`、`retryable_failure`、`hard_failure`、`needs_human_confirmation`

### Observation Engine

负责：

- Web 页面截图与关键区域截图
- OCR
- 页面结构变化检测
- 提供编辑器目标区域候选

### Publishing Executor

负责执行受控发布动作：

- `open_wechat_editor`
- `fill_title`
- `fill_summary`
- `fill_body_blocks`
- `upload_image`
- `insert_image`
- `set_cover`
- `save_draft`
- `wait`

### Safety Policy Engine

负责根据发布动作类型、上下文和风险规则决定：

- 直接执行
- 请求用户确认
- 暂停任务
- 阻止执行

## 拆分原则

- 能被独立测试的能力应做成独立模块
- 能被替换的能力应通过稳定接口隔离
- 不在 MVP 阶段过早拆成分布式多服务
