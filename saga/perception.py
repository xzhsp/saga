# -*- coding: utf-8 -*-
"""perception.py —— 感知层（眼睛）。

策略（针对固定画面优化）：
  1) 先用便宜的 OpenCV 模板匹配定位已知元素（快、免费、离线，主力）
  2) 模板匹配搞不定时，交给上层走 VLM 感知（见 vlm.py）
"""
import os
from typing import Optional

import numpy as np

try:
    import mss
    import cv2
except ImportError as e:
    raise SystemExit("缺少依赖，请先: pip install mss opencv-python numpy") from e


class Screen:
    """高速截屏封装。"""

    def __init__(self, region: Optional[dict] = None):
        self.region = region
        self._sct = mss.mss()

    def grab(self) -> np.ndarray:
        mon = self.region or self._sct.monitors[1]   # monitors[1] = 主屏
        img = np.array(self._sct.grab(mon))          # BGRA
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)  # 转 BGR 给 OpenCV


class TemplateMatcher:
    """模板匹配：固定画面的主力感知手段。"""

    def __init__(self, threshold: float = 0.85, templates_dir: str = "templates"):
        self.threshold = threshold
        self.templates_dir = templates_dir
        self.templates = {}   # name -> (img, w, h)

    def register(self, name: str, template_path: Optional[str] = None):
        path = template_path or os.path.join(self.templates_dir, f"{name}.png")
        tpl = cv2.imread(path, cv2.IMREAD_COLOR)
        if tpl is None:
            raise FileNotFoundError(f"模板读不到: {path}")
        h, w = tpl.shape[:2]
        self.templates[name] = (tpl, w, h)
        return self

    def register_dir(self):
        """自动注册 templates_dir 下所有 *.png（文件名即元素名）。"""
        if not os.path.isdir(self.templates_dir):
            return self
        for fn in os.listdir(self.templates_dir):
            if fn.lower().endswith(".png"):
                self.register(os.path.splitext(fn)[0])
        return self

    def find(self, frame: np.ndarray, name: str):
        """返回 (cx, cy, score) 或 None。"""
        tpl, w, h = self.templates[name]
        res = cv2.matchTemplate(frame, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val < self.threshold:
            return None
        return (max_loc[0] + w // 2, max_loc[1] + h // 2, float(max_val))

    def find_all(self, frame: np.ndarray) -> dict:
        """返回当前画面上识别到的所有已注册元素。"""
        found = {}
        for name in self.templates:
            r = self.find(frame, name)
            if r:
                found[name] = {"x": r[0], "y": r[1], "score": r[2]}
        return found


class Perception:
    """感知门面：上层只跟它打交道。"""

    def __init__(self, config):
        self.screen = Screen(region=config.region)
        self.matcher = TemplateMatcher(config.template_threshold, config.templates_dir)

    def setup_templates(self, names_or_mapping=None):
        if names_or_mapping is None:
            self.matcher.register_dir()
        elif isinstance(names_or_mapping, dict):
            for name, path in names_or_mapping.items():
                self.matcher.register(name, path)
        else:
            for name in names_or_mapping:
                self.matcher.register(name)
        return self

    def perceive(self):
        """返回 (visible: dict, frame: ndarray)。"""
        frame = self.screen.grab()
        visible = self.matcher.find_all(frame)
        return visible, frame
