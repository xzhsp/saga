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

## [2026-07-01] implementation | 校准编辑器 URL 与真实 selector（个人订阅号）

首次抓取真实 DOM 后发现原来硬编码的 `?action=edit&type=10&isMul=1` 已被微信重定向回首页，编辑器路径必须带当前登录 token。基于抓到的真实页面（`media/appmsg_edit_v2_gray.html`，个人订阅号）把 selector 与 URL 拼装口径全面校准。

主要变更：

- `publishing_runtime/selectors.py`：删除失效的 `new_article_url` / `title_input` / `body_editor`，引入 `home_url` + `editor_url_template`（含 `{token}` 占位）；把标题、摘要、正文 iframe、"保存为草稿"按钮、"已保存" toast 都替换为真实 id/name 锚点
- `publishing_runtime/playwright_runtime.py`：`open_wechat_editor` 改为「先进首页 → 从 URL/HTML 里正则出 token → 用 token 拼编辑器 URL 二次跳转」；`fill_title` 走 ProseMirror `contenteditable` 覆盖层（真实标题不是 textarea 而是富文本 div）；`fill_body_blocks` 通过 `frame_locator` 进 UEditor iframe 再填 body
- `scripts/open_wechat_editor.py`：新增 helper，用持久化 session 打开真实编辑器并保持窗口，方便未来抓 DOM 校对
- `scripts/run_demo.sh`：Chromium 探测改为按具体二进制路径判断，避免"缓存目录存在但里面空的"这类假阳性跳过安装

意义：

- 运行时 URL 从"猜的旧参数"变成"运行时反解"，账号切换或 token 轮换后不再回退到首页
- ProseMirror + iframe 是订阅号编辑器的两个大坑，一次到位；后续再遇到 selector 漂移只需要动 `selectors.py` 一个文件
- 落地路径向"真实公众号可保存草稿"再进一步，`--real` 模式此后有真实收敛可能


## [2026-07-01] implementation | 修正正文编辑器 selector（mock-iframe 而非真 iframe）

首次真机跑 `--real` 时正文 `fill` 在 30s 后超时，堆栈显示 `waiting for locator("body.ProseMirror, body[contenteditable]")`。抓真实 DOM 后确认：`#edui1_iframeholder` 里其实是 UEditor 自绘的 `.mock-iframe` div，**并不是**真的 `<iframe>`，所以 `frame_locator("#edui1_iframeholder iframe")` 永远等不到。

主要变更：

- `publishing_runtime/selectors.py`：删除 `body_editor_frame`，`body_editor_content` 改为 `#edui1_iframeholder div.ProseMirror[contenteditable=true]`（直接定位 mock-iframe 内的 ProseMirror 编辑区）
- `publishing_runtime/playwright_runtime.py`：`fill_body_blocks` 弃用 `frame_locator`，改为 `page.eval_on_selector(...)` 直接把 HTML 塞进 `el.innerHTML` 并 dispatch `input` 事件（ProseMirror 需要 input 事件才认变更）；`page.fill` 只作为纯文本兜底
- `tests/unit/test_playwright_runtime.py`：`FakePage` 增加 `eval_on_selector`，覆盖新路径

意义：

- `--real` 路径下"正文长时间超时 → 500"的阻塞点解除
- 明确了微信订阅号编辑器目前是 ProseMirror-in-mock-iframe，后续再遇到富文本注入问题只需要动这一层

## [2026-07-01] implementation | 控制台增加运行时间轴与截图查看

「运行历史」原来只是"步骤名 + 状态"两列表和一堆没有归属的校验字符串，`--real` 成功后没法直观确认每一步真的落到了页面上。现在把它改成时间轴视图，把每步的 action_event、verification、observation（含截图）都聚合到同一张卡片上。

主要变更：

- `api/tasks.py`：新增 `GET /runs/{run_id}/artifacts/{filename}`，只放行 `artifact_root/{run_id}/` 下的文件，禁止 `..` 与斜杠等路径逃逸
- `desktop/static/index.html`：`showRun` 全面重写；每个 step 一张卡片，展示 step_id / page_state / page_url、动作 details、验证 reason，右侧内嵌该步 observation 的截图缩略图，点开是全屏 lightbox；成功 / 需人工 / 失败用颜色区分
- `tests/integration/test_task_api.py`：新增 artifact 正常返回 + 路径逃逸拒绝两条集成测试

意义：

- 第一次可以直接在浏览器里逐步核对"每一步的截图是不是真的推进了"，回答之前口头说的"截图有没有断层"
- artifact 服务口径固定（只走 `artifact_root/{run_id}/`），后续接 Electron 或远程访问时可以直接复用
- 排查 selector 漂移、`ok 但页面没变化` 这类静默失败的成本从"翻文件系统"降到"点缩略图"

## [2026-07-01] implementation | `.env.local` 自动加载，接入 DeepSeek V4

用户已经充值 DeepSeek V4，希望不用每次 shell 里手动 `export` 一堆 `SAGA_*` / `OPENAI_*` 变量。选择方案 1：让 `scripts/run_demo.sh` 自动加载仓库根的 `.env.local`，一次配置、长期复用。

主要变更：

- `scripts/run_demo.sh`：`cd "$ROOT"` 之后、装依赖之前，自动 `set -a; source "$ENV_FILE"; set +a`；路径由 `SAGA_ENV_FILE` 覆写，默认 `$ROOT/.env.local`。同时补上"CLI flag > 文件 > shell env > 默认值"的优先级——`--simulator` / `--real` 会置 `SAGA_RUNTIME_CLI_OVERRIDE=1`，压过 `.env.local` 里的 `SAGA_PUBLISHING_RUNTIME`。
- 新增 `.env.local.example`：默认模板走 DeepSeek V4（`OPENAI_BASE_URL=https://api.deepseek.com`、`SAGA_OPENAI_MODEL=deepseek-chat`），并把 `SAGA_CONTENT_BRAIN` / `SAGA_LLM_PROVIDER` / 可选的 `SAGA_PUBLISHING_RUNTIME` / `SAGA_TEMPLATE_COVER` / `SAGA_DEMO_PORT` 都注释清楚。
- `.gitignore`：忽略 `.env.local` 和 `.env.local.*`，但保留 `.env.local.example` 入库，确保密钥永远不会被提交。
- `docs/DEMO.md`：把「切换 LLM 路径」一节整段重写，指向 `cp .env.local.example .env.local`，并列出 DeepSeek 默认块和优先级说明。

意义：

- DeepSeek V4 通过 OpenAI 兼容协议原样接入，不需要改一行 Python
- 每次开新终端不再需要背下 5 个环境变量，扫码 + `./scripts/run_demo.sh --real` 就够了
- 保持 `SAGA_CONTENT_BRAIN=rule` 的兜底路径，LLM 失败或未配置时依然能跑闭环

## [2026-07-01] fix | `save_draft` 判定放宽为多信号轮询

用户在 `--real` 上跑到最后一步稳定得到 `save_draft retryable_failure / unexpected_status=retry`。根因是原实现点完「保存为草稿」按钮之后立刻用 `page.is_visible("#js_save_success")` 判定成功——Playwright 的 `is_visible` 是零等待瞬时查询，微信 toast 至少延迟几百毫秒到几秒才渲染，几乎必然错过。个人订阅号编辑器上 toast id 与企业号也不完全一致，光盯一个选择器过脆。

主要变更：

- `publishing_runtime/playwright_runtime.py`：抽出 `_wait_for_save_success(page)`，在 `save_draft_wait_seconds`（默认 8s）内轮询三种信号，任一命中即算成功：
  1. `save_draft_success_toast`（`#js_save_success`，历史选择器）
  2. `save_draft_success_text`（`text=/保存成功|已保存|草稿保存成功|保存草稿成功/`，跨账号类型的兜底文案）
  3. `save_draft_url_marker`（URL 里出现 `appmsgid=`，说明服务端已经分配草稿 id，是个人订阅号上最稳的信号）
- `publishing_runtime/selectors.py`：把上面三个选择器 + 等待时长收进 `WeChatSelectors`，日后 UI 漂移只需改这一个文件
- `save_draft` 成功时的 `action_event` 现在会带上 `success_signal=toast|text|url`，方便回溯是哪条判定生效

意义：

- 消除 `--real` 路径最后一步的假 retry；只有当 8 秒内三种信号都拿不到时才回到 retryable_failure
- 三条信号覆盖了个人订阅号 / 订阅号 / 服务号在不同版本编辑器下常见的成功表现
- 为后续接 `final_publish`（还是必须人工确认）复用同样的"多信号 + 短等"框架打好基础

## [2026-07-01] fix | 正文注入、图片上传/插入、按步重试

前一轮跑通「保存草稿」后，`--real` 上剩下三块显性缺口：正文长期是空的、封面图从未真的插入、单步失败以后只能整轮重跑。这一轮把它们一起收掉。

主要变更：

- `publishing_runtime/playwright_runtime.py`：
  - `fill_body_blocks` 改成三段式策略，依次尝试 `execCommand_insertHTML` → 直接赋值 `innerHTML` → `page.fill` 纯文本兜底，然后用 `inner_text` 做非空校验；三条路径全部落空才返回 `status=retry` 并附上 `strategies_tried`，成功的动作事件会带 `strategy` 字段。
  - `upload_image` 走 `image_uploader_candidates` 白名单，先点工具栏 `image_toolbar_button` 再逐个尝试 `set_input_files`，命中的选择器写进动作事件；没命中返回 `uploader_not_found`。
  - `insert_image` 抽出 `_confirm_image_modal`，先快点一次「插入」，失败再退回 `image_modal_wait_seconds` 轮询；点不到就返回 `insert_pending`，不再假装成功。
- `publishing_runtime/selectors.py`：新增 `image_toolbar_button`、`image_uploader_candidates`（tuple）、`image_modal_confirm_button`、`image_modal_thumbnail`、`image_modal_wait_seconds`；老的单一 `image_uploader` 字段下线。
- `observation/verifier.py`：`uploader_not_found` / `insert_pending` 归入 `retryable_failure`，与 `save_draft` 的多信号策略保持一致的语义。
- `api/tasks.py`：抽出 `_execute_pipeline()` / `_run_snapshot()`，并新增 `POST /runs/{run_id}/steps/{step_id}/retry`。重试永远从 `step_order=1` 重跑整条流水线，同时通过 `existing_steps_by_order` 复用原有 `step_id`，让运行历史保持线性；已完成的 step 用 409 拒绝，缺失 content_package 也是 409。
- `desktop/static/index.html`：在运行详情里给非 completed / 非 pending 的每个 step 加上「重试从此步开始」按钮，套原有的 `withBusy` loading 保护，避免用户重复点击。
- 单测新增 `test_fill_body_blocks_reports_strategy_on_success`、`test_fill_body_blocks_retry_when_no_strategy_lands`；集成测试新增 `test_retry_step_reruns_from_failed_step`、`test_retry_step_rejects_completed_step`。全量 `pytest`：111 passed。

意义：

- 正文不再是空白草稿——落到微信后台时正文块能被 ProseMirror 真正接住，失败也能定位到具体是哪条策略挂了
- 封面图链路从「静默失败」升级成「显式 retryable_failure + 记录 selector」，个人订阅号编辑器版本漂移时改选择器即可
- 单步失败以后不用整站重来，前端有 loading + 后端有幂等 step_id 复用，用户能定点重试

## [2026-07-01] fix | 个人订阅号图片模态框：先选缩略图再点确定

`--real` 复跑时，`upload_image` 已经能命中 `input.js_upload_file[type='file']`，但 `insert_image` 稳定地报 `insert_pending / image_modal_confirm_not_clicked`。原因是原来的 `_confirm_image_modal` 只 fast-click 一次「确定」按钮，而个人订阅号的图片选择器模态框会先渲染缩略图，**必须点一下缩略图选中**、`确定`/`下一步`/`插入`按钮才会 enabled 并落到 DOM 里，加上 confirm 按钮的类名和文案在编辑器版本之间会漂移，只盯一个选择器过脆。

主要变更：

- `publishing_runtime/selectors.py`：把 `image_modal_confirm_button` / `image_modal_thumbnail` 展开成两个候选 tuple —— `image_modal_confirm_candidates`（WeUI primary 按钮 + `确定`/`下一步`/`插入` 文案）与 `image_modal_thumbnail_candidates`（`.selected` 优先，其后是常见的 media grid / img-picker / js_image_item / js_img_item）。`image_modal_wait_seconds` 提到 12s，给素材库首次拉取留够时间。
- `publishing_runtime/playwright_runtime.py`：`_confirm_image_modal` 重写为「先在预算内轮询任一缩略图可见 → 点一下选中 → 遍历 confirm 候选，命中即点」。返回结构从 `bool` 变成 `{clicked, confirm_selector, thumbnail_selector, confirm_tried}`，`insert_image` 把这些诊断字段全部落到动作事件里，运行历史一眼能看到是「哪个 confirm 选择器点上」或者「尝试了哪些但都不可见」。
- `tests/unit/test_playwright_runtime.py`：`FakePage.is_visible` 感知模态框状态——只要 `uploaded_files` 非空就让 WeUI primary / `js_dialog_confirm` 类选择器返回可见，跟真实编辑器「先上传后弹框」的时序对齐。全量 `pytest`：111 passed。

意义：

- 消除 `--real` 上稳定复现的 `image_modal_confirm_not_clicked`，两张图都能真的插到正文
- confirm / thumbnail 都收敛到 tuple，日后微信编辑器再改 class 名或按钮文案，只改选择器不改代码
- 失败态从「一句 `insert_pending`」升级为「confirm_tried 列表 + thumbnail_selector」，下一次漂移能直接从运行历史里读到根因

## [2026-07-01] feature | 任务删除：单条 + 一键清空

`--real` 迭代过程中攒了很多试错任务，前端任务列表已经很长，找不到当前需要的任务。补齐一条删除通道，把「任务 + 所有子记录 + 磁盘截图」一次清干净。

主要变更：

- `storage/repository.py`：新增 `delete_task(task_id)`，手动级联删除 `task_runs / steps / action_events / observations / verifications / image_assets`（SQLite 没有默认 FK 级联），返回 `{deleted, run_ids}` 让上层继续清盘上的产物。
- `api/tasks.py`：新增 `DELETE /tasks/{task_id}`，除了删库以外还会走 `artifact_root / run_id` 把每个 run 的截图目录 `rmtree`；用 `Path.relative_to` 做防御性校验，避免 `run_id` 出现路径穿越。找不到任务返回 404。
- `desktop/static/index.html`：任务列表每行右侧多一个「删除」小按钮（`stopPropagation` 避免误触选中）；面板顶部新增「清空全部」按钮，二次确认后 `Promise.allSettled` 并发删所有任务；如果当前 `currentTaskId` 被删掉，任务详情和运行历史两栏自动清空回到默认提示。
- 单测新增 `test_repository_delete_task_cascades` / `test_repository_delete_task_missing_returns_false`；集成测试新增 `test_delete_task_removes_task_and_artifacts` / `test_delete_task_missing_returns_404`。全量 `pytest`：115 passed。

意义：

- 前端列表可以随时清干净，本地调试节奏更快
- 只清 `artifact_root` 下的 run 目录，登录态所在的 `SAGA_PLAYWRIGHT_USER_DATA` 不受影响，扫码不会被顺手作废
- 级联走 repository 层，未来接入 `POST /tasks/purge` 之类的批量接口时不用再写一遍

## [2026-07-01] design | 引入 Skills / Middleware / Memory 三个 harness 骨架

在 DeerFlow 2 全量接入被否、Helixent 语言栈不匹配之后，我们选择只借鉴开源 harness 的核心思路，用纯 Python 在 `agent_service` 里长出三块小骨架，Phase 1 只落骨架、不改主链路。

主要变更：

- 新增 wiki 页：`docs/wiki/{zh,en}/skills-system.md`、`middleware.md`、`memory.md`，并把三条条目登记进两个 `index.md`。
- `content_pipeline/skills.py`：`Skill` / `SkillRegistry`，扫描 `services/agent_service/skills/*/SKILL.md`，只读 YAML frontmatter（`name / description / triggers`）+ Markdown 正文；`match(raw)` 用 `triggers` 命中，`injection_limit` 默认 3；`render_prompt_section` 生成中文引导头 + `### <name>\n<body>` 段。为了不引入 PyYAML，内置一个极简 frontmatter parser，只支持 `key: value` 和一级列表 `- item`。
- `content_pipeline/middleware.py`：`PipelineContext` dataclass（`task_id / run_id / raw / metrics / extras`）+ `Middleware` Protocol（7 个钩子）+ `MiddlewareChain`，`before_*` 顺序、`after_*` 洋葱、`on_error` 顺序执行且互相隔离；除 `on_error` 外的钩子异常一律被吞掉并写 warning，避免观测挂钩污染主链路。
- `content_pipeline/memory.py`：`MemoryEntry`（限长 200 字符）+ `MemoryStore(path)`，`load / add / all / match(limit=5)`，加载时丢弃 `category == "safety_override"` 的条目；写入走 `tempfile + os.replace` 原子替换，父目录自动创建；默认按 `created_at desc` 返回，Phase 1 不做语义检索。
- 新增单测 `test_skills_registry.py`（8）、`test_middleware_chain.py`（7）、`test_memory_store.py`（7），全量 `pytest`：137 passed（原 115 + 22 新增）。

意义：

- Phase 1 只加骨架，`_execute_pipeline` 主链路一行未改，回归风险为零。
- 与 Helixent / Claude Code 的 `SKILL.md` 生态兼容，未来接入社区技能包不用做格式转换。
- `MiddlewareChain` 为 Phase 2 把 `SafetyGuard.report_drift` / 时长指标 / langfuse 埋点接入 pipeline 留好了唯一入口。
- Memory 与 SQLite 分家：SQLite 记「运行时可回放证据」，`~/.saga/memory.json` 记「用户提示层偏好」，语义清晰。

## [2026-07-01] design | Phase 2 起跑线：observation 页面 + 两个种子 skill

在正式开写 Phase 2（`LLMContentBrain` 消费 skills / memory，`_execute_pipeline` 挂 `MiddlewareChain`）之前，先把三层观测的分工文档化，并给 `SkillRegistry` 备一份真实素材。

主要变更：

- 新增 wiki 页：`docs/wiki/{zh,en}/observation.md`，把 `steps` / `verifier` / `middleware` 三层观测的职责边界写死；`SafetyBridgeMiddleware` 的转发规则、drift 阈值、`ctx.metrics` 命名空间约定都定下来，避免 Phase 2 边写边发明术语。两个 `index.md` 都补上了新页链接。
- 新增种子技能：`services/agent_service/skills/wechat-headline/SKILL.md`（22 字标题、避免问号 / emoji / 标题党词、数字用阿拉伯）和 `wechat-summary/SKILL.md`（60–120 字、以陈述句结尾、去掉「本文将 / 接下来我们」冗余引导语）。两份都遵循 Phase 1 定的 YAML frontmatter + Markdown body 结构。
- 新增单测 `tests/unit/test_seed_skills.py`（3 例）：验证 `SkillRegistry` 能在真实目录里加载出这两个 skill、`match(article_text)` 都能命中、`render_prompt_section` 把两份正文（含数字 `22` / `120`）都注入进去了。全量 `pytest`：140 passed（原 137 + 新 3）。

意义：

- 三层观测的分工写死，Phase 2 挂 `SafetyBridgeMiddleware` 时不会再纠结「这个判定放在哪一层」。
- Skills 目录不再是空目录：Phase 2 的 LLM 集成测试有真实素材，`LLMContentBrain` 集成 skills 之后可以直接观测到 prompt 里多出的编辑技巧段。
- 种子技能只覆盖标题和摘要两个高价值动作，避免过早发明大量规则，等 Phase 2 真正跑起来再迭代。




## [2026-07-01] implementation | Phase 2：SkillRegistry 注入 LLMContentBrain + MiddlewareChain 挂上 _execute_pipeline

在 observation.md 与两个种子 skill 铺完地基后，正式落地 Phase 2 的三条主线：`SkillRegistry` 接入 LLM 大脑、内建中间件成型、`_execute_pipeline` 交给 `MiddlewareChain` 驱动。

主要变更：

- `content_pipeline/llm_brain.py`：`LLMContentBrain.__init__` 新增 `skills: SkillRegistry | None`；`_build_prompt` 在有注册表时把 `render_prompt_section(match(raw))` 拼在最前面。没有匹配到 skill 时保持原始 prompt 不变。
- `content_pipeline/brain_factory.py`：新增 `skills_dir` 入参，默认读 `SAGA_SKILLS_DIR` 环境变量；默认路径 `services/agent_service/skills`。只有 `SAGA_CONTENT_BRAIN=llm` 分支才会实例化 registry 并加载磁盘目录。
- `content_pipeline/middlewares.py`：新增内建三件套 `LoggingMiddleware` / `TimingMiddleware` / `SafetyBridgeMiddleware(guard, drift_threshold=3)`。Timing 的 metric key 统一在 `timing.` 命名空间，Safety 把 `record_success` / `record_failure` / `report_drift` 从 pipeline 主循环里搬进中间件，同时把 `safety.drift_hits` 记到 `ctx.metrics`。
- `api/tasks.py`：`publish_task` / `retry_step` 通过 `_build_default_chain(guard)` + `_build_pipeline_context(task_id, run_id, task)` 组出链和上下文，交给 `_execute_pipeline` 驱动 `before_pipeline / before_action / after_action / on_error / after_pipeline`；主循环里删掉了直接调用 `guard.record_success / record_failure` 的两行。`chain` / `ctx` 都设了默认空值，历史直接调用者仍可跑。`SAGA_DRIFT_THRESHOLD` 支持从环境变量覆盖，默认 3。
- 新增 `tests/integration/test_pipeline_middleware.py`：用共享 `SafetyGuard` 跑两次 `_execute_pipeline`，验证第一次的 retryable_failure 累积到阈值后触发 `report_drift`，第二次直接被 `evaluate` 判为 `pause` 并短路成 `blocked`；同时校验 `TimingMiddleware` 把 `timing.action.open_wechat_editor_ms` 写进 `ctx.metrics`。
- 单测覆盖：`test_middlewares.py`（7 例）、`test_llm_brain.py` 新增 2 例覆盖 skill 注入与 no-match 分支；全量 `pytest`：151 passed（Phase 1+seed skills 后是 140，Phase 2 新增 11）。

意义：

- 三层观测终于都通了：steps 记结构、verifier 记裁决、middleware 承担 SafetyGuard/Timing/Logging 的横切分工；主循环回到「决策 → 执行 → 记录 → 中间件通知」的最小骨架。
- `LLMContentBrain` 已经能吃 skills 目录里的编辑规范，`wechat-headline` / `wechat-summary` 从「种子文档」正式升级成 prompt 的一部分。
- `SafetyBridgeMiddleware` 让「drift 判定」从 `_execute_pipeline` 的 if-else 里解耦出去，未来接 langfuse、trace、审计都只需要再挂一层 middleware，主循环不再改动。

## [2026-07-02] design | 记录 DeerFlow 可借鉴抽象为延后待办

在自研 harness 已落地的前提下，从 DeerFlow 里进一步抽出 10 项抽象（Plan 一等对象、Streaming Event Bus、Prompt Template Registry、Plan Review Gate、Checkpoint/Resume、Role 拆分、Reflection、Tool Binding、RAG、MCP），逐条判定优先级。★4 项 + ◐3 项进候选池，✗2 项不采纳。

主要变更：

- `docs/wiki/zh/roadmap-mvp.md` 追加「延后待办：DeerFlow 可借鉴抽象清单」小节，记录候选池 + 触发回顾条件（主链路稳定 ≥ 1 周、UI 出现进度诉求、或 3+ 起 checkpoint 缺失事故）。
- `docs/wiki/en/roadmap-mvp.md` 同步 mirror。

意义：

- 明确当前不做，避免设计漂移；同时保留触发条件，等真实使用信号足够时能有据可依地回来评估。
- 把 DeerFlow 的价值从「框架依赖」彻底转成「抽象参考清单」，与项目自研定位一致。
