# 目录结构设计

本页定义建议的工程目录结构，用于指导项目初始化和模块落位。

## Purpose

把系统模块映射为可维护的仓库目录，避免实现阶段边写边散。

## 当前决定

MVP 建议采用单仓库结构，前端、后台、文档和本地数据 schema 分层组织。

## 建议目录

```text
repo-root/
├── AGENTS.md
├── docs/
│   └── wiki/
├── apps/
│   └── desktop/
│       ├── package.json
│       ├── src/
│       │   ├── main/
│       │   ├── preload/
│       │   └── renderer/
│       └── assets/
├── services/
│   └── agent_service/
│       ├── pyproject.toml
│       └── src/
│           └── agent_service/
│               ├── app.py
│               ├── config/
│               ├── api/
│               ├── session/
│               ├── orchestration/
│               ├── deerflow_adapter/
│               ├── content_pipeline/
│               ├── media_assets/
│               ├── publishing_runtime/
│               ├── observation/
│               ├── safety/
│               ├── storage/
│               └── models/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── scripts/
└── artifacts/
```

## 目录说明

### `apps/desktop/`

桌面应用代码：

- `main/` Electron 主进程
- `preload/` 桥接层
- `renderer/` 前端界面

### `services/agent_service/`

后台服务代码：

- `api/` 对外接口
- `session/` 任务状态机
- `orchestration/` 编排逻辑
- `deerflow_adapter/` DeerFlow 接入
- `content_pipeline/` 内容装配
- `media_assets/` 图片与封面
- `publishing_runtime/` 微信发布执行
- `observation/` 观测与校验
- `safety/` 安全治理
- `storage/` SQLite 与 artifact 持久化
- `models/` 数据模型和 schema

### `tests/`

测试分层：

- `unit/` 模块级测试
- `integration/` 跨模块链路测试
- `fixtures/` 示例文章、图片、页面快照

### `artifacts/`

运行期生成的本地文件，例如：

- 截图
- 封面图
- 抽取图片
- 调试输出

MVP 阶段应避免把运行期 artifact 与源码混放。

## 目录设计原则

- 前端和后台代码分离
- 领域模块按职责分目录，而不是按技术层堆叠
- 数据模型集中管理
- 测试与 fixture 显式分层
