# -*- coding: utf-8 -*-
"""config.py —— 全局配置（集中管理，避免散落各处的魔法数字）。"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SagaConfig:
    # ---- 截屏 ----
    # 固定窗口强烈建议指定 region，只截游戏区域，又快又稳。
    # 格式: {"top": y, "left": x, "width": w, "height": h}；None=整个主屏
    region: Optional[dict] = None

    # ---- 感知 ----
    template_threshold: float = 0.85   # 模板匹配命中阈值
    templates_dir: str = "templates"   # 元素模板图目录

    # ---- 决策 ----
    confidence_gate: float = 0.7       # 规则置信度低于此值则视为异常，触发 VLM

    # ---- 进化 ----
    rules_path: str = "rules.json"     # 规则表（自进化产物）

    # ---- 执行 ----
    action_settle_sec: float = 0.4     # 执行动作后等待画面响应的时间
    max_steps: int = 80                # 单次任务最大步数（防失控）

    # ---- VLM ----
    vlm_model: str = "doubao-vision"   # 占位：你的云端 VLM 模型名
    vlm_max_retries: int = 2

    # ---- 安全 ----
    failsafe: bool = True              # pyautogui 急停（鼠标甩左上角中止）
