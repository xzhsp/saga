# -*- coding: utf-8 -*-
"""rule_engine.py —— 自进化核心：数据驱动的规则引擎 + 补偿规则沉淀。

铁律：模型【只生成规则(数据)，绝不生成/执行代码】。
  · 引擎是固定可信执行器，读规则表跑。
  · 规则热加载、可回滚、可审计（rules.json 人可读）。
  · 规则验证有效 → 晋级进规则表 = "同步回原始脚本" = 自进化。
"""
import json
import os
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Rule:
    trigger: str               # 状态指纹（可见元素 + 目标）
    action: dict               # 白名单动作
    expect: str                # 执行后应出现的元素名（成败判据）
    source: str = "seed"        # seed=人工种子 / vlm=模型补偿生成
    stats: dict = field(default_factory=lambda: {"success": 0, "fail": 0})

    @property
    def confidence(self) -> float:
        s, f = self.stats.get("success", 0), self.stats.get("fail", 0)
        return (s + 1) / (s + f + 2)   # 拉普拉斯平滑

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Rule":
        return Rule(
            trigger=d["trigger"], action=d["action"], expect=d["expect"],
            source=d.get("source", "vlm"),
            stats=d.get("stats", {"success": 0, "fail": 0}),
        )


class RuleTable:
    """规则表 = 原始脚本的'剧本'。新规则在此晋级沉淀。"""

    def __init__(self, path: str = "rules.json"):
        self.path = path
        self.rules: dict[str, Rule] = {}
        self._load()

    def _load(self):
        if os.path.exists(self.path):
            for d in json.load(open(self.path, encoding="utf-8")):
                r = Rule.from_dict(d)
                self.rules[r.trigger] = r

    def save(self):
        json.dump([r.to_dict() for r in self.rules.values()],
                  open(self.path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)

    @staticmethod
    def make_trigger(visible_elements, goal: str) -> str:
        payload = json.dumps({"e": sorted(visible_elements), "g": goal},
                             ensure_ascii=False, sort_keys=True)
        return hashlib.md5(payload.encode("utf-8")).hexdigest()

    def lookup(self, trigger: str) -> Optional[Rule]:
        return self.rules.get(trigger)

    def promote(self, rule: Rule):
        """晋级进表 = 同步回原始脚本（自进化落地）。"""
        self.rules[rule.trigger] = rule
        self.save()

    def feedback(self, trigger: str, ok: bool):
        r = self.rules.get(trigger)
        if r:
            r.stats["success" if ok else "fail"] += 1
            self.save()
