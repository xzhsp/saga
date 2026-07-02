# 项目 Wiki 索引

本索引是中文项目 wiki 的内容入口，用于帮助后续设计、实现和评审快速定位当前知识结构。

## 核心页面

- [overview.md](./overview.md)  
  项目总览，说明产品目标、当前范围和 wiki 的使用方式。

- [product-vision.md](./product-vision.md)  
  产品愿景与形态定义，说明为什么本项目是常驻桌面 Agent，而不是传统工作台或脚本集合。

- [architecture.md](./architecture.md)  
  高层架构与系统分层，定义 Desktop App、Agent Service、DeerFlow Adapter、Publishing Runtime、Safety Guard、Storage 的边界。

- [system-components.md](./system-components.md)  
  各子系统职责、接口边界和后续拆分原则。

- [runtime-and-safety.md](./runtime-and-safety.md)  
  桌面运行时、动作白名单、风险控制、人工接管和执行证据的基线规则。

- [storage-model.md](./storage-model.md)  
  数据存储设计，包含 SQLite 元数据层与本地 artifact 文件层的职责划分。

- [roadmap-mvp.md](./roadmap-mvp.md)  
  MVP 路线、阶段边界、首批能力和不做事项。

- [glossary.md](./glossary.md)  
  术语表，统一后续讨论中的核心名词。

- [wiki-standards.md](./wiki-standards.md)  
  wiki 生成与维护标准，定义双语镜像、索引、日志和后续更新流程。

- [content-pipeline.md](./content-pipeline.md)  
  内容装配流水线，定义从输入文章到待发草稿包的加工步骤。

- [content-package.md](./content-package.md)  
  统一内容包模型，定义标题、摘要、正文、图片、封面与发布元数据。

- [media-assets.md](./media-assets.md)  
  图片与媒体资产策略，定义用户自带图、抽图与模板封面的使用规则。

- [wechat-publishing-workflow.md](./wechat-publishing-workflow.md)  
  微信公众号 Web 发布流程，定义草稿落地、编辑页填充与人工确认边界。

- [publishing-safety.md](./publishing-safety.md)  
  发布安全规则，定义账号、登录态、草稿保存、失败暂停和禁止自动正式发布的边界。

- [implementation-modules.md](./implementation-modules.md)  
  从实现角度总结模块分工、部署方式、核心功能和推荐开发顺序。

- [repository-structure.md](./repository-structure.md)  
  建议的工程目录结构，用于指导项目初始化和模块落位。

- [interface-contracts.md](./interface-contracts.md)  
  模块间接口清单，定义 API、内部服务接口和发布动作接口。

- [skills-system.md](./skills-system.md)  
  Skills 提示技巧管理层，说明 `SKILL.md` 结构、SkillRegistry 匹配规则和 prompt 注入方式。

- [middleware.md](./middleware.md)  
  Pipeline 中间件钩子链，说明 before/after/on_error 钩子和 SafetyGuard / 观测点接入方式。

- [memory.md](./memory.md)  
  轻量记忆层，说明用户偏好和领域约束的持久化格式、匹配规则和注入策略。

- [observation.md](./observation.md)  
  三层观测分工（steps / verifier / middleware）以及 SafetyBridgeMiddleware 的责任边界。

## 运维页面

- [log.md](./log.md)  
  追加式变更日志，记录设计、决策、实现与 wiki 维护动作。

## 当前基线

- 平台：`macOS`
- 产品形态：`常驻桌面 Agent 软件`
- 首要场景：`图文内容装配与微信公众号 Web 草稿发布`
- 框架策略：`DeerFlow 2 作为可替换的编排层，而不是整体产品框架`
- 核心约束：`安全、可观测、可暂停、可回放`
