# -*- coding: utf-8 -*-
"""run_example.py —— 启动示例。复制改造成你自己的任务入口。"""
import logging

from saga.config import SagaConfig
from saga.agent import SagaAgent
from saga.vlm import CloudVLM   # 或 DummyVLM 先跑空测


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


# ── 1) 接你的云端 VLM。把这个函数指向你选定的服务商 ──
def my_vlm_caller(image_png: bytes, prompt: str) -> str:
    """
    image_png: PNG 字节；prompt: 提示词。
    返回模型的纯文本输出（应是一个 JSON 字符串）。
    示例伪代码：
        resp = your_sdk.chat(model="...", image=image_png, text=prompt)
        return resp.text
    """
    raise NotImplementedError("请接入你的云端 VLM API")


def main():
    cfg = SagaConfig(
        region={"top": 0, "left": 0, "width": 1280, "height": 720},  # 改成你的游戏窗口
        confidence_gate=0.7,
        rules_path="rules.json",
    )

    vlm = CloudVLM(caller=my_vlm_caller)
    # 调试期没接模型时可先用： from saga.vlm import DummyVLM; vlm = DummyVLM()

    agent = SagaAgent(cfg, vlm)

    # 自动注册 templates/ 下所有 *.png（文件名=元素名）
    agent.setup_templates()

    # 任务完成判据：按你的游戏改，例如出现"胜利"元素
    def is_done(ag):
        visible, _ = ag.perception.perceive()
        return "victory" in visible

    agent.run(goal="完成一局任务", is_done=is_done)


if __name__ == "__main__":
    main()
