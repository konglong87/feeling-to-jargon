#!/usr/bin/env python3
"""Focused retrieval regression for the AI motion prompt knowledge package."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = ROOT / "scripts/query-index.py"
PACKAGE_ID = "ai-motion-prompt-kit"

POSITIVE_CASES = [
    ("极简深色底部导航提示词", "nav-minimalist-dark"),
    ("悬浮胶囊导航", "nav-floating-capsule"),
    ("分组式胶囊导航提示词", "nav-grouped-capsule"),
    ("选中项展开成胶囊，其他图标收缩", "nav-adaptive-expanding"),
    ("沉浸式玻璃底栏，动态下划线", "nav-immersive-glass"),
    ("三张卡片慢慢旋转后被吸入中心", "motion-card-flip-swarm"),
    ("九张卡片先堆起来再展开成扇形", "motion-stack-and-fan-out"),
    ("八张卡片围成圆环，旋转时文字正立", "motion-three-dimensional-carousel"),
    ("实时曲线超过阈值就标红并暂停", "motion-real-time-wave"),
    ("怎么把动作、轨迹、反馈和收尾写成 AI 动效 prompt", "motion-prompt-framework"),
]
NEGATIVE_CASES = ["写一段品牌广告文案", "做个普通按钮", "hello world"]


def run_query(text):
    output = subprocess.check_output(
        [sys.executable, str(QUERY), text], cwd=ROOT, text=True
    )
    return json.loads(output)


for text, expected_entry in POSITIVE_CASES:
    result = run_query(text)
    assert result["matches"], f"{text}: expected a match"
    top = result["matches"][0]
    assert top["leaf_id"] == PACKAGE_ID, f"{text}: wrong top leaf {top['leaf_id']}"
    actual = [entry["id"] for entry in top["entries"]]
    assert actual == [expected_entry], f"{text}: expected only {expected_entry}, got {actual}"
    if expected_entry != "motion-prompt-framework":
        assert top["entries"][0].get("prompt"), f"{text}: English prompt missing"
    else:
        assert top["entries"][0].get("prompt_formula"), f"{text}: prompt formula missing"

for text in ("做一个普通底部导航栏", "帮我做个底部导航"):
    result = run_query(text)
    top = next((item for item in result["matches"] if item["leaf_id"] == PACKAGE_ID), None)
    assert top, f"{text}: expected general prompt guidance"
    ids = [entry["id"] for entry in top["entries"]]
    assert ids == ["motion-prompt-framework"], f"{text}: guessed a style: {ids}"

for text in NEGATIVE_CASES:
    result = run_query(text)
    assert all(item["leaf_id"] != PACKAGE_ID for item in result["matches"]), (
        f"{text}: false-positive prompt package match"
    )

legacy = run_query("叠卡展开")
assert legacy["matches"][0]["leaf_id"] == "stack-card-expand", (
    "legacy stack-card term lost top rank"
)
assert [entry["id"] for entry in legacy["matches"][0]["entries"]] == ["stack-card-expand"]

print(
    f"AI motion prompt retrieval ok: {len(POSITIVE_CASES)} specific Top-1 cases, "
    f"2 generic-navigation cases, {len(NEGATIVE_CASES)} negative cases, "
    "legacy collision preserved"
)
