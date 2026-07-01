# Saga 本地 Demo

跑这份 demo，会得到：

- 本地 `127.0.0.1:8000` 上跑着一个最小控制台
- 在控制台里贴文章 / 链接 / 标题 → 自动装配草稿包（含图、含可选模板封面）
- 触发发布 → 用**模拟器**跑一遍 5 步管线（安全默认），或**加 `--real`** 用 Playwright 打开真实公众号后台把草稿填好并停在「保存为草稿」
- 系统从不点最终发布；最后一步永远等你

## 前置

- macOS（Apple Silicon 或 Intel）
- `python3 --version` ≥ 3.12
- 若要走 `--real`：一个能进 `mp.weixin.qq.com` 后台的公众号（个人订阅号 / 订阅号 / 服务号均可）

## 两条路径

### 路径 A · 只在模拟器上验证（默认，安全）

```
./scripts/run_demo.sh
```

- 建 `.venv` → 装依赖 → 起服务
- 不装 Playwright，不需要扫码
- 浏览器打开 `http://127.0.0.1:8000/`，创建任务、看草稿包、触发发布、看步骤和校验
- 「触发发布」在这条路径上跑的是内存模拟器，**不会碰你的公众号**

推荐先跑这条路径，把「装配 → 5 步管线」端到端过一遍。

### 路径 B · 真的落草稿到公众号（`--real`）

```
# 第一次：起 bootstrap，会提示你去扫码
./scripts/run_demo.sh --real

# 手工扫码登录（只做一次；session 落到 ~/.saga/playwright-user-data/）
PYTHONPATH=services/agent_service/src \
  .venv/bin/python scripts/login_wechat.py

# 起服务
./scripts/run_demo.sh --real
```

浏览器打开 `http://127.0.0.1:8000/`，点「触发发布」，Playwright 会**复用扫码 session** 打开公众号 Web 后台，把草稿填好并停在「保存为草稿」。

### 个人订阅号

- 三种账号（个人订阅号 / 订阅号 / 服务号）都能跑，编辑器几乎一样
- 个人订阅号**没有**「客服消息」等入口；`login_wechat.py` 的登录判定关键词已经改为「新的创作 / 写文章 / 草稿箱 / 图文消息 / 已发表」的任一命中即可
- **不勾选**原创声明是默认，避免误触

## 控制台里能做什么

- **新建任务**：贴文本 / 链接 / 标题，选输入类型，点「创建草稿包」
- **任务详情**：左侧选任务 → 右侧看草稿包（标题 / 摘要 / 分块 / 图片资产）
- **触发发布**：点「触发发布」；simulator 或 playwright 由启动方式决定
- **查看运行**：底部展示步骤、动作事件、校验结果
- **人工确认**：跑完到「保存为草稿」后，可点「人工确认通过」

## 切换 LLM 路径（推荐用 `.env.local`）

默认走规则切段。要走 LLM 改写，**推荐一次性写进 `.env.local`**，之后每次
`./scripts/run_demo.sh` 都会自动加载，不用再逐条 `export`：

```
cp .env.local.example .env.local
# 编辑 .env.local，把 OPENAI_API_KEY 换成你自己的
./scripts/run_demo.sh          # 或 --real
```

模板里默认走 **DeepSeek V4**（OpenAI 兼容协议）：

```
export SAGA_CONTENT_BRAIN=llm
export SAGA_LLM_PROVIDER=openai
export OPENAI_API_KEY=sk-your-deepseek-key
export OPENAI_BASE_URL=https://api.deepseek.com
export SAGA_OPENAI_MODEL=deepseek-chat
```

想临时切回规则路径：改 `SAGA_CONTENT_BRAIN=rule` 或把这行注释掉即可。
想换模型（GPT / 其他 OpenAI 兼容供应商）：只需改 `OPENAI_BASE_URL` 和
`SAGA_OPENAI_MODEL`。

`.env.local` 已在 `.gitignore` 里，永远不会被提交。也可以通过
`SAGA_ENV_FILE=/path/to/other.env ./scripts/run_demo.sh` 指定另一份文件。

LLM 失败（解析失败 / 网络失败）会自动回退到规则路径，不会阻塞发布闭环。

### 优先级

- CLI flag（`--real` / `--simulator`）> `.env.local` > 当前 shell 里已 export 的变量 > 脚本默认值
- 也就是说：`.env.local` 里写 `SAGA_PUBLISHING_RUNTIME=playwright`，
  下次 `./scripts/run_demo.sh` 默认就是 real 模式；但 `--simulator` 仍能临时压过它。

## 启用模板封面（可选）

默认关闭，封面位留给人工。要演示模板封面兜底：

```
SAGA_TEMPLATE_COVER=1 ./scripts/run_demo.sh
```

## 重新登录

公众号 session 失效时，重新跑：

```
PYTHONPATH=services/agent_service/src \
  .venv/bin/python scripts/login_wechat.py
```

session 一直落在 `~/.saga/playwright-user-data/`，不会传到任何远端。

## 已知边界

- 选择器是 MVP 期 best-guess（见 `services/agent_service/src/agent_service/publishing_runtime/selectors.py`），
  在你的公众号 UI 版本上可能需要微调
- 任何「点击最终发布」的动作不会自动执行
- 默认只跑到「保存为草稿」就停下来等你
