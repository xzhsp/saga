# -*- coding: utf-8 -*-
"""vlm.py —— 云端 VLM 补偿层（异常时的'大脑'）。

职责：异常时把截图+上下文发给云端 VLM，让它返回一条【补偿规则】(数据，非代码)。
约定 VLM 返回 JSON: {"action": {...白名单动作...}, "expect": "执行后应出现的元素名"}

为什么走云端：8G 显卡跑不动强 VLM；异常调用量极小，成本可忽略。
本文件把"调哪个模型"隔离开，方便你随时切换（云端 API / 本地 Ollama 小模型）。
"""
import json
import re
from abc import ABC, abstractmethod
from typing import Callable

import numpy as np

try:
    import cv2
except ImportError as e:
    raise SystemExit("缺少依赖，请先: pip install opencv-python") from e


COMPENSATION_PROMPT = """你是一个 GUI 操作助手。下面是一张游戏画面截图。
当前任务目标：{goal}
画面上已识别到的元素：{visible}

执行流程在此处出现了异常（没有可用规则）。请判断为推进任务，下一步应该如何操作。
只允许这几种动作：click / double_click / key / drag / wait。

严格只返回一个 JSON，不要任何多余文字、不要 markdown 代码块：
{{"action": {{"type": "click", "x": 横坐标, "y": 纵坐标}}, "expect": "执行后应出现的元素名"}}
"""


def _frame_to_png_bytes(frame_bgr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", frame_bgr)
    if not ok:
        raise RuntimeError("截图编码失败")
    return buf.tobytes()


def _extract_json(text: str) -> dict:
    """从模型输出里抠出 JSON（容忍模型偶尔多包了 markdown）。"""
    text = text.strip()
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"VLM 未返回可解析 JSON: {text[:200]}")
    return json.loads(m.group(0))


class VLMCompensator(ABC):
    """抽象基类：实现 _call() 即可接入任意 VLM。"""

    def __init__(self, max_retries: int = 2):
        self.max_retries = max_retries

    @abstractmethod
    def _call(self, image_png: bytes, prompt: str) -> str:
        """调底层模型，返回纯文本。子类实现。"""
        raise NotImplementedError

    def compensate(self, frame_bgr, goal: str, visible: list) -> dict:
        prompt = COMPENSATION_PROMPT.format(goal=goal, visible=visible)
        img = _frame_to_png_bytes(frame_bgr)
        last_err = None
        for _ in range(self.max_retries + 1):
            try:
                raw = self._call(img, prompt)
                comp = _extract_json(raw)
                assert "action" in comp and "expect" in comp
                return comp
            except Exception as e:
                last_err = e
        raise RuntimeError(f"VLM 补偿失败: {last_err}")


class CloudVLM(VLMCompensator):
    """
    云端 VLM 适配器。把你选定服务商的调用塞进 _call 即可。
    用 caller 注入而不是写死，方便切换豆包/GPT-4o/Qwen-VL 等。
    caller 签名: (image_png: bytes, prompt: str) -> str
    """

    def __init__(self, caller: Callable[[bytes, str], str], max_retries: int = 2):
        super().__init__(max_retries)
        self._caller = caller

    def _call(self, image_png: bytes, prompt: str) -> str:
        return self._caller(image_png, prompt)


class DummyVLM(VLMCompensator):
    """占位实现：未接真实模型时跑测试用，永远返回 wait。"""

    def _call(self, image_png: bytes, prompt: str) -> str:
        return '{"action": {"type": "wait", "seconds": 1}, "expect": "__never__"}'
