#!/usr/bin/env python3
"""Regression coverage for the first music-creation prompt package."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = ROOT / "scripts/query-index.py"
EXPECTED = "hip-hop-groove-flow"

POSITIVE = [
    "swing pocket flow",
    "light swing",
    "MPC unquantized swing",
    "head-nodding pocket",
    "让人声稍微落在拍子后面",
    "说唱 flow 提示词",
    "fast fluid articulate flow with precise enunciation",
    "sparse pocket, fewer syllables, longer gaps",
    "密集 hi-hat 不要盖住人声",
    "Boom-bap 摇摆感",
]

for phrase in POSITIVE:
    result = json.loads(subprocess.check_output(
        [sys.executable, "-B", str(QUERY), phrase], cwd=ROOT, text=True
    ))
    assert result["matches"], f"no match for {phrase}"
    assert result["matches"][0]["leaf_id"] == EXPECTED, f"wrong route for {phrase}"
    assert result["trace"]["loaded_leaf_count"] <= 8
    entry = result["matches"][0]["entries"][0]
    assert entry["concepts"] and entry["prompt_sections"] and entry["acceptance"]

entry = json.loads((ROOT / "terms/music-prompt/hip-hop-groove-flow.json").read_text())["entries"][0]
concepts = {item["term"].split(" /")[0] for item in entry["concepts"]}
assert {"Swing", "Pocket", "Flow"} <= concepts
assert any("同义词" in item for item in entry["constraints"])
assert len(entry["examples"]) == 3
assert len(entry["iteration_protocol"]) == 4
print(f"music prompt routing ok: {len(POSITIVE)} specific phrases, three distinct concepts, three reusable examples")
