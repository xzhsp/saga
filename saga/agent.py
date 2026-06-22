# -*- coding: utf-8 -*-
"""agent.py —— 主循环：把 感知 / 决策 / 操作 / 进化 串成闭环。

闭环：
  正常态: 规则表命中 → 本地执行(0 token)
  异常态: 无规则/置信度低 → 云端 VLM 生成补偿规则 → 热加载续跑
          续跑成功 → 规则晋级进 rules.json(=同步回脚本) → 异常收敛、成本下降
"""
import time
import logging

from .config import SagaConfig
from .perception import Perception
from .action import Actuator
from .rule_engine import RuleTable, Rule
from .vlm import VLMCompensator

log = logging.getLogger("saga")


class SagaAgent:
    def __init__(self, config: SagaConfig, vlm: VLMCompensator):
        self.cfg = config
        self.perception = Perception(config)
        self.actuator = Actuator(failsafe=config.failsafe)
        self.table = RuleTable(config.rules_path)
        self.vlm = vlm

    def setup_templates(self, names_or_mapping=None):
        self.perception.setup_templates(names_or_mapping)
        return self

    def _verify(self, expect: str) -> bool:
        """执行后画面是否如期 → 成败判据（固定画面：预期元素是否出现）。"""
        if expect == "__never__":
            return False
        visible, _ = self.perception.perceive()
        return expect in visible

    def step(self, goal: str):
        """执行一步，返回 (source, ok)。"""
        visible, frame = self.perception.perceive()
        trigger = RuleTable.make_trigger(list(visible.keys()), goal)

        rule = self.table.lookup(trigger)
        if rule and rule.confidence >= self.cfg.confidence_gate:
            # —— 正常态：规则命中，本地执行，0 token ——
            self.actuator.execute(rule.action)
            time.sleep(self.cfg.action_settle_sec)
            ok = self._verify(rule.expect)
            self.table.feedback(trigger, ok)
            return ("rule", ok)

        # —— 异常态：云端 VLM 生成补偿规则（只给数据，不给代码）——
        try:
            comp = self.vlm.compensate(frame, goal, list(visible.keys()))
            self.actuator.validate(comp["action"])  # 白名单校验，模型无法越权
            new_rule = Rule(trigger, comp["action"], comp["expect"], source="vlm")
        except Exception as e:
            log.warning("VLM 补偿失败/非法: %s", e)
            return ("vlm_fail", False)

        # 热加载续跑
        self.actuator.execute(new_rule.action)
        time.sleep(self.cfg.action_settle_sec)
        ok = self._verify(new_rule.expect)

        if ok:
            new_rule.stats["success"] = 1
            self.table.promote(new_rule)         # 验证有效 → 晋级 = 同步回脚本
            log.info("[进化] 新规则已沉淀: %s", new_rule.action)
        else:
            log.info("[异常] 补偿无效，丢弃，下次重新问 VLM")
        return ("vlm", ok)

    def run(self, goal: str, is_done=None, max_steps=None):
        """
        is_done(agent) -> bool: 你定义的任务完成判据；None 时跑满 max_steps。
        """
        max_steps = max_steps or self.cfg.max_steps
        for i in range(max_steps):
            source, ok = self.step(goal)
            log.info("step %d | via=%s ok=%s", i + 1, source, ok)
            if is_done and is_done(self):
                log.info("任务完成，共 %d 步", i + 1)
                return True
        log.info("达到最大步数 %d 仍未完成", max_steps)
        return False
