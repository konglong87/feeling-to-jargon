#!/usr/bin/env python3
"""Verify the authored five-step AI video SOP through source and installed CLIs."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRY_ID = "short-video-five-step-sop"
SOURCE_QUERY = ROOT / "scripts/query-index.py"
INSTALLED_QUERY = ROOT / "skills/feeling-to-jargon/scripts/query.py"


def query(script, phrase):
    command = [sys.executable, "-B", str(script), phrase]
    if script == INSTALLED_QUERY:
        command.extend(["--format", "agent"])
    result = json.loads(subprocess.check_output(command, cwd=ROOT, text=True))
    match = next(item for item in result["matches"] if item["leaf_id"] == "video-direction")
    return result, next(entry for entry in match["entries"] if entry["id"] == ENTRY_ID)


for phrase in (
    "AI短视频制作流程",
    "AI视频五步法",
    "我完全是新手，按剧本、图片、提示词、生成、后期教我做 AI 短视频。",
    "短视频提示词要准确引用角色和场景图名",
):
    for script in (SOURCE_QUERY, INSTALLED_QUERY):
        result, entry = query(script, phrase)
        assert entry["workflow"] and len(entry["workflow"]) == 5, phrase
        assert entry["workflow"][0]["name"] == "写剧本"
        assert entry["workflow"][-1]["name"] == "后期"
        assert entry["prompt_template"] and entry["pitfalls"] and entry["acceptance"], phrase
        if "新手" in phrase and "trace" in result:
            assert result["trace"]["loaded_leaf_count"] <= 8

_, entry = query(INSTALLED_QUERY, "AI短视频制作流程")
assert "约 10 秒" in " ".join(entry["parameters"])
assert any("《囚笼》" in item and "未核验" in item for item in entry["constraints"])
assert any("字幕错字" in item for item in entry["acceptance"])
print("AI video SOP ok: 5 workflow stages, prompt template, rights/continuity guardrails, source + installed CLI")
