# SAGA — Self-Adapting GUI Agent

> 视觉感知操作 GUI + 异常自补偿 + 规则沉淀**自进化**。
> 为「Windows + 固定画面 + 无 API 游戏 + 现有 pyautogui 代码」量身设计。

SAGA = **S**elf-**A**dapting **G**UI **A**gent。一个用截图当眼睛、用 pyautogui 当手、
异常时调云端 VLM 当大脑、并把成功补偿**沉淀成可复用规则**的自进化智能体。

---

## 核心理念：进化 = 改规则（数据），不是改代码

| | 危险做法 | SAGA 的做法 |
|---|---|---|
| 异常时 | 让模型生成 Python 代码并 `exec` | 让模型只生成一条**结构化规则**(JSON) |
| 执行 | 动态拼代码进运行时 | 固定可信的引擎**热加载规则**续跑 |
| 沉淀 | 难追溯、难回滚 | 规则晋级进 `rules.json`，人可读、可审计、可回滚 |
| 安全 | 模型可越权干任何事 | 引擎只认动作白名单：`click/double_click/key/drag/wait` |

**这就是自进化的本体**：异常 → 云端纠错(出规则) → 热加载续跑 → 验证有效则晋级回脚本 →
规则表越长、异常越少、云端调用越少、成本持续下降。

---

## 闭环

```
正常态:  引擎按 rules.json 逐步执行 ───────────────→ 全程本地，0 token
              │
              ▼ 某步执行后画面不符合预期（异常）
异常态:  截图+上下文 → 云端VLM → 返回补偿规则{action, expect}
         → 引擎热加载续跑 → 验证 expect 是否出现
              ├─ 成功 → 规则晋级进 rules.json（= 同步回原始脚本）
              └─ 失败 → 丢弃，下次重新问 VLM
进化态:  规则越多 → 异常越少 → 调用越少 → 成本下降
```

---

## 目录结构

```
saga/
├── saga/
│   ├── config.py        # 全局配置
│   ├── perception.py    # 眼：mss截屏 + OpenCV模板匹配
│   ├── action.py        # 手：pyautogui封装 + Windows DPI + 动作白名单
│   ├── rule_engine.py   # 进化核心：规则表 + 补偿规则沉淀
│   ├── vlm.py           # 大脑：云端VLM补偿（可切换模型）
│   └── agent.py         # 主循环：正常态→异常态→进化
├── run_example.py       # 启动示例（复制改造成你的入口）
├── templates/           # 固定画面元素模板图（你来截）
├── rules.json           # 规则表（运行时自动生成/进化，已 gitignore）
├── rules.example.json   # 规则格式示例
└── tests/               # 规则引擎单测（纯逻辑，任何机器可跑）
```

---

## 快速开始

```bash
# 1. 安装依赖（在你的 Windows 机器上）
pip install -r requirements.txt

# 2. 跑单测，确认核心逻辑 OK（不需要 GUI）
python -m pytest tests/ -q     # 或 python tests/test_rule_engine.py

# 3. 准备元素模板
#    用截图工具把游戏里的关键按钮/图标抠成小图，存进 templates/，
#    文件名即元素名，例如 templates/start_btn.png

# 4. 改 run_example.py：
#    - region 改成你的游戏窗口位置
#    - 实现 my_vlm_caller() 接入云端 VLM
#    - 改 is_done() 任务完成判据

# 5. 运行
python run_example.py
```

> **调试技巧**：还没接 VLM 时，把 `run_example.py` 里的 vlm 换成 `DummyVLM()`，
> 先验证截屏、模板匹配、pyautogui 点击这条本地链路是否通。

---

## 起步路线（按顺序）

1. **本地链路**：截屏 → 模板匹配 → pyautogui 点中（0 成本，先跑通）。
2. **写人工种子规则**：把正常流程每步写进 `rules.json`，让常规态全本地零成本跑。
3. **接云端 VLM**：实现 `my_vlm_caller()`，异常态自动补偿。
4. **跑起来观察进化**：看 `rules.json` 自动变长、日志里 `via=vlm` 逐渐变成 `via=rule`。

---

## 成本（按异常触发设计，极低）

每天 10 次异常 × 10~20 次画面交互 = 100~200 次云端调用：

| 定价档 | 每月成本 |
|---|---|
| 中档（GPT-4o-mini 级） | ~$1–2 |
| 旗舰档（GPT-4o / Claude） | ~$16–33 |

且随规则沉淀、异常收敛而持续下降。本地链路（模板匹配 + 规则命中）始终 0 token。

---

## 环境

- **OS**：Windows（脚本含 DPI 感知处理；其他系统去掉 DPI 部分亦可）
- **Python**：3.10+
- **GPU**：本项目本地侧（感知）很轻，8G 显卡足够；决策用的强 VLM 建议走云端。

---

## 安全

- 模型**永远只输出规则数据**，引擎只执行动作白名单，模型无法越权。
- `rules.json` 人可读，发现坏规则手动删一行即回滚。
- `pyautogui.FAILSAFE` 默认开启：鼠标甩到屏幕左上角可紧急中止。
