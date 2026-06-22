# -*- coding: utf-8 -*-
"""规则引擎单测（不依赖 GUI/截屏，纯逻辑可在任何机器跑）。"""
import os
import tempfile

from saga.rule_engine import Rule, RuleTable


def test_trigger_stable():
    t1 = RuleTable.make_trigger(["a", "b"], "goal")
    t2 = RuleTable.make_trigger(["b", "a"], "goal")  # 顺序无关
    assert t1 == t2


def test_confidence_smoothing():
    r = Rule("t", {"type": "click", "x": 1, "y": 2}, "ok")
    assert 0 < r.confidence < 1
    r.stats["success"] = 10
    assert r.confidence > 0.8


def test_promote_and_reload():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "rules.json")
        tab = RuleTable(path)
        rule = Rule("trig1", {"type": "click", "x": 5, "y": 6}, "next_el", source="vlm")
        rule.stats["success"] = 1
        tab.promote(rule)

        tab2 = RuleTable(path)              # 重新加载
        got = tab2.lookup("trig1")
        assert got is not None
        assert got.action["x"] == 5
        assert got.expect == "next_el"


def test_feedback_updates_stats():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "rules.json")
        tab = RuleTable(path)
        tab.promote(Rule("t", {"type": "key", "key": "space"}, "e"))
        tab.feedback("t", True)
        tab.feedback("t", False)
        assert tab.lookup("t").stats["success"] == 1
        assert tab.lookup("t").stats["fail"] == 1


if __name__ == "__main__":
    test_trigger_stable()
    test_confidence_smoothing()
    test_promote_and_reload()
    test_feedback_updates_stats()
    print("all tests passed")
