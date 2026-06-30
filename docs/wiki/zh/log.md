# 项目 Wiki 日志

本日志是中文 wiki 的追加式时间线记录。

## [2026-06-29] init | 建立双语项目 wiki 基线

建立了项目 wiki 的基础结构，并将其定义为后续设计与实现的持久知识层。

更新页面：

- `docs/wiki/README.md`
- `docs/wiki/zh/index.md`
- `docs/wiki/zh/overview.md`
- `docs/wiki/zh/product-vision.md`
- `docs/wiki/zh/architecture.md`
- `docs/wiki/zh/system-components.md`
- `docs/wiki/zh/runtime-and-safety.md`
- `docs/wiki/zh/storage-model.md`
- `docs/wiki/zh/roadmap-mvp.md`
- `docs/wiki/zh/glossary.md`

意义：

- 将 Karpathy 风格的 LLM Wiki 模式具体化为项目级 schema
- 规定后续稳定设计结论必须写回 wiki
- 为常驻桌面 Agent 产品建立初始知识骨架

## [2026-06-29] design | 将 wiki 维护标准写入 wiki 本体

新增了 wiki 内部标准页，使后续使用者即使不先查看仓库根部 schema，也能在 wiki 内部直接看到统一规则。

更新页面：

- `docs/wiki/zh/wiki-standards.md`
- `docs/wiki/zh/index.md`

意义：

- 将 `AGENTS.md` 中的关键规则沉淀为可引用的 wiki 页面
- 把双语镜像、索引、日志与更新流程标准内嵌进 wiki

## [2026-06-29] decision | 将产品方向收敛为内容装配与微信公众号草稿发布

将项目基线从“通用办公类桌面 Agent”更新为“图文内容装配与微信公众号 Web 草稿发布 Agent”，并新增与内容流水线、统一内容包、媒体资产和发布安全相关的页面。

更新页面：

- `AGENTS.md`
- `docs/wiki/zh/index.md`
- `docs/wiki/zh/overview.md`
- `docs/wiki/zh/product-vision.md`
- `docs/wiki/zh/architecture.md`
- `docs/wiki/zh/roadmap-mvp.md`
- `docs/wiki/zh/content-pipeline.md`
- `docs/wiki/zh/content-package.md`
- `docs/wiki/zh/media-assets.md`
- `docs/wiki/zh/wechat-publishing-workflow.md`
- `docs/wiki/zh/publishing-safety.md`

意义：

- 把 MVP 明确收敛为单渠道、人工确认发布的稳定闭环
- 为后续设计和实现提供统一内容包与渠道适配的基础结构

## [2026-06-30] design | 补充实现模块、目录结构与接口清单

将当前产品架构进一步细化为可落地的工程蓝图，补充了实现模块分工、建议目录结构和关键接口清单。

更新页面：

- `docs/wiki/zh/implementation-modules.md`
- `docs/wiki/zh/repository-structure.md`
- `docs/wiki/zh/interface-contracts.md`
- `docs/wiki/zh/index.md`

意义：

- 将架构描述推进到实现准备阶段
- 为后续搭建代码骨架和定义 schema 提供直接依据
