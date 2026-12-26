#!/usr/bin/env python3
"""Focused retrieval regression for the AI motion prompt knowledge package."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = ROOT / "scripts/query-index.py"
INSTALLED_QUERY = ROOT / "skills/feeling-to-jargon/scripts/query.py"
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
CAMP_CASES = [
    ("头像叠放", "同伴头像默认重叠排列，点击后依次展开并显示姓名，再点一次收回", "motion-avatar-stack"),
    ("进度底色", "用底色表示完成比例，勾选前进、取消后退，全部完成时提亮", "motion-progress-fill"),
    ("横向手风琴", "选中卡片变宽，其余同步收窄，总宽度不变，展开后再淡入详情", "motion-horizontal-accordion"),
    ("组件托盘", "点击总价卡片向下展开明细，展开和收起时总价与按钮保持原位不动", "motion-component-tray"),
    ("跟手放大", "放大最靠近手指的图标，两侧让位，松手选中后图标恢复原位", "motion-icon-magnification"),
    ("下拉摘要", "下拉时摘要跟手展开、列表下移变暗，下拉过半展开，不足一半则回弹", "motion-pull-summary"),
]
POSITIVE_CASES.extend([
    ("点头像展开看名字", "motion-avatar-stack"),
    ("底色跟着勾选进度变化", "motion-progress-fill"),
    ("点一张卡片变宽，其他卡片变窄", "motion-horizontal-accordion"),
    ("总价不动，向下展开费用明细", "motion-component-tray"),
    ("手指滑过图标依次放大", "motion-icon-magnification"),
    ("下拉超过一半显示摘要", "motion-pull-summary"),
])
POSITIVE_CASES.extend((query, entry_id) for name, description, entry_id in CAMP_CASES
                      for query in (name, description))
NEGATIVE_CASES = ["写一段品牌广告文案", "做个普通按钮", "hello world", "下拉刷新列表", "露营预算怎么算", "做个进度条", "上传头像", "图标点击放大"]


def run_query(text, script=QUERY):
    command = [sys.executable, "-B", str(script), text]
    if script == INSTALLED_QUERY:
        command.extend(["--format", "agent"])
    output = subprocess.check_output(command, cwd=ROOT, text=True)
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

for name, _, entry_id in CAMP_CASES:
    top = run_query(f"松湖周末营的{name}", INSTALLED_QUERY)["matches"][0]
    assert [entry["id"] for entry in top["entries"]] == [entry_id], name

pair = run_query("松湖周末营的头像叠放和进度底色", INSTALLED_QUERY)["matches"][0]
assert {entry["name"] for entry in pair["entries"]} == {"头像叠放", "进度底色"}

camp = run_query("松湖周末营", INSTALLED_QUERY)["matches"][0]
assert camp["leaf_id"] == PACKAGE_ID
entries = {item["id"]: item for item in camp["entries"]}
assert set(entries) == {case[2] for case in CAMP_CASES}, list(entries)
for entry in entries.values():
    assert entry["animation_sequence"] and entry["acceptance"], entry["id"]
pricing = entries["motion-component-tray"]["example_data"]
assert pricing["group_size"] == 4
assert pricing["fees_cny"] == {"营位费": 320, "装备租赁": 180, "餐食": 140}
assert sum(pricing["fees_cny"].values()) == pricing["total_cny"] == 640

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
    f"{len(entries)} camp prompts with verified fees, legacy collision preserved"
)
