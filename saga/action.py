# -*- coding: utf-8 -*-
"""action.py —— 操作层（手）。

把你已有的 pyautogui 代码并到这里。动作统一用 dict 描述，
方便存进规则表：
  {"type": "click", "x": 100, "y": 200}
  {"type": "double_click", "x": .., "y": ..}
  {"type": "key", "key": "space"}
  {"type": "drag", "x1": .., "y1": .., "x2": .., "y2": ..}
  {"type": "wait", "seconds": 1}

Windows 注意：DPI 缩放、必要时管理员权限运行。
"""
import time

try:
    import pyautogui
except ImportError as e:
    raise SystemExit("缺少依赖，请先: pip install pyautogui") from e

# 引擎只认这几种动作 —— 这是模型无法越权的安全白名单
ALLOWED_ACTIONS = {"click", "double_click", "key", "drag", "wait"}


def enable_dpi_awareness():
    """Windows DPI 感知：启动时调用一次，避免坐标错位。"""
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_AWARE
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class Actuator:
    def __init__(self, failsafe: bool = True, pause: float = 0.05):
        pyautogui.FAILSAFE = failsafe   # 鼠标甩左上角紧急中止
        pyautogui.PAUSE = pause
        enable_dpi_awareness()

    @staticmethod
    def validate(action: dict):
        t = action.get("type")
        if t not in ALLOWED_ACTIONS:
            raise ValueError(f"非法动作类型(不在白名单): {t}")
        return t

    def execute(self, action: dict):
        t = self.validate(action)
        if t == "click":
            pyautogui.click(action["x"], action["y"])
        elif t == "double_click":
            pyautogui.doubleClick(action["x"], action["y"])
        elif t == "key":
            pyautogui.press(action["key"])
        elif t == "drag":
            pyautogui.moveTo(action["x1"], action["y1"])
            pyautogui.dragTo(action["x2"], action["y2"], duration=0.3)
        elif t == "wait":
            time.sleep(action.get("seconds", 1))
