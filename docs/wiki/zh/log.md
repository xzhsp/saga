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

## [2026-06-30] implementation | 推进 Content Pipeline / Publishing Runtime / Observation / Safety 闭环

按照 `implementation-modules.md` 推荐顺序，分别完善了内容装配流水线、发布运行时、观测与校验、以及安全治理，并在 `/tasks/publish` 中将四者串成统一执行闭环。

主要变更：

- `content_pipeline/assembler.py`：标题回退、Markdown 标题识别、摘要长度限制、摘要尾块和用户图片归一化
- `publishing_runtime/runtime.py`：完整动作集（`open_wechat_editor / fill_title / fill_summary / fill_body_blocks / upload_image / insert_image / set_cover / save_draft / wait`），有内部状态机、动作历史和反映状态的 observation
- `observation/verifier.py`：单步验证器，输出 `success / retryable_failure / hard_failure / needs_human_confirmation`
- `safety/guard.py`：动作白名单、最终发布人工确认、漂移暂停和连续失败熔断
- `api/tasks.py`：发布管线每步采集前后 observation、调用 verifier，并按结果决定继续 / 阻断 / 等待人工
- `storage/repository.py`：新增 `verifications` 表

意义：

- 把 wiki 中的关键模块从描述变成可运行骨架，并以单元 + 集成测试覆盖
- `/tasks/publish` 现在能在缺字段或被守卫阻断时给出明确的运行状态，而不是默认 `completed`

## [2026-06-30] implementation | 接入真实 Playwright Publishing Runtime

把 Publishing Runtime 从纯内存模拟器升级为可切换的双实现：原 simulator 保留作为离线/测试默认实现，新增 `PlaywrightPublishingRuntime` 作为真实浏览器执行路径。

主要变更：

- `publishing_runtime/playwright_runtime.py`：基于 Playwright 同步 API 的真实运行时，持久化用户登录目录，每步真截图落 artifact 目录
- `publishing_runtime/selectors.py`：公众号选择器集中管理，便于后续 drift 修复
- `publishing_runtime/factory.py`：通过 `SAGA_PUBLISHING_RUNTIME` env 或显式参数选择 simulator / playwright
- `app.py`：`create_app` 接受 `runtime_factory` 与 `artifact_root`，发布流程通过 factory 创建运行时实例
- `api/tasks.py`：发布流程显式调用 `set_run_context / start / stop` 生命周期
- `scripts/playwright_smoke.py`：开发期手工 smoke，用于验证真实公众号 Web 落地
- `pyproject.toml`：新增 `playwright` 可选依赖

意义：

- 项目第一次具备「能跑到真实公众号 Web 编辑页」的运行时
- 通过 FakePage 注入，单测可以验证完整动作链路而无需真实浏览器
- 后续接入 LLM / 媒体资产 / 桌面端时，运行时形态已经稳定

## [2026-06-30] implementation | 接入 ContentBrain 与 LLM 改写路径

把内容装配从「规则切段」升级为「Brain 接口 + 可替换实现」，并接入第一个 LLM 实现。

主要变更：

- `content_pipeline/brain.py`：定义 `ContentBrain` / `LLMClient` 协议与 `RawInput` / `Outline` 数据模型
- `content_pipeline/rule_brain.py`：把原规则逻辑抽成 `RuleBasedContentBrain`，作为默认实现与 LLM 兜底
- `content_pipeline/llm_brain.py`：基于 prompt + 严格 JSON 的 `LLMContentBrain`，解析或校验失败立即回退到规则实现
- `content_pipeline/llm_clients/openai_client.py`：第一个 LLM 客户端，凭证从环境变量读取
- `content_pipeline/brain_factory.py`：按 `SAGA_CONTENT_BRAIN=rule|llm` + `SAGA_LLM_PROVIDER` 选择实现
- `content_pipeline/assembler.py`：改为接受 brain 参数，统一处理 outline → ContentPackage 合并
- `deerflow_adapter/`：新增 `DeerFlowAdapter`，作为后续替换 DeerFlow 实体的占位
- `app.py` + `api/tasks.py`：通过 `brain_factory` 创建 brain
- `scripts/llm_brain_smoke.py`：开发期手工 smoke
- `pyproject.toml`：新增 `openai` 可选依赖

意义：

- 内容装配第一次具备「真实 LLM 改写」路径，同时默认仍可离线跑
- DeerFlow 真正成为可替换适配层，而不是早期假设
- LLM 失败时回退到规则实现，避免发布闭环被外部 API 拖死

## [2026-06-30] implementation | 接入媒体资产流水线与图片/封面发布动作

把图片和封面从「占位字段」升级为真正落地的能力：从文章链接抽图、归一化用户图、按内容哈希归档到本地，并在发布管线中真正上传图片、插入图片、设置封面。

主要变更：

- `media_assets/extractor.py`：仅依赖标准库的 `<img>` 抽取器，解析相对 URL、跳过 data URL 与 1x1 占位图，可注入 HTTPFetcher
- `media_assets/normalizer.py`：把用户传入的图片条目归一化为 `NormalizedImage`，补默认 role / source / asset_id
- `media_assets/archive.py`：内容哈希为键的本地图片归档，远程下载与本地拷贝走同一份落盘逻辑，重复内容只落一份
- `media_assets/cover.py`：模板封面生成器，优先用 Pillow 渲染标题，失败时回退到 stdlib 纯 Python 写 PNG
- `media_assets/pipeline.py`：编排抽图 → 归档 → 选封面，并暴露 `build_default_media_pipeline` 与 `SAGA_TEMPLATE_COVER` 开关
- `content_pipeline/assembler.py`：接受可选 `media_pipeline`，把 `images` 与 `cover_image` 真正填入 `ContentPackage`
- `api/tasks.py`：发布管线根据 `images` 与 `cover_image` 动态注入 `upload_image / insert_image / set_cover` 步骤，保持「无图时」5 步顺序不变
- `storage/repository.py`：新增 `image_assets` 表，按 task 持久化资产元信息
- `app.py`：`create_app` 接受 `media_pipeline_factory`，默认实例化 `build_default_media_pipeline`
- `scripts/media_assets_smoke.py`：开发期手工 smoke
- `pyproject.toml`：新增 `media` 可选依赖（`httpx`、`Pillow`）

意义：

- `ContentPackage` 的 `images` / `cover_image` 第一次从单测覆盖的真实流水线产出
- 发布管线在有图场景下可以上传、插图与设封面；无图场景仍走原 5 步流程
- 模板封面默认关闭，把封面位置保留为人审议入口，符合 `media-assets.md` 的优先级原则

## [2026-06-30] implementation | 落地桌面端用户面 API 与本地控制台

把「桌面端」从纯描述变成可使用的用户面入口。先把 Electron 之前的稳定层做好：新增任务列表 / 任务详情 / 运行详情 / 人工确认 API，并通过本地最小 HTML 控制台直接消费。

主要变更：

- `api/tasks.py`：新增 `GET /tasks`（列表）、`GET /tasks/{task_id}` 现包含 `runs` 与 `image_assets`、`GET /runs/{run_id}`（完整证据链）、`POST /tasks/{task_id}/confirm`（人工确认）
- `storage/repository.py`：新增 `list_tasks` 与 `list_task_runs` 查询
- `desktop/__init__.py` + `desktop/static/index.html`：本地最小控制台，可创建任务、查看草稿包、触发发布、查看运行步骤与校验、人工确认
- `app.py`：挂载 `desktop_router`，根路径 `/` 直接返回控制台 HTML

意义：

- 用户第一次可以在浏览器里看到「我创建了什么、它生成了什么草稿、它跑到哪一步、最后等我确认」
- API 已经是稳定的桌面端契约，后续接 Electron 只是 UI 换皮
- 「正式发布人工确认」从口头规则变成真实端点，与 `publishing-safety.md` 的人审议节点对齐

## [2026-07-01] implementation | 落地本地 demo 启动脚本与首次扫码登录流程

把当前所有模块拼成一条「在本机就能跑通」的 demo 路径：一次性 bootstrap、独立扫码登录、复用持久化 session。

主要变更：

- `scripts/login_wechat.py`：单独的首次扫码登录脚本，默认把 session 落到 `~/.saga/playwright-user-data/`，过期重跑即可
- `scripts/run_demo.sh`：一键 bootstrap，自动建 venv、装依赖、装 Chromium、检测是否已有 session、起 uvicorn
- `publishing_runtime/factory.py`：默认 user-data-dir 改为 `~/.saga/playwright-user-data` 并支持 `~` 展开，与 `login_wechat.py` 对齐
- `docs/DEMO.md`：三步跑通文档（bootstrap → 扫码 → 起服务），含 LLM 切换、模板封面切换、重新登录、已知边界

意义：

- 项目第一次具备「在你本机跑出真实公众号草稿」的可重复路径
- 扫码登录这一步从发布流程里隔离出来，session 过期不会拖死整条管线
- 把 `publishing-safety.md` 的「绝不自动点最终发布」从代码约束延伸到 demo 文档约束
